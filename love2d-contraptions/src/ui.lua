-- Раскладка интерфейса, шрифт с кириллицей, попадания мышью.
local C = require("src.const")
local parts = require("src.parts")

local UI = {}

function UI.load()
    -- шрифт сгенерирован из DejaVu и покрывает кириллицу:
    -- иначе вместо текста рисовались бы пустые квадратики
    local chars = love.filesystem.read("assets/font_chars.txt")
    if chars then
        local ok, font = pcall(love.graphics.newImageFont, "assets/font.png", chars, 1)
        if ok and font then
            font:setFilter("linear", "linear")
            UI.font = font
        end
    end
    if not UI.font then
        print("[VANTA] шрифт не загрузился, использую стандартный")
        UI.font = love.graphics.newFont(18)
    end
    UI.fontSmall = UI.font
end

function UI.layout()
    local w, h = love.graphics.getDimensions()
    UI.w, UI.h = w, h

    UI.gridW = C.COLS * C.CELL_UI
    UI.gridH = C.ROWS * C.CELL_UI
    UI.gridX = math.floor((w - UI.gridW) * 0.5)
    UI.gridY = 128

    -- палитра: две строки по 10 деталей
    local perRow = 10
    local size, gap = 58, 7
    local rows = math.ceil(#parts.order / perRow)
    local totalW = perRow * size + (perRow - 1) * gap
    local x0 = math.floor((w - totalW) * 0.5)
    UI.paletteH = rows * size + (rows - 1) * gap + 52
    UI.paletteY = h - UI.paletteH

    UI.items = {}
    for i, t in ipairs(parts.order) do
        local idx = i - 1
        local col = idx % perRow
        local row = math.floor(idx / perRow)
        UI.items[#UI.items + 1] = {
            t = t,
            x = x0 + col * (size + gap),
            y = UI.paletteY + 34 + row * (size + gap),
            w = size,
            h = size,
        }
    end

    UI.btnPlay = { x = w - 226, y = 22, w = 200, h = 52, label = "ПОЕХАЛИ!" }
    UI.btnClear = { x = 22, y = 22, w = 140, h = 40, label = "Очистить" }
    UI.btnReset = { x = 22, y = 70, w = 140, h = 40, label = "Заново" }
    UI.btnBack = { x = w - 226, y = 22, w = 200, h = 52, label = "Мастерская" }
    UI.btnRestart = { x = w - 226, y = 82, w = 200, h = 40, label = "Ещё раз" }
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
