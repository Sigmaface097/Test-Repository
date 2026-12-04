-- Физический мир: рельеф, собранная машина, условия победы.
local C = require("src.const")
local parts = require("src.parts")

local World = {}
World.__index = World

World.PIT_FROM = 1560
World.PIT_TO = 1760
World.FLOOR = 1500

function World.heightAt(x)
    if x < 780 then
        return 470
    end
    local t = (x - 780) / 950
    local h = 470
        - 125 * math.sin(t * 1.7)
        + 55 * math.sin(t * 0.6 + 1.2)
        - 30 * math.sin(t * 2.9)
    if h > 470 then
        h = 470
    end
    if h < 240 then
        h = 240
    end
    return h
end

function World.isPit(x)
    return x > World.PIT_FROM and x < World.PIT_TO
end

function World.new()
    local self = setmetatable({}, World)
    self.world = love.physics.newWorld(0, C.GRAVITY, true)
    self.chassis = nil
    self.cells = {}
    self.wheels = {}
    self.balloons = {}
    self.balloonLift = 0
    self.won = false
    self.lost = false
    self.finished = false
    self.time = 0
    self:buildTerrain()
    return self
end

function World:buildTerrain()
    local step = C.CELL
    local x = -600
    while x < C.GOAL_X + 1600 do
        if not World.isPit(x + step * 0.5) then
            local top = World.heightAt(x + step * 0.5)
            local h = World.FLOOR - top
            local body = love.physics.newBody(self.world, x + step * 0.5, top + h * 0.5, "static")
            local shape = love.physics.newRectangleShape(step * 0.5, h * 0.5)
            local fixture = love.physics.newFixture(body, shape, 1)
            fixture:setFriction(0.95)
        end
        x = x + step
    end

    -- стартовая площадка (чтобы машина не проваливалась)
    local startBody = love.physics.newBody(self.world, C.START_X, 500, "static")
    love.physics.newFixture(startBody, love.physics.newRectangleShape(120, 20), 1)
end

-- Собирает машину из сетки и ставит её на старт.
function World:spawnFromGrid(grid)
    local cell = C.CELL
    local connected = grid:connected()

    local minC, maxC, minR, maxR = math.huge, -math.huge, math.huge, -math.huge
    local list = {}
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

    local lowest = 0
    for _, item in ipairs(list) do
        item.dx = (item.c - cx) * cell
        item.dy = (item.r - cy) * cell
        local def = parts.def[item.t]
        local bottom = item.dy + cell * 0.5
        if def.kind == "wheel" then
            bottom = item.dy + def.radius
        end
        if bottom > lowest then
            lowest = bottom
        end
    end

    local ground = World.heightAt(C.START_X)
    local bodyY = ground - lowest - 14
    local body = love.physics.newBody(self.world, C.START_X, bodyY, "dynamic")
    body:setFixedRotation(false)

    local wheelMass = 0
    for _, item in ipairs(list) do
        local def = parts.def[item.t]
        if def.kind == "frame" then
            local shape = love.physics.newRectangleShape(item.dx, item.dy, cell * 0.92, cell * 0.92)
            local fixture = love.physics.newFixture(body, shape, def.density or 1.0)
            fixture:setFriction(0.7)
            self.cells[#self.cells + 1] = { dx = item.dx, dy = item.dy, t = item.t }
        elseif def.kind == "wheel" then
            local wheelBody = love.physics.newBody(self.world, C.START_X + item.dx, bodyY + item.dy, "dynamic")
            local fixture = love.physics.newFixture(wheelBody, love.physics.newCircleShape(def.radius), def.density or 1.0)
            fixture:setFriction(1.4)
            local joint = love.physics.newRevoluteJoint(body, wheelBody, C.START_X + item.dx, bodyY + item.dy, false)
            if def.motor then
                joint:setMotorEnabled(true)
                joint:setMotorSpeed(def.motor_speed or 12)
                joint:setMaxMotorTorque(def.motor_torque or 20000)
            end
            wheelMass = wheelMass + wheelBody:getMass()
            self.wheels[#self.wheels + 1] = {
                body = wheelBody,
                radius = def.radius,
                motor = def.motor and true or false,
                joint = joint,
            }
        elseif def.kind == "balloon" then
            self.balloons[#self.balloons + 1] = { dx = item.dx, dy = item.dy }
        end
    end

    -- шары поднимают вверх: сила пропорциональна суммарному весу
    if #self.balloons > 0 then
        local total = body:getMass() + wheelMass
        self.balloonLift = total * C.GRAVITY * C.BALLOON_LIFT / #self.balloons
    end

    self.chassis = body
    return true
end

function World:update(dt)
    if dt > 0.1 then
        dt = 0.1
    end
    self.world:update(dt)
    if self.finished then
        return
    end
    self.time = self.time + dt

    local body = self.chassis
    if not body then
        return
    end

    if #self.balloons > 0 then
        local bx, by = body:getPosition()
        local ang = body:getAngle()
        local ca, sa = math.cos(ang), math.sin(ang)
        for _, off in ipairs(self.balloons) do
            local px = bx + off.dx * ca - off.dy * sa
            local py = by + off.dx * sa + off.dy * ca
            body:applyForce(0, -self.balloonLift, px, py)
        end
    end

    local x, y = body:getPosition()
    if x >= C.GOAL_X - 40 then
        self.finished = true
        self.won = true
    elseif y > World.FLOOR - 20 then
        self.finished = true
        self.won = false
    end
end

function World:focus()
    if self.chassis then
        local x, y = self.chassis:getPosition()
        return x, y
    end
    return C.START_X, 400
end

return World
