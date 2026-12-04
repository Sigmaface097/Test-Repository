-- Логические тесты без LÖVE: сетка, каталог деталей, рельеф, ассеты.
local C = require("src.const")
local parts = require("src.parts")
local Grid = require("src.grid")
local Terrain = require("src.terrain")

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

local function exists(path)
    local f = io.open(path, "rb")
    if f then
        f:close()
        return true
    end
    return false
end

print("1) сетка")
local g = Grid.new(C.COLS, C.ROWS)
check("пустая сетка", g:count() == 0)
check("кабины нет", g:hasSeat() == false)
check("нельзя за границей", g:set(0, 1, "frame_wood") == false)
check("нельзя ниже сетки", g:set(1, C.ROWS + 1, "frame_wood") == false)
check("можно внутри", g:set(3, 3, "seat") == true)

print("2) связность")
g:set(3, 4, "frame_wood")
g:set(4, 4, "engine_med")
g:set(1, 1, "balloon")
check("соединено 3 клетки", countKeys(g:connected()) == 3, countKeys(g:connected()))
check("шар отрезан", g:connected()["1:1"] == nil)
g:set(3, 5, "wheel_med")
check("колесо присоединилось", countKeys(g:connected()) == 4)

print("3) каталог деталей")
check("20 деталей", #parts.order == 20, #parts.order)
local kinds = {}
for _, t in ipairs(parts.order) do
    local def = parts.def[t]
    check("деталь " .. t .. " описана", def ~= nil)
    if def then
        kinds[def.kind] = true
        check("у " .. t .. " есть имя", type(def.name) == "string")
        check("спрайт " .. t .. " существует", exists("assets/parts/" .. t .. ".png"))
    end
end
for _, kind in ipairs({ "frame", "wheel", "engine", "thrust", "lift", "wing", "parachute", "spring", "balloon", "stabilizer" }) do
    check("есть детали вида " .. kind, kinds[kind] == true)
end
check("есть 3 двигателя разной мощности",
    parts.def.engine_small.power < parts.def.engine_med.power
    and parts.def.engine_med.power < parts.def.engine_big.power)
check("гусеница цепляет лучше колеса", parts.def.track.grip > parts.def.wheel_med.grip)
check("у зонтов разные механики",
    parts.def.umbrella_y.kind ~= parts.def.umbrella_b.kind)

print("4) рельеф непрерывный (нет невидимых ям)")
local maxJump = 0
local x = -800
while x < 5600 do
    local a = Terrain.heightAt(x)
    local b = Terrain.heightAt(x + 10)
    local jump = math.abs(a - b)
    if jump > maxJump then
        maxJump = jump
    end
    x = x + 10
end
check("нет резких обрывов", maxJump < 20, maxJump)
local minH, maxH = math.huge, -math.huge
x = -800
while x < 5600 do
    local h = Terrain.heightAt(x)
    if h < minH then
        minH = h
    end
    if h > maxH then
        maxH = h
    end
    x = x + 13
end
check("высота в пределах", minH >= 250 and maxH <= Terrain.START, minH .. ".." .. maxH)
check("старт плоский", math.abs(Terrain.heightAt(0) - Terrain.heightAt(700)) < 0.001)
check("овраг есть", Terrain.heightAt(2050) > Terrain.heightAt(1850) + 10,
    Terrain.heightAt(1850) .. " -> " .. Terrain.heightAt(2050))
check("из оврага есть склоны", Terrain.heightAt(2050) > Terrain.heightAt(1840))
check("земля тянется до финиша", Terrain.X1 > C.GOAL_X + 1000)

print("5) стартовая машина")
local starter = Grid.new(C.COLS, C.ROWS)
for _, item in ipairs(parts.starter()) do
    starter:set(item[1], item[2], item[3])
end
check("кабина есть", starter:hasSeat() == true)
check("все детали соединены", countKeys(starter:connected()) == #parts.starter())
check("есть двигатель", starter:get(5, 5).t == "engine_med")
check("есть колёса", starter:get(3, 5).t == "wheel_med" and starter:get(6, 5).t == "wheel_med")

print("6) ассеты")
check("шрифт", exists("assets/font.png"))
check("таблица глифов", exists("assets/font_chars.txt"))
for _, name in ipairs({ "click", "place", "remove", "thud", "spring", "launch", "win", "lose", "engine" }) do
    check("звук " .. name, exists("assets/sfx/" .. name .. ".wav"))
end
check("музыка", exists("assets/music/loop.wav"))

local chars = ""
local f = io.open("assets/font_chars.txt", "r")
if f then
    chars = f:read("*a")
    f:close()
end
check("в шрифте есть кириллица", chars:find("Ж") ~= nil and chars:find("я") ~= nil)
local glyphCount = 0
for i = 1, #chars do
    local b = chars:byte(i)
    if b < 0x80 or b >= 0xC0 then
        glyphCount = glyphCount + 1
    end
end
check("глифов не меньше 150", glyphCount >= 150, glyphCount)

-- формат ImageFont в LÖVE: одна горизонтальная полоса (высота = кегль + 1)
local function pngSize(path)
    local f = io.open(path, "rb")
    if not f then
        return nil
    end
    local data = f:read(24)
    f:close()
    if not data or #data < 24 then
        return nil
    end
    local function be32(off)
        local a, b, c, d = data:byte(off, off + 3)
        return ((a * 256 + b) * 256 + c) * 256 + d
    end
    return be32(17), be32(21)
end

local fw, fh = pngSize("assets/font.png")
check("ширина шрифта известна", fw ~= nil and fw > 1500, fw)
check("шрифт — одна строка высотой 25", fh == 25, fh)

print("")
print(string.format("итого: %d ок, %d провал(ов)", passed, failures))
if failures > 0 then
    os.exit(1)
end
