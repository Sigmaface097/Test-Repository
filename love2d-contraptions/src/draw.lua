-- Вся отрисовка: небо, рельеф, детали, сетка, HUD.
local C = require("src.const")
local parts = require("src.parts")

local Draw = {}

local function setColor(tbl, alpha)
    love.graphics.setColor(tbl[1], tbl[2], tbl[3], alpha or (tbl[4] or 1))
end

Draw.setColor = setColor

---------------------------------------------------------------- детали ----

local function drawFrame(x, y, s)
    local h = s * 0.92
    setColor(C.COL.wood)
    love.graphics.rectangle("fill", x - h * 0.5, y - h * 0.5, h, h, 5, 5)
    setColor(C.COL.wood_dark)
    love.graphics.setLineWidth(2)
    love.graphics.rectangle("line", x - h * 0.5, y - h * 0.5, h, h, 5, 5)
    love.graphics.setLineWidth(1)
    love.graphics.line(x - h * 0.34, y - h * 0.28, x + h * 0.34, y - h * 0.28)
    love.graphics.line(x - h * 0.34, y + h * 0.06, x + h * 0.34, y + h * 0.06)
end

local function drawWheelShape(x, y, r, angle, isMotor)
    setColor(C.COL.metal_dark)
    love.graphics.circle("fill", x, y, r)
    setColor(isMotor and C.COL.magenta or C.COL.metal)
    love.graphics.circle("fill", x, y, r * 0.72)
    setColor(C.COL.metal_dark)
    love.graphics.setLineWidth(2)
    for i = 0, 3 do
        local a = angle + i * math.pi * 0.5
        love.graphics.line(
            x + math.cos(a) * r * 0.18, y + math.sin(a) * r * 0.18,
            x + math.cos(a) * r * 0.62, y + math.sin(a) * r * 0.62
        )
    end
    love.graphics.setLineWidth(1)
    setColor(C.COL.ink)
    love.graphics.circle("line", x, y, r)
    love.graphics.circle("fill", x, y, r * 0.16)
end

local function drawSeatShape(x, y, s)
    local h = s * 0.92
    setColor(C.COL.cyan)
    love.graphics.rectangle("fill", x - h * 0.5, y - h * 0.5, h, h, 7, 7)
    setColor(C.COL.ink)
    love.graphics.setLineWidth(2)
    love.graphics.rectangle("line", x - h * 0.5, y - h * 0.5, h, h, 7, 7)
    love.graphics.setLineWidth(1)
    -- глазки
    setColor(C.COL.white)
    love.graphics.circle("fill", x - h * 0.16, y - h * 0.08, h * 0.13)
    love.graphics.circle("fill", x + h * 0.16, y - h * 0.08, h * 0.13)
    setColor(C.COL.ink)
    love.graphics.circle("fill", x - h * 0.14, y - h * 0.06, h * 0.06)
    love.graphics.circle("fill", x + h * 0.18, y - h * 0.06, h * 0.06)
end

local function drawBalloonShape(x, y, s)
    local r = s * 0.42
    local topY = y - s * 0.75
    setColor(C.COL.ink)
    love.graphics.setLineWidth(1.5)
    love.graphics.line(x, y - s * 0.2, x, topY + r * 0.9)
    love.graphics.setLineWidth(1)
    setColor(C.COL.balloon)
    love.graphics.circle("fill", x, topY, r)
    setColor(C.COL.white, 0.55)
    love.graphics.circle("fill", x - r * 0.3, topY - r * 0.35, r * 0.25)
    setColor(C.COL.ink)
    love.graphics.circle("line", x, topY, r)
end

-- Деталь по её типу в экранных координатах.
function Draw.part(t, x, y, s, angle)
    s = s or C.CELL
    local def = parts.def[t]
    if not def then
        return
    end
    if def.kind == "wheel" then
        drawWheelShape(x, y, def.radius * (s / C.CELL), angle or 0, def.motor)
    elseif def.seat then
        drawSeatShape(x, y, s)
    elseif def.kind == "balloon" then
        drawBalloonShape(x, y, s)
    else
        drawFrame(x, y, s)
    end
end

--------------------------------------------------------------- сцены ----

function Draw.sky()
    local w, h = love.graphics.getDimensions()
    local steps = 24
    for i = 0, steps - 1 do
        local t = i / (steps - 1)
        local r = C.SKY_TOP[1] + (C.SKY_BOT[1] - C.SKY_TOP[1]) * t
        local g = C.SKY_TOP[2] + (C.SKY_BOT[2] - C.SKY_TOP[2]) * t
        local b = C.SKY_TOP[3] + (C.SKY_BOT[3] - C.SKY_TOP[3]) * t
        love.graphics.setColor(r, g, b, 1)
        love.graphics.rectangle("fill", 0, h * i / steps, w, h / steps + 1)
    end
    -- звёзды
    love.graphics.setColor(1, 1, 1, 0.35)
    for i = 1, 60 do
        local sx = (i * 137.5) % w
        local sy = (i * 71.3) % (h * 0.6)
        love.graphics.circle("fill", sx, sy, (i % 3 == 0) and 1.6 or 1)
    end
end

function Draw.terrain(camX, camY)
    local fromX = camX - 100
    local toX = camX + love.graphics.getWidth() + 100
    local step = C.CELL
    local world = require("src.world")

    local x = math.floor(fromX / step) * step
    while x < toX do
        if not world.isPit(x + step * 0.5) then
            local top = world.heightAt(x + step * 0.5)
            setColor(C.COL.grass)
            love.graphics.rectangle("fill", x - camX - 1, top - camY, step + 2, 12)
            setColor(C.COL.dirt)
            love.graphics.rectangle("fill", x - camX - 1, top + 10 - camY, step + 2, 420)
        end
        x = x + step
    end

    -- финишный флаг
    local gx = C.GOAL_X - camX
    local gy = world.heightAt(C.GOAL_X) - camY
    love.graphics.setColor(0.9, 0.9, 0.95, 1)
    love.graphics.rectangle("fill", gx, gy - 130, 5, 130)
    setColor(C.COL.lime)
    love.graphics.polygon("fill", gx + 5, gy - 130, gx + 75, gy - 110, gx + 5, gy - 88)
    love.graphics.setColor(0, 0, 0, 0.5)
    love.graphics.print("ФИНИШ", gx - 12, gy - 160)
end

function Draw.contraption(worldObj, camX, camY)
    local body = worldObj.chassis
    if not body then
        return
    end
    local bx, by = body:getPosition()
    local angle = body:getAngle()

    for _, cell in ipairs(worldObj.cells) do
        local ox, oy = cell.dx, cell.dy
        local ca, sa = math.cos(angle), math.sin(angle)
        local px = bx + ox * ca - oy * sa - camX
        local py = by + ox * sa + oy * ca - camY
        Draw.part(cell.t, px, py, C.CELL, angle)
    end

    for _, wheel in ipairs(worldObj.wheels) do
        local wx, wy = wheel.body:getPosition()
        local def = parts.def[wheel.motor and "motor" or "wheel"]
        drawWheelShape(wx - camX, wy - camY, wheel.radius, wheel.body:getAngle(), wheel.motor)
        if def and wheel.motor then
            setColor(C.COL.lime)
            love.graphics.circle("fill", wx - camX, wy - camY, 2.5)
        end
    end

    for _, off in ipairs(worldObj.balloons) do
        local ca, sa = math.cos(angle), math.sin(angle)
        local px = bx + off.dx * ca - off.dy * sa - camX
        local py = by + off.dx * sa + off.dy * ca - camY
        drawBalloonShape(px, py, C.CELL)
    end
end

------------------------------------------------------------ интерфейс ----

function Draw.button(btn, hot, font)
    setColor(hot and C.COL.panel_hi or C.COL.panel)
    love.graphics.rectangle("fill", btn.x, btn.y, btn.w, btn.h, 10, 10)
    setColor(C.COL.cyan)
    love.graphics.setLineWidth(2)
    love.graphics.rectangle("line", btn.x, btn.y, btn.w, btn.h, 10, 10)
    love.graphics.setLineWidth(1)
    love.graphics.setFont(font or love.graphics.getFont())
    local f = love.graphics.getFont()
    local tw = f:getWidth(btn.label)
    setColor(C.COL.white)
    love.graphics.print(btn.label, btn.x + (btn.w - tw) * 0.5, btn.y + (btn.h - f:getHeight()) * 0.5)
end

function Draw.buildGrid(app, ui)
    local cell = C.CELL_UI
    -- подложка
    setColor(C.COL.panel, 0.55)
    love.graphics.rectangle("fill", ui.gridX - 10, ui.gridY - 10, ui.gridW + 20, ui.gridH + 20, 12, 12)

    for c = 1, C.COLS do
        for r = 1, C.ROWS do
            local x = ui.gridX + (c - 1) * cell
            local y = ui.gridY + (r - 1) * cell
            setColor(C.COL.panel_hi, 0.5)
            love.graphics.rectangle("fill", x + 1, y + 1, cell - 2, cell - 2, 6, 6)
        end
    end

    -- подсветка клетки под курсором
    if app.hover then
        local x = ui.gridX + (app.hover.c - 1) * cell
        local y = ui.gridY + (app.hover.r - 1) * cell
        setColor(C.COL.cyan, 0.35)
        love.graphics.rectangle("fill", x + 1, y + 1, cell - 2, cell - 2, 6, 6)
    end

    for _, cellData in pairs(app.grid.cells) do
        local x = ui.gridX + (cellData.c - 1) * cell + cell * 0.5
        local y = ui.gridY + (cellData.r - 1) * cell + cell * 0.5
        Draw.part(cellData.t, x, y, cell, 0)
    end
end

function Draw.palette(app, ui)
    setColor(C.COL.panel, 0.9)
    love.graphics.rectangle("fill", 0, ui.paletteY, love.graphics.getWidth(), ui.paletteH + 12)
    for _, item in ipairs(ui.items) do
        local selected = (app.selected == item.t)
        setColor(selected and C.COL.panel_hi or C.COL.ink, selected and 1 or 0.6)
        love.graphics.rectangle("fill", item.x, item.y, item.w, item.h, 10, 10)
        setColor(selected and C.COL.cyan or C.COL.panel_hi)
        love.graphics.setLineWidth(selected and 3 or 1)
        love.graphics.rectangle("line", item.x, item.y, item.w, item.h, 10, 10)
        love.graphics.setLineWidth(1)
        local iconY = item.y + item.h * 0.5 - 6
        if item.t == "balloon" then
            iconY = iconY + 14 -- шар рисуется выше центра, сдвигаем внутрь рамки
        end
        Draw.part(item.t, item.x + item.w * 0.5, iconY, 46, 0)
        setColor(selected and C.COL.white or C.COL.metal)
        love.graphics.setFont(ui.fontSmall)
        local label = parts.def[item.t].name
        local tw = ui.fontSmall:getWidth(label)
        love.graphics.print(label, item.x + (item.w - tw) * 0.5, item.y + item.h - 22)
    end
end

return Draw
