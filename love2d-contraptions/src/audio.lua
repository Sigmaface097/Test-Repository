-- Звуки генерируются кодом: ни одного внешнего файла.
local Audio = {}

local RATE = 44100

local function synth(dur, fn)
    local n = math.floor(RATE * dur)
    local data = love.sound.newSoundData(n, RATE, 16, 1)
    for i = 0, n - 1 do
        local t = i / RATE
        local v = fn(t, i / math.max(1, n - 1))
        if v > 1 then
            v = 1
        elseif v < -1 then
            v = -1
        end
        data:setSample(i, v)
    end
    return data
end

local function tone(freq, dur, vol, square)
    return synth(dur, function(t, u)
        local env = (1 - u) * (1 - u)
        local s = math.sin(2 * math.pi * freq * t)
        if square then
            s = (s >= 0) and 0.8 or -0.8
        end
        return s * vol * env
    end)
end

local function noiseThud(dur, vol)
    return synth(dur, function(t, u)
        local env = math.exp(-6 * u)
        local r = math.random() * 2 - 1
        local low = math.sin(2 * math.pi * (70 - 30 * u) * t)
        return (r * 0.35 + low * 0.65) * vol * env
    end)
end

local function arpeggio(freqs, vol)
    local step = 0.11
    return synth(#freqs * step, function(t, u)
        local idx = math.floor(t / step) + 1
        if idx > #freqs then
            idx = #freqs
        end
        local local_t = t - (idx - 1) * step
        local env = math.exp(-5 * local_t)
        return math.sin(2 * math.pi * freqs[idx] * t) * vol * env
    end)
end

function Audio.load()
    if not love.audio or not love.sound then
        Audio.disabled = true
        print("[VANTA] аудио недоступно — играем без звука")
        return
    end
    local ok, err = pcall(Audio.build)
    if not ok then
        Audio.disabled = true
        print("[VANTA] звук отключён: " .. tostring(err))
    end
end

function Audio.build()
    Audio.sounds = {
        click = tone(760, 0.06, 0.28, true),
        place = tone(520, 0.07, 0.3, true),
        remove = tone(300, 0.07, 0.25, true),
        launch = noiseThud(0.35, 0.5),
        win = arpeggio({ 523, 659, 784, 1046 }, 0.32),
        lose = arpeggio({ 392, 330, 262, 196 }, 0.3),
    }
    Audio.sources = {}
    for name, data in pairs(Audio.sounds) do
        Audio.sources[name] = love.audio.newSource(data, "static")
    end
end

function Audio.play(name)
    if Audio.disabled then
        return
    end
    local src = Audio.sources and Audio.sources[name]
    if src then
        src:stop()
        src:play()
    end
end

return Audio
