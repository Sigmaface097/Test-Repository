-- Логические тесты (без LÖVE): сетка, связность, рельеф.
-- Запуск: python3 tools/run_tests.py
local C = require("src.const")
local parts = require("src.parts")
local Grid = require("src.grid")
local World = require("src.world")

local failures = 0
local passed = 0

local function check(name, cond, extra)
    if cond then
        passed = passed + 1
    else
        failures = failures + 1
        print("  FAIL: " .. name .. (extra and (" — " .. tostring(extra)) or ""))
    end
end

local function countKeys(t)
    local n = 0
    for _ in pairs(t) do
        n = n + 1
    end
    return n
end

print("1) сетка")
local g = Grid.new(C.COLS, C.ROWS)
check("пустая сетка", g:count() == 0)
check("кабины нет", g:hasSeat() == false)
check("нельзя за границей", g:set(0, 1, "frame") == false)
check("нельзя ниже сетки", g:set(1, C.ROWS + 1, "frame") == false)
check("можно внутри", g:set(3, 3, "seat") == true)
check("кабина есть", g:hasSeat() == true)

print("2) связность")
g:set(3, 4, "frame")
g:set(4, 4, "motor")
g:set(1, 1, "balloon") -- оторван от кабины
local conn = g:connected()
check("соединено 3 клетки", countKeys(conn) == 3, countKeys(conn))
check("шар отрезан", conn["1:1"] == nil)

g:set(3, 5, "wheel")
check("колесо присоединилось", countKeys(g:connected()) == 4)

print("3) удаление")
g:remove(3, 4)
-- рама была единственным мостом: мотор и колесо отваливаются
check("после удаления рамы соединена 1 клетка", countKeys(g:connected()) == 1, countKeys(g:connected()))
check("мотор отрезан", g:connected()["4:4"] == nil)
g:remove(3, 3)
check("без кабины связность от первой клетки", countKeys(g:connected()) >= 1)
g:clear()
check("очистка", g:count() == 0)

print("4) рельеф")
check("старт плоский", math.abs(World.heightAt(100) - World.heightAt(700)) < 0.001)
local pitMid = (World.PIT_FROM + World.PIT_TO) * 0.5
check("яма есть", World.isPit(pitMid) == true)
check("до ямы нет", World.isPit(200) == false)
local hMin, hMax = math.huge, -math.huge
local x = 800
while x < C.GOAL_X do
    local h = World.heightAt(x)
    if h < hMin then hMin = h end
    if h > hMax then hMax = h end
    x = x + 37
end
check("высота в разумных пределах", hMin > 200 and hMax < 500, hMin .. ".." .. hMax)
check("холмы не плоские", (hMax - hMin) > 40, hMax - hMin)

print("5) стартовая машина")
local starter = Grid.new(C.COLS, C.ROWS)
for _, item in ipairs(parts.starter()) do
    starter:set(item[1], item[2], item[3])
end
check("кабина есть", starter:hasSeat() == true)
check("все 4 детали соединены", countKeys(starter:connected()) == 4, countKeys(starter:connected()))
local hasMotor = false
for _, cell in pairs(starter.cells) do
    if cell.t == "motor" then
        hasMotor = true
    end
end
check("мотор у стартовой", hasMotor == true)

print("6) каталог деталей")
for _, t in ipairs(parts.order) do
    check("деталь " .. t .. " описана", parts.def[t] ~= nil)
    if parts.def[t] then
        check("у " .. t .. " есть имя", type(parts.def[t].name) == "string")
    end
end

print("")
print(string.format("итого: %d ок, %d провал(ов)", passed, failures))
if failures > 0 then
    os.exit(1)
end
