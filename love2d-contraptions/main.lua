-- VANTA Contraptions — конструктор машин на LÖVE 2D.
-- Сборка деталей на сетке, потом физический запуск: доехать до флага.

local C = require("src.const")
local parts = require("src.parts")
local Grid = require("src.grid")
local World = require("src.world")
local Draw = require("src.draw")
local UI = require("src.ui")
local Audio = require("src.audio")
local Compat = require("src.compat")

local app = {
    state = "build", -- build | play | result
    grid = nil,
    world = nil,
    selected = "frame",
    camX = 0,
    camY = 0,
    notice = nil,
    noticeTimer = 0,
    hover = nil,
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
    app.noticeTimer = 2.5
end

local function resetAll()
    app.grid = newGrid()
    app.world = nil
    app.state = "build"
    app.camX = 0
    app.camY = 0
    app.selected = "frame"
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

function love.load()
    love.graphics.setDefaultFilter("nearest", "nearest")
    Compat.check()
    if Compat.problem then
        error(Compat.problem, 0)
    end
    UI.load()
    UI.layout()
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

    if app.state == "build" then
        local mx, my = love.mouse.getPosition()
        local c, r = UI.gridCellAt(mx, my)
        if c then
            app.hover = { c = c, r = r }
        else
            app.hover = nil
        end
        return
    end

    -- play / result
    local world = app.world
    if not world then
        app.state = "build"
        return
    end
    world:update(dt)

    local fx, fy = world:focus()
    local targetX = fx - love.graphics.getWidth() * 0.35
    local targetY = fy - love.graphics.getHeight() * 0.55
    app.camX = app.camX + (targetX - app.camX) * math.min(1, dt * 6)
    app.camY = app.camY + (targetY - app.camY) * math.min(1, dt * 6)

    if world.finished and app.state ~= "result" then
        app.state = "result"
        Audio.play(world.won and "win" or "lose")
    end
end

local function drawHud()
    love.graphics.setFont(UI.font)
    if app.state == "build" then
        Draw.button(UI.btnPlay, UI.hit(UI.btnPlay, love.mouse.getPosition()), UI.font)
        Draw.button(UI.btnClear, UI.hit(UI.btnClear, love.mouse.getPosition()), UI.font)
        Draw.button(UI.btnReset, UI.hit(UI.btnReset, love.mouse.getPosition()), UI.font)
        love.graphics.setColor(0.75, 0.8, 0.9, 1)
        love.graphics.print("Собери машину на сетке и жми «Поехали!»", 200, 32)
        love.graphics.print("ЛКМ — поставить, ПКМ — убрать", 200, 58)
    else
        Draw.button(UI.btnBack, UI.hit(UI.btnBack, love.mouse.getPosition()), UI.font)
        Draw.button(UI.btnRestart, UI.hit(UI.btnRestart, love.mouse.getPosition()), UI.font)
        love.graphics.setColor(0.75, 0.8, 0.9, 1)
        local px = math.floor(app.world.chassis and app.world.chassis:getX() or 0)
        love.graphics.print("Пройдено: " .. px .. " / " .. C.GOAL_X .. "   Время: " ..
            string.format("%.1f", app.world.time) .. " с", 30, 32)
    end

    -- версия движка в углу
    if Compat.text then
        love.graphics.setFont(UI.fontSmall)
        love.graphics.setColor(0.55, 0.6, 0.72, 1)
        local label = "LÖVE " .. Compat.text
        if not Compat.ok then
            label = label .. "  (нужна 11.5)"
        end
        love.graphics.print(label, 12, love.graphics.getHeight() - 20)
    end

    if app.notice then
        love.graphics.setFont(UI.fontBig)
        love.graphics.setColor(0.95, 0.35, 0.42, 1)
        local tw = UI.fontBig:getWidth(app.notice)
        love.graphics.print(app.notice, (love.graphics.getWidth() - tw) * 0.5, 120)
    end
end

local function drawResult()
    local w, h = love.graphics.getDimensions()
    love.graphics.setColor(0, 0, 0, 0.55)
    love.graphics.rectangle("fill", 0, 0, w, h)
    love.graphics.setFont(UI.fontHuge)
    local text = app.world.won and "ДОЕХАЛИ!" or "РАЗБИЛСЯ"
    local color = app.world.won and C.COL.lime or C.COL.magenta
    love.graphics.setColor(color[1], color[2], color[3], 1)
    local tw = UI.fontHuge:getWidth(text)
    love.graphics.print(text, (w - tw) * 0.5, h * 0.34)
    love.graphics.setFont(UI.font)
    love.graphics.setColor(1, 1, 1, 0.9)
    local hint = "R — ещё раз,   Пробел — в мастерскую"
    local hw = UI.font:getWidth(hint)
    love.graphics.print(hint, (w - hw) * 0.5, h * 0.34 + 80)
end

function love.draw()
    Draw.sky()

    if app.state == "build" then
        Draw.terrain(0, 90)
        Draw.buildGrid(app, UI)
        Draw.palette(app, UI)
    else
        Draw.terrain(app.camX, app.camY)
        Draw.contraption(app.world, app.camX, app.camY)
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
                app.state = "build"
                app.world = nil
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
            app.state = "build"
            app.world = nil
        end
    elseif key == "r" then
        if app.state == "build" then
            resetAll()
        else
            launch()
        end
    elseif key == "c" and app.state == "build" then
        app.grid:clear()
    elseif key == "escape" then
        if app.state ~= "build" then
            app.state = "build"
            app.world = nil
        else
            love.event.quit()
        end
    end
end

-- для тестов
return app
