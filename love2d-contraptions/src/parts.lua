-- Каталог деталей. Все «силы» заданы в долях веса машины,
-- поэтому физика остаётся логичной при любой массе.
local P = {}

P.order = {
    "frame_wood", "frame_metal", "seat",
    "wheel_small", "wheel_med", "wheel_off", "track",
    "engine_small", "engine_med", "engine_big",
    "fan", "propeller", "piston",
    "rotor", "wing_wood", "tail",
    "umbrella_y", "umbrella_b", "spring", "balloon",
}

P.def = {
    -- рамы ------------------------------------------------------------
    frame_wood  = { name = "Рама дерев.", kind = "frame", density = 0.8 },
    frame_metal = { name = "Рама металл", kind = "frame", density = 2.2 },
    seat        = { name = "Кабина", kind = "frame", density = 1.0, seat = true },

    -- колёса ----------------------------------------------------------
    wheel_small = { name = "Колесо малое", kind = "wheel", radius = 11, density = 0.7, grip = 1.3, speed = 340 },
    wheel_med   = { name = "Колесо", kind = "wheel", radius = 13, density = 0.9, grip = 1.6, speed = 360 },
    wheel_off   = { name = "Колесо грунт", kind = "wheel", radius = 15, density = 1.1, grip = 2.1, speed = 300 },
    track       = { name = "Гусеница", kind = "wheel", radius = 13, density = 1.6, grip = 3.0, speed = 220, torque = 1.5 },

    -- двигатели -------------------------------------------------------
    engine_small = { name = "Двигатель слабый", kind = "engine", density = 1.4, power = 0.7 },
    engine_med   = { name = "Двигатель средний", kind = "engine", density = 2.0, power = 1.5 },
    engine_big   = { name = "Двигатель мощный", kind = "engine", density = 2.8, power = 2.6 },

    -- тяга ------------------------------------------------------------
    fan       = { name = "Вентилятор", kind = "thrust", density = 1.2, thrust = 0.40 },
    propeller = { name = "Пропеллер", kind = "thrust", density = 1.6, thrust = 1.10 },
    piston    = { name = "Поршень", kind = "thrust", density = 2.0, thrust = 1.80 },

    -- аэродинамика ----------------------------------------------------
    rotor      = { name = "Винт вертолёта", kind = "lift", density = 1.6, lift = 1.15 },
    wing_wood  = { name = "Крыло", kind = "wing", density = 1.2, lift = 0.45, ref = 620 },
    tail       = { name = "Хвост", kind = "stabilizer", density = 0.6, damper = 2.4 },
    umbrella_y = { name = "Зонт жёлтый", kind = "parachute", density = 0.4, drag = 1.0, ref = 420 },
    umbrella_b = { name = "Зонт чёрный", kind = "wing", density = 0.4, lift = 0.75, drag = 0.25, ref = 520 },

    -- прочее ----------------------------------------------------------
    spring  = { name = "Пружина", kind = "spring", density = 1.0, jump = 3.2, cooldown = 1.2 },
    balloon = { name = "Шар", kind = "balloon", density = 0.2, lift = 1.30 },
}

-- Детали, занимающие клетку физическим телом шасси
P.isBodyPart = function(kind)
    return kind == "frame" or kind == "engine" or kind == "thrust"
        or kind == "lift" or kind == "wing" or kind == "stabilizer"
        or kind == "parachute" or kind == "spring" or kind == "balloon"
end

function P.starter()
    return {
        { 4, 4, "seat" },
        { 4, 5, "frame_wood" },
        { 3, 5, "wheel_med" },
        { 5, 5, "engine_med" },
        { 6, 5, "wheel_med" },
    }
end

return P
