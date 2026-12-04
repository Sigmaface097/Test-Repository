-- Раскладка интерфейса и попадания мышью.
local C = require("src.const")
local parts = require("src.parts")

local UI = {}

function UI.load()
    UI.font = love.graphics.newFont(16)
    UI.fontSmall = love.graphics.newFont(13)
    UI.fontBig = love.graphics.newFont(28)
    UI.fontHuge = love.graphics.newFont(46)
end

function UI.layout()
    local w, h = love.graphics.getDimensions()
    UI.w, UI.h = w, h

    local cell = C.CELL_UI
    UI.gridW = C.COLS * cell
    UI.gridH = C.ROWS * cell
    UI.gridX = math.floor((w - UI.gridW) * 0.5)
    UI.gridY = 160

    UI.paletteH = 100
    UI.paletteY = h - UI.paletteH - 14

    UI.items = {}
    local size = 78
    local gap = 12
    local n = #parts.order
    local total = n * size + (n - 1) * gap
    local x = math.floor((w - total) * 0.5)
    for i = 1, n do
        UI.items[i] = { t = parts.order[i], x = x, y = UI.paletteY + 12, w = size, h = size }
        x = x + size + gap
    end

    UI.btnPlay = { x = w - 236, y = 26, w = 206, h = 56, label = "ПОЕХАЛИ!" }
    UI.btnClear = { x = 26, y = 26, w = 150, h = 44, label = "Очистить" }
    UI.btnReset = { x = 26, y = 80, w = 150, h = 44, label = "Заново" }

    UI.btnBack = { x = w - 236, y = 26, w = 206, h = 56, label = "В мастерскую" }
    UI.btnRestart = { x = w - 236, y = 92, w = 206, h = 44, label = "Ещё раз" }
end

function UI.hit(btn, x, y)
    return btn and x >= btn.x and x <= btn.x + btn.w and y >= btn.y and y <= btn.y + btn.h
end

function UI.paletteAt(x, y)
    for _, item in ipairs(UI.items or {}) do
        if x >= item.x and x <= item.x + item.w and y >= item.y and y <= item.y + item.h then
            return item.t
        end
    end
    return nil
end

function UI.gridCellAt(x, y)
    if not UI.gridX then
        return nil
    end
    if x < UI.gridX or y < UI.gridY then
        return nil
    end
    local c = math.floor((x - UI.gridX) / C.CELL_UI) + 1
    local r = math.floor((y - UI.gridY) / C.CELL_UI) + 1
    if c >= 1 and r >= 1 and c <= C.COLS and r <= C.ROWS then
        return c, r
    end
    return nil
end

return UI
