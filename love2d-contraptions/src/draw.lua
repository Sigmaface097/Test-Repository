-- Отрисовка: PNG-спрайты, рельеф, сетка, интерфейс.
local C = require("src.const")
local parts = require("src.parts")
local Terrain = require("src.terrain")
local FX = require("src.fx")

local Draw = {}
local images = {}

function Draw.load()
    for _, t in ipairs(parts.order) do
        local path = "assets/parts/" .. t .. ".png"
        local ok, img = pcall(love.graphics.newImage, path)
        if ok and img then
            img:setFilter("linear", "linear")
            images[t] = img
        else
            print("[VANTA] не найден спрайт: " .. path)
        end
    end
end

function Draw.image(t)
    return images[t]
end

function Draw.part(t, x, y, size, angle, alpha)
    local img = images[t]
    if not img then
        love.graphics.setColor(1, 0, 1, 1)
        love.graphics.rectangle("fill", x - size * 0.5, y - size * 0.5, size, size)
        return
    end
    local s = size / img:getWidth()
    love.graphics.setColor(1, 1, 1, alpha or 1)
    love.graphics.draw(img, x, y, angle or 0, s, s, img:getWidth() * 0.5, img:getHeight() * 0.5)
end

function Draw.text(str, x, y, scale, align, font)
    font = font or love.graphics.getFont()
    if not font then
        return
    end
    scale = scale or 1
    love.graphics.setFont(font)
    local w = font:getWidth(str) * scale
    local dx = 0
    if align == "center" then
        dx = -w * 0.5
    elseif align == "right" then
        dx = -w
    end
    love.graphics.push()
    love.graphics.translate(math.floor(x + dx), math.floor(y))
    love.graphics.scale(scale, scale)
    love.graphics.print(str, 0, 0)
    love.graphics.pop()
end

---------------------------------------------------------------- небо ----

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
    love.graphics.setColor(1, 1, 1, 0.30)
    for i = 1, 70 do
        local sx = (i * 137.5) % w
        local sy = (i * 71.3) % (h * 0.65)
        love.graphics.circle("fill", sx, sy, (i % 4 == 0) and 1.7 or 1)
    end
end

------------------------------------------------------------- машина ----

function Draw.contraption(worldObj, camX, camY)
    local body = worldObj.chassis
    if not body then
        return
    end
    local bx, by = body:getPosition()
    local angle = body:getAngle()
    local ca, sa = math.cos(angle), math.sin(angle)

    for _, cell in ipairs(worldObj.cells) do
        local px = bx + cell.dx * ca - cell.dy * sa - camX
        local py = by + cell.dx * sa + cell.dy * ca - camY
        Draw.part(cell.t, px, py, C.CELL, angle)
    end

    for _, wheel in ipairs(worldObj.wheels) do
        local wx, wy = wheel.body:getPosition()
        Draw.part(wheel.kind, wx - camX, wy - camY, C.CELL * 1.25, wheel.body:getAngle())
    end
end

------------------------------------------------------------- экраны ----

function Draw.buildGrid(app, ui)
    local cell = C.CELL_UI
    love.graphics.setColor(0.10, 0.12, 0.20, 0.72)
    love.graphics.rectangle("fill", ui.gridX - 12, ui.gridY - 12, ui.gridW + 24, ui.gridH + 24, 14, 14)

    for c = 1, C.COLS do
        for r = 1, C.ROWS do
            local x = ui.gridX + (c - 1) * cell
            local y = ui.gridY + (r - 1) * cell
            love.graphics.setColor(0.18, 0.21, 0.32, 0.65)
            love.graphics.rectangle("fill", x + 2, y + 2, cell - 4, cell - 4, 8, 8)
        end
    end

    if app.hover then
        local x = ui.gridX + (app.hover.c - 1) * cell
        local y = ui.gridY + (app.hover.r - 1) * cell
        love.graphics.setColor(0.13, 0.83, 0.93, 0.28)
        love.graphics.rectangle("fill", x + 2, y + 2, cell - 4, cell - 4, 8, 8)
        love.graphics.setColor(0.13, 0.83, 0.93, 0.8)
        love.graphics.setLineWidth(2)
        love.graphics.rectangle("line", x + 2, y + 2, cell - 4, cell - 4, 8, 8)
        love.graphics.setLineWidth(1)
    end

    for _, cellData in pairs(app.grid.cells) do
        local x = ui.gridX + (cellData.c - 1) * cell + cell * 0.5
        local y = ui.gridY + (cellData.r - 1) * cell + cell * 0.5
        Draw.part(cellData.t, x, y, cell * 0.92, 0)
    end
end

function Draw.palette(app, ui)
    local w, h = love.graphics.getDimensions()
    love.graphics.setColor(0.08, 0.09, 0.15, 0.95)
    love.graphics.rectangle("fill", 0, ui.paletteY - 30, w, h - ui.paletteY + 30)

    for _, item in ipairs(ui.items) do
        local selected = (app.selected == item.t)
        local hovered = app.paletteHover == item.t
        love.graphics.setColor(selected and 0.18 or 0.06,
            selected and 0.21 or 0.07,
            selected and 0.32 or 0.12, 0.95)
        love.graphics.rectangle("fill", item.x, item.y, item.w, item.h, 10, 10)
        love.graphics.setColor(selected and 0.13 or (hovered and 0.45 or 0.28),
            selected and 0.83 or (hovered and 0.60 or 0.32),
            selected and 0.93 or (hovered and 0.80 or 0.48), 1)
        love.graphics.setLineWidth(selected and 3 or 1)
        love.graphics.rectangle("line", item.x, item.y, item.w, item.h, 10, 10)
        love.graphics.setLineWidth(1)
        Draw.part(item.t, item.x + item.w * 0.5, item.y + item.h * 0.5, item.w * 0.72, 0)
    end

    -- подпись выбранной/наведённой детали
    local active = app.paletteHover or app.selected
    local def = parts.def[active]
    if def then
        love.graphics.setColor(0.80, 0.86, 0.96, 1)
        Draw.text(def.name, 20, ui.paletteY - 26, 0.85)
        if def.hint then
            love.graphics.setColor(0.55, 0.60, 0.72, 1)
            Draw.text(def.hint, 240, ui.paletteY - 26, 0.7, "left", ui.fontSmall)
        end
    end
end

return Draw
