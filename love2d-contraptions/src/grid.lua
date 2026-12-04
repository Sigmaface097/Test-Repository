-- Сетка сборки: что где стоит и что с чем соединено.
local Grid = {}
Grid.__index = Grid

local function key(c, r)
    return c .. ":" .. r
end

Grid.key = key

function Grid.new(cols, rows)
    return setmetatable({ cols = cols, rows = rows, cells = {} }, Grid)
end

function Grid:inside(c, r)
    return c >= 1 and r >= 1 and c <= self.cols and r <= self.rows
end

function Grid:get(c, r)
    return self.cells[key(c, r)]
end

function Grid:set(c, r, partType)
    if not self:inside(c, r) then
        return false
    end
    self.cells[key(c, r)] = { t = partType, c = c, r = r }
    return true
end

function Grid:remove(c, r)
    self.cells[key(c, r)] = nil
end

function Grid:clear()
    self.cells = {}
end

function Grid:count()
    local n = 0
    for _ in pairs(self.cells) do
        n = n + 1
    end
    return n
end

function Grid:hasSeat()
    for _, cell in pairs(self.cells) do
        if cell.t == "seat" then
            return true
        end
    end
    return false
end

-- Все клетки, достижимые по 4-соседству от кабины (или от любой клетки,
-- если кабины ещё нет). Нужно, чтобы висящие в воздухе детали не летали.
function Grid:connected()
    local parts = require("src.parts")
    local seen = {}
    local queue = {}
    local startC, startR = nil, nil

    for _, cell in pairs(self.cells) do
        if cell.t == "seat" then
            startC, startR = cell.c, cell.r
            break
        end
    end

    if not startC then
        if self:count() == 0 then
            return seen
        end
        for c = 1, self.cols do
            for r = 1, self.rows do
                if self:get(c, r) and not startC then
                    startC, startR = c, r
                end
            end
        end
    end

    if not startC then
        return seen
    end

    local function push(c, r)
        local k = key(c, r)
        if seen[k] or not self:get(c, r) then
            return
        end
        seen[k] = true
        queue[#queue + 1] = { c, r }
    end

    push(startC, startR)
    local i = 1
    while i <= #queue do
        local c, r = queue[i][1], queue[i][2]
        push(c + 1, r)
        push(c - 1, r)
        push(c, r + 1)
        push(c, r - 1)
        i = i + 1
    end

    -- деталь учитываем только если у неё есть определение
    for k in pairs(seen) do
        local c, r = k:match("^(%-?%d+):(%-?%d+)$")
        if not c or not parts.def[self:get(tonumber(c), tonumber(r)).t] then
            seen[k] = nil
        end
    end

    return seen
end

return Grid
