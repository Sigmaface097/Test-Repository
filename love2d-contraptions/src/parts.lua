-- Описание деталей конструктора.
local C = require("src.const")

local P = {}

P.order = { "frame", "wheel", "motor", "balloon", "seat" }

P.def = {
    frame = {
        name = "Рама",
        hint = "Основа машины",
        kind = "frame",
        density = 1.0,
        cost = 1,
    },
    wheel = {
        name = "Колесо",
        hint = "Катится, но не крутится",
        kind = "wheel",
        radius = C.CELL * 0.42,
        density = 0.8,
        cost = 2,
        motor = false,
    },
    motor = {
        name = "Мотор",
        hint = "Крутит колесо сам",
        kind = "wheel",
        radius = C.CELL * 0.42,
        density = 1.2,
        cost = 3,
        motor = true,
        motor_speed = 14.0,
        motor_torque = 26000,
    },
    balloon = {
        name = "Шар",
        hint = "Тянет вверх",
        kind = "balloon",
        cost = 3,
    },
    seat = {
        name = "Кабина",
        hint = "Сердце машины. Без неё не поедем",
        kind = "frame",
        density = 1.0,
        cost = 2,
        seat = true,
    },
}

-- Стартовая машинка, чтобы можно было сразу нажать «Поехали».
function P.starter()
    return {
        { 4, 4, "seat" },
        { 4, 5, "frame" },
        { 3, 5, "wheel" },
        { 5, 5, "motor" },
    }
end

return P
