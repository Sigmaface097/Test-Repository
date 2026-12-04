-- Рельеф: единый источник истины для физики и отрисовки.
-- Никаких дыр: земля непрерывна, овраг — это низина со склонами,
-- поэтому «невидимых ям», из которых нельзя выбраться, больше нет.
local C = require("src.const")

local Terrain = {}

Terrain.STEP = 30
Terrain.X0 = -900
Terrain.X1 = 6000
Terrain.FLOOR = 1700
Terrain.START = 470

function Terrain.heightAt(x)
    if x <= 760 then
        return Terrain.START
    end
    local t = (x - 760) / 900
    local h = Terrain.START
        - 95 * math.sin(t * 1.55)
        + 42 * math.sin(t * 0.8 + 0.9)
        - 22 * math.sin(t * 3.3)

    -- овраг: глубина 90 px, ширина 440 px, склоны плавные
    local d = math.abs(x - 2050)
    if d < 220 then
        local k = 1 - d / 220
        h = h + 90 * k * k
    end

    if h > Terrain.START then
        h = Terrain.START
    end
    if h < 250 then
        h = 250
    end
    return h
end

-- Создаёт статические тела: одна колонна шириной STEP, от поверхности до FLOOR.
function Terrain.build(world)
    local step = Terrain.STEP
    local bodies = 0
    local x = Terrain.X0
    while x < Terrain.X1 do
        local cx = x + step * 0.5
        local top = Terrain.heightAt(cx)
        local h = Terrain.FLOOR - top
        local body = love.physics.newBody(world, cx, top + h * 0.5, "static")
        local shape = love.physics.newRectangleShape(step * 0.5, h * 0.5)
        local fixture = love.physics.newFixture(body, shape, 1)
        fixture:setFriction(0.95)
        bodies = bodies + 1
        x = x + step
    end
    return bodies
end

-- Рисует землю в экранных координатах (камера: camX, camY).
function Terrain.draw(camX, camY, screenW, screenH)
    local step = Terrain.STEP
    local bottom = camY + screenH + 200
    local fromX = math.floor((camX - step) / step) * step
    local toX = camX + screenW + step

    local x = fromX
    while x < toX do
        local cx = x + step * 0.5
        local top = Terrain.heightAt(cx)
        local sx = x - camX
        -- земля
        love.graphics.setColor(0.24, 0.20, 0.16, 1)
        love.graphics.rectangle("fill", sx - 1, top - camY, step + 2, bottom - top)
        -- тёмные слои в глубине
        love.graphics.setColor(0.17, 0.14, 0.12, 1)
        love.graphics.rectangle("fill", sx - 1, top + 70 - camY, step + 2, bottom - top - 70)
        -- трава
        love.graphics.setColor(0.34, 0.62, 0.28, 1)
        love.graphics.rectangle("fill", sx - 1, top - camY, step + 2, 12)
        love.graphics.setColor(0.44, 0.74, 0.34, 1)
        love.graphics.rectangle("fill", sx - 1, top - camY, step + 2, 4)
        x = x + step
    end
end

-- Флаг финиша.
function Terrain.drawGoal(camX, camY)
    local gx = C.GOAL_X - camX
    local gy = Terrain.heightAt(C.GOAL_X) - camY
    love.graphics.setColor(0.92, 0.94, 0.98, 1)
    love.graphics.rectangle("fill", gx, gy - 150, 6, 150)
    love.graphics.setColor(0.62, 0.95, 0.35, 1)
    love.graphics.polygon("fill", gx + 6, gy - 150, gx + 86, gy - 126, gx + 6, gy - 100)
    love.graphics.setColor(0.35, 0.9, 0.5, 1)
    love.graphics.circle("fill", gx + 3, gy - 152, 5)
end

return Terrain
