-- VANTA Contraptions — конструктор машин на LÖVE 11.5.
-- Сборка на сетке → физический заезд до флага.
local C = require("src.const")
local parts = require("src.parts")
local Grid = require("src.grid")
local World = require("src.world")
local Draw = require("src.draw")
local UI = require("src.ui")
local Audio = require("src.audio")
local Terrain = require("src.terrain")
local FX = require("src.fx")
local Compat = require("src.compat")

local app = {
    state = "build", -- build | play | result
    grid = nil,
    world = nil,
    selected = "frame_wood",
    camX = 0,
    camY = 0,
    hover = nil,
    paletteHover = nil,
    notice = nil,
    noticeTimer = 0,
}

local function newGrid()
    local grid = Grid.new(C.COLS, C.ROWS)
    for _, item in ipairs(parts.starter()) do
        grid:set(item[1], item[2], item[3])
    end
    return grid
end

local function say(text)
    app.notice = text
    app.noticeTimer = 2.2
end

local function resetAll()
    app.grid = newGrid()
    app.world = nil
    app.state = "build"
    app.camX = 0
    app.camY = 0
    app.selected = "frame_wood"
    FX.reset()
end

local function hasPower(world)
    if not world then
        return false
    end
    for _, cell in ipairs(world.cells) do
        local def = parts.def[cell.t]
        if def and (def.kind == "engine" or def.kind == "thrust") then
            return true
        end
    end
    return false
end

local function launch()
    if not app.grid:hasSeat() then
        say("Нужна кабина — это сердце машины")
        return
    end
    if app.grid:count() < 2 then
        say("Слишком мало деталей")
        return
    end
    FX.reset()
    app.world = World.new()
    if not app.world:spawnFromGrid(app.grid) then
        say("Не удалось собрать машину")
        return
    end
    app.state = "play"
    local x, y = app.world:focus()
    app.camX = x - love.graphics.getWidth() * 0.35
    app.camY = y - love.graphics.getHeight() * 0.55
    Audio.play("launch")
end

local function backToBuild()
    app.state = "build"
    app.world = nil
    Audio.updateEngine(0, false)
    FX.reset()
end

function love.load()
    love.graphics.setDefaultFilter("linear", "linear")
    Compat.check()
    if Compat.problem then
        error(Compat.problem, 0)
    end
    UI.load()
    UI.layout()
    Draw.load()
    Audio.load()
    resetAll()
end

function love.resize()
    UI.layout()
end

function love.update(dt)
    UI.layout()

    if app.noticeTimer > 0 then
        app.noticeTimer = app.noticeTimer - dt
        if app.noticeTimer <= 0 then
            app.notice = nil
        end
    end

    local mx, my = love.mouse.getPosition()

    if app.state == "build" then
        local c, r = UI.gridCellAt(mx, my)
        app.hover = c and { c = c, r = r } or nil
        app.paletteHover = UI.paletteAt(mx, my)
        return
    end

    local world = app.world
    if not world then
        backToBuild()
        return
    end

    world:update(dt)

    local fx, fy = world:focus()
    local targetX = fx - love.graphics.getWidth() * 0.35
    local targetY = fy - love.graphics.getHeight() * 0.55
    app.camX = app.camX + (targetX - app.camX) * math.min(1, dt * 5)
    app.camY = app.camY + (targetY - app.camY) * math.min(1, dt * 5)

    Audio.updateEngine(world:speedKmh() * 8, hasPower(world) and app.state ~= "result")

    if world.finished and app.state ~= "result" then
        app.state = "result"
        Audio.updateEngine(0, false)
        if world.won then
            Audio.play("win")
            FX.shake(4)
        else
            Audio.play("lose")
            FX.shake(6)
        end
    end
end

local function drawButtonHud(btn)
    local mx, my = love.mouse.getPosition()
    local hot = UI.hit(btn, mx, my)
    love.graphics.setColor(hot and 0.20 or 0.10, hot and 0.24 or 0.12, hot and 0.36 or 0.20, 0.95)
    love.graphics.rectangle("fill", btn.x, btn.y, btn.w, btn.h, 10, 10)
    love.graphics.setColor(0.13, 0.83, 0.93, 1)
    love.graphics.setLineWidth(2)
    love.graphics.rectangle("line", btn.x, btn.y, btn.w, btn.h, 10, 10)
    love.graphics.setLineWidth(1)
    love.graphics.setColor(1, 1, 1, 1)
    Draw.text(btn.label, btn.x + btn.w * 0.5, btn.y + btn.h * 0.5 - 10, 0.85, "center")
end

local function drawHud()
    if app.state == "build" then
        drawButtonHud(UI.btnPlay)
        drawButtonHud(UI.btnClear)
        drawButtonHud(UI.btnReset)
        love.graphics.setColor(0.82, 0.86, 0.95, 1)
        Draw.text("ЛКМ — поставить, ПКМ — убрать", 186, 26, 0.7)
        Draw.text("Пробел — поехали", 186, 52, 0.7)
    else
        drawButtonHud(UI.btnBack)
        drawButtonHud(UI.btnRestart)
        local world = app.world
        love.graphics.setColor(0.82, 0.86, 0.95, 1)
        local kmh = world:speedKmh()
        Draw.text(string.format("Скорость: %d км/ч", math.floor(kmh)), 20, 22, 0.75)
        Draw.text(string.format("Время: %.1f с", world.time), 20, 48, 0.75)
        Draw.text(string.format("До финиша: %d", math.max(0, math.floor(C.GOAL_X - (world.chassis and world.chassis:getX() or 0)))),
            20, 74, 0.75)
        Draw.text("S — пружина, R — заново, Пробел — в мастерскую", 20, 108, 0.6)
    end

    if Compat.text then
        love.graphics.setColor(0.45, 0.50, 0.62, 1)
        Draw.text("LÖVE " .. Compat.text, 12, love.graphics.getHeight() - 22, 0.6)
    end

    if app.notice then
        love.graphics.setColor(0.95, 0.35, 0.42, 1)
        Draw.text(app.notice, love.graphics.getWidth() * 0.5, 96, 1.1, "center")
    end
end

local function drawResult()
    local w, h = love.graphics.getDimensions()
    love.graphics.setColor(0, 0, 0, 0.6)
    love.graphics.rectangle("fill", 0, 0, w, h)
    local world = app.world
    local text = world.won and "ДОЕХАЛИ!" or (world.lost and "НЕ ПОЛУЧИЛОСЬ" or "ГОТОВО")
    love.graphics.setColor(world.won and 0.62 or 0.89, world.won and 0.95 or 0.23, world.won and 0.35 or 0.63, 1)
    Draw.text(text, w * 0.5, h * 0.32, 2.4, "center")
    love.graphics.setColor(0.9, 0.93, 0.98, 1)
    Draw.text("R — ещё раз,  Пробел — в мастерскую", w * 0.5, h * 0.32 + 90, 0.8, "center")
end

function love.draw()
    Draw.sky()

    if app.state == "build" then
        Terrain.draw(0, 100, love.graphics.getWidth(), love.graphics.getHeight())
        Draw.buildGrid(app, UI)
        Draw.palette(app, UI)
    else
        local sx, sy = FX.offset()
        local camX = app.camX + sx
        local camY = app.camY + sy
        Terrain.draw(camX, camY, love.graphics.getWidth(), love.graphics.getHeight())
        Terrain.drawGoal(camX, camY)
        Draw.contraption(app.world, camX, camY)
        FX.draw(camX, camY)
        if app.state == "result" then
            drawResult()
        end
    end

    drawHud()
end

function love.mousepressed(x, y, button)
    UI.layout()

    if button == 1 then
        if app.state == "build" then
            local t = UI.paletteAt(x, y)
            if t then
                app.selected = t
                Audio.play("click")
                return
            end
            if UI.hit(UI.btnPlay, x, y) then
                launch()
                return
            end
            if UI.hit(UI.btnClear, x, y) then
                app.grid:clear()
                Audio.play("remove")
                return
            end
            if UI.hit(UI.btnReset, x, y) then
                resetAll()
                Audio.play("click")
                return
            end
            local c, r = UI.gridCellAt(x, y)
            if c then
                local existing = app.grid:get(c, r)
                if existing and existing.t == app.selected then
                    app.grid:remove(c, r)
                    Audio.play("remove")
                else
                    app.grid:set(c, r, app.selected)
                    Audio.play("place")
                end
            end
        else
            if UI.hit(UI.btnBack, x, y) or app.state == "result" then
                backToBuild()
                Audio.play("click")
                return
            end
            if UI.hit(UI.btnRestart, x, y) then
                launch()
                return
            end
        end
    elseif button == 2 and app.state == "build" then
        local c, r = UI.gridCellAt(x, y)
        if c then
            app.grid:remove(c, r)
            Audio.play("remove")
        end
    end
end

function love.keypressed(key)
    if key == "space" then
        if app.state == "build" then
            launch()
        else
            backToBuild()
        end
    elseif key == "r" then
        if app.state == "build" then
            resetAll()
        else
            launch()
        end
    elseif key == "c" and app.state == "build" then
        app.grid:clear()
    elseif key == "s" and app.state == "play" then
        if app.world:fireSpring() then
            Audio.playJump()
        end
    elseif key == "m" then
        local on = Audio.toggleMusic()
        say(on and "Музыка включена" or "Музыка выключена")
    elseif key == "escape" then
        if app.state ~= "build" then
            backToBuild()
        else
            love.event.quit()
        end
    end
end

return app
