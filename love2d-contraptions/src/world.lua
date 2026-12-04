-- Физика машины. Силы деталей считаются в долях веса,
-- поэтому масса и гравитация не ломают баланс.
local C = require("src.const")
local parts = require("src.parts")
local Terrain = require("src.terrain")
local FX = require("src.fx")

local World = {}
World.__index = World

local function chassisHasEngine(self)
    for _, c in ipairs(self.cells) do
        local def = parts.def[c.t]
        if def and (def.kind == "engine" or def.kind == "thrust") then
            return true
        end
    end
    return false
end

local function rot(dx, dy, angle)
    local ca, sa = math.cos(angle), math.sin(angle)
    return dx * ca - dy * sa, dx * sa + dy * ca
end

function World.new()
    local self = setmetatable({}, World)
    self.world = love.physics.newWorld(0, C.GRAVITY, true)
    self.cells = {}
    self.wheels = {}
    self.behaviors = {}
    self.balloons = {}
    self.springs = {}
    self.engines = 0
    self.time = 0
    self.won = false
    self.lost = false
    self.finished = false
    self.flippedTime = 0
    self.springCooldown = 0
    self.dustTimer = 0
    self.terrainBodies = Terrain.build(self.world)
    return self
end

function World:spawnFromGrid(grid)
    local cell = C.CELL
    local connected = grid:connected()
    local list = {}
    local minC, maxC, minR, maxR = math.huge, -math.huge, math.huge, -math.huge

    for k in pairs(connected) do
        local c, r = k:match("^(%-?%d+):(%-?%d+)$")
        c, r = tonumber(c), tonumber(r)
        local part = grid:get(c, r)
        if part and parts.def[part.t] then
            list[#list + 1] = { c = c, r = r, t = part.t }
            if c < minC then minC = c end
            if c > maxC then maxC = c end
            if r < minR then minR = r end
            if r > maxR then maxR = r end
        end
    end

    if #list == 0 then
        return false
    end

    local cx = (minC + maxC) * 0.5
    local cy = (minR + maxR) * 0.5

    for _, item in ipairs(list) do
        item.dx = (item.c - cx) * cell
        item.dy = (item.r - cy) * cell
    end

    -- насколько низко свисает конструкция
    local lowest = 0
    for _, item in ipairs(list) do
        local def = parts.def[item.t]
        local bottom = item.dy + cell * 0.5
        if def.kind == "wheel" then
            bottom = item.dy + def.radius
        end
        if bottom > lowest then
            lowest = bottom
        end
    end

    local ground = Terrain.heightAt(C.START_X)
    local bodyY = ground - lowest - 10
    local body = love.physics.newBody(self.world, C.START_X, bodyY, "dynamic")
    body:setLinearDamping(0.02)
    body:setAngularDamping(0.35)
    self.chassis = body

    local wheelMass = 0
    local enginePower = 0

    for _, item in ipairs(list) do
        local def = parts.def[item.t]
        if def.kind == "wheel" then
            local wheelBody = love.physics.newBody(
                self.world, C.START_X + item.dx, bodyY + item.dy, "dynamic"
            )
            local fix = love.physics.newFixture(
                wheelBody, love.physics.newCircleShape(def.radius), def.density or 1.0
            )
            fix:setFriction(def.grip or 1.4)
            local joint = love.physics.newRevoluteJoint(
                body, wheelBody, C.START_X + item.dx, bodyY + item.dy, false
            )
            wheelMass = wheelMass + wheelBody:getMass()
            self.wheels[#self.wheels + 1] = {
                body = wheelBody, def = def, joint = joint, radius = def.radius,
                kind = item.t, dx = item.dx, dy = item.dy,
            }
        else
            local size = cell * 0.92
            local shape = love.physics.newRectangleShape(item.dx, item.dy, size, size)
            local fix = love.physics.newFixture(body, shape, def.density or 1.0)
            fix:setFriction(0.6)
            self.cells[#self.cells + 1] = { dx = item.dx, dy = item.dy, t = item.t }

            if def.kind == "engine" then
                enginePower = enginePower + (def.power or 0)
            elseif def.kind == "spring" then
                self.springs[#self.springs + 1] = { dx = item.dx, dy = item.dy, def = def }
            end
        end
    end

    -- масштаб сил: вес всей машины
    local totalMass = body:getMass() + wheelMass
    self.totalMass = totalMass
    local weight = totalMass * C.GRAVITY
    self.weight = weight

    -- двигатели раздают момент колёсам
    local nWheels = math.max(1, #self.wheels)
    for _, wheel in ipairs(self.wheels) do
        local share = enginePower * weight / nWheels
        local mul = wheel.def.torque or 1.0
        wheel.joint:setMotorEnabled(enginePower > 0)
        wheel.joint:setMotorSpeed(wheel.def.speed / wheel.radius)
        wheel.joint:setMaxMotorTorque(share * wheel.radius * mul)
    end

    -- поведение деталей
    for _, item in ipairs(list) do
        local def = parts.def[item.t]
        local kind = def.kind
        if kind == "thrust" then
            self.behaviors[#self.behaviors + 1] = {
                kind = "thrust", dx = item.dx, dy = item.dy, force = def.thrust * weight,
            }
        elseif kind == "lift" then
            self.behaviors[#self.behaviors + 1] = {
                kind = "lift", dx = item.dx, dy = item.dy, force = def.lift * weight,
            }
        elseif kind == "wing" then
            local k = (def.lift or 0.4) * weight / ((def.ref or 600) ^ 2)
            self.behaviors[#self.behaviors + 1] = {
                kind = "wing", dx = item.dx, dy = item.dy,
                k = k, maxLift = weight * 1.5,
                dragK = (def.drag or 0) * weight / ((def.ref or 600) ^ 2),
            }
        elseif kind == "parachute" then
            local k = (def.drag or 1.0) * weight / ((def.ref or 420) ^ 2)
            self.behaviors[#self.behaviors + 1] = {
                kind = "parachute", dx = item.dx, dy = item.dy,
                k = k, maxDrag = weight * 1.2,
            }
        elseif kind == "stabilizer" then
            body:setAngularDamping(0.35 + (def.damper or 1.0))
        elseif kind == "balloon" then
            self.balloons[#self.balloons + 1] = { dx = item.dx, dy = item.dy, def = def }
        end
    end

    if #self.balloons > 0 then
        local totalLift = 0
        for _, b in ipairs(self.balloons) do
            totalLift = totalLift + (b.def.lift or 1.2)
        end
        self.balloonLift = weight * totalLift / #self.balloons
    end

    if #self.springs > 0 then
        self.springImpulse = totalMass * (self.springs[1].def.jump or 3.0) * 300
    end

    self.spawnX, self.spawnY = C.START_X, bodyY
    return true
end

function World:fireSpring()
    if self.springCooldown > 0 or not self.chassis or #self.springs == 0 then
        return false
    end
    local body = self.chassis
    local bx, by = body:getPosition()
    local ang = body:getAngle()
    for _, s in ipairs(self.springs) do
        local px, py = rot(s.dx, s.dy, ang)
        body:applyLinearImpulse(0, -self.springImpulse / #self.springs, bx + px, by + py)
        FX.sparks(bx + px, by + py)
    end
    self.springCooldown = self.springs[1].def.cooldown or 1.2
    FX.shake(3)
    return true
end

function World:update(dt)
    if dt > 0.1 then
        dt = 0.1
    end
    self.world:update(dt)
    FX.update(dt)

    if self.finished then
        return
    end
    self.time = self.time + dt
    if self.springCooldown > 0 then
        self.springCooldown = self.springCooldown - dt
    end

    local body = self.chassis
    if not body then
        return
    end

    local bx, by = body:getPosition()
    local ang = body:getAngle()
    local vx, vy = body:getLinearVelocity()
    local speed = math.sqrt(vx * vx + vy * vy)

    for _, b in ipairs(self.behaviors) do
        if b.kind == "thrust" or b.kind == "lift" then
            local px, py = rot(b.dx, b.dy, ang)
            if b.kind == "thrust" then
                local ca, sa = math.cos(ang), math.sin(ang)
                body:applyForce(ca * b.force, sa * b.force, bx + px, by + py)
            else
                local ca, sa = math.cos(ang), math.sin(ang)
                body:applyForce(sa * b.force, -ca * b.force, bx + px, by + py)
            end
        elseif b.kind == "wing" then
            local px, py = rot(b.dx, b.dy, ang)
            local lift = b.k * vx * vx
            if lift > b.maxLift then
                lift = b.maxLift
            end
            body:applyForce(0, -lift, bx + px, by + py)
            if b.dragK > 0 then
                body:applyForce(-vx * b.dragK, -vy * b.dragK, bx + px, by + py)
            end
        elseif b.kind == "parachute" then
            local px, py = rot(b.dx, b.dy, ang)
            local drag = b.k * speed * speed
            if drag > b.maxDrag then
                drag = b.maxDrag
            end
            if speed > 1 then
                body:applyForce(-vx / speed * drag, -vy / speed * drag, bx + px, by + py)
            end
        end
    end

    if self.balloonLift then
        for _, ball in ipairs(self.balloons) do
            local px, py = rot(ball.dx, ball.dy, ang)
            body:applyForce(0, -self.balloonLift, bx + px, by + py)
        end
    end

    -- дым из двигателей и пыль из-под колёс
    self.dustTimer = self.dustTimer + dt
    if self.dustTimer > 0.08 and speed > 60 then
        self.dustTimer = 0
        for _, wheel in ipairs(self.wheels) do
            local wx, wy = wheel.body:getPosition()
            local ground = Terrain.heightAt(wx)
            if wy + wheel.radius >= ground - 3 then
                FX.dust(wx, wy + wheel.radius)
            end
        end
        if chassisHasEngine(self) then
            for _, c in ipairs(self.cells) do
                local def = parts.def[c.t]
                if def and def.kind == "engine" then
                    local px, py = rot(c.dx, c.dy, ang)
                    FX.smoke(bx + px - 8, by + py - 12)
                end
            end
        end
    end

    if bx >= C.GOAL_X - 40 then
        self.finished = true
        self.won = true
    elseif by > Terrain.FLOOR - 80 then
        self.finished = true
        self.lost = true
    end

    -- перевернулся и не двигается — проигрыш
    local flipped = (ang > 2.1 and ang < 4.3) or (ang < -0.8 and ang > -4.3)
    if flipped and speed < 45 then
        self.flippedTime = self.flippedTime + dt
        if self.flippedTime > 3.0 then
            self.finished = true
            self.lost = true
        end
    else
        self.flippedTime = 0
    end
end

function World:focus()
    if self.chassis then
        local x, y = self.chassis:getPosition()
        return x, y
    end
    return C.START_X, 400
end

function World:speedKmh()
    if not self.chassis then
        return 0
    end
    local vx, vy = self.chassis:getLinearVelocity()
    return math.sqrt(vx * vx + vy * vy) * 0.12
end

return World
