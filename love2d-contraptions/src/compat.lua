-- Проверка версии LÖVE и доступности модулей.
-- Игра написана под LÖVE 11.5, но использует только API, стабильный с 11.0.
local Compat = {}

Compat.REQUIRED_MAJOR = 11
Compat.REQUIRED_MINOR = 5

function Compat.describe()
    local major, minor, revision, codename = love.getVersion()
    local s = string.format("%d.%d.%d", major, minor, revision or 0)
    if codename and codename ~= "" then
        s = s .. " (" .. codename .. ")"
    end
    return s, major, minor
end

function Compat.check()
    local text, major, minor = Compat.describe()
    Compat.text = text
    Compat.ok = (major > Compat.REQUIRED_MAJOR)
        or (major == Compat.REQUIRED_MAJOR and minor >= Compat.REQUIRED_MINOR)

    if not Compat.ok then
        print("[VANTA] Внимание: игра рассчитана на LÖVE 11.5, запущена на " .. text)
        print("[VANTA] Скачай актуальную версию: https://love2d.org")
    else
        print("[VANTA] LÖVE " .. text .. " — ок")
    end

    Compat.physics = (love.physics ~= nil)
    Compat.audio = (love.audio ~= nil)
    Compat.problem = nil

    if not Compat.physics then
        Compat.problem = "Нет модуля love.physics — физика невозможна. Проверь сборку LÖVE."
    end

    return Compat.ok
end

-- Безопасный вызов: если API нет в старом LÖVE, не падаем.
function Compat.try(fn)
    if type(fn) ~= "function" then
        return false
    end
    local ok, result = pcall(fn)
    if not ok then
        print("[VANTA] вызов не удался: " .. tostring(result))
        return false
    end
    return true, result
end

return Compat
