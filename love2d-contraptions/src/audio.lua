-- Звук: WAV-файлы из assets/ (сгенерированы tools/assets.py),
-- петля двигателя и музыка.
local Audio = {}

Audio.disabled = false
Audio.musicOn = true

local SFX = { "click", "place", "remove", "thud", "spring", "launch", "win", "lose" }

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
    Audio.sfx = {}
    for _, name in ipairs(SFX) do
        local path = "assets/sfx/" .. name .. ".wav"
        local good, src = pcall(love.audio.newSource, path, "static")
        if good and src then
            Audio.sfx[name] = src
        else
            print("[VANTA] нет звука: " .. path)
        end
    end

    local good, engine = pcall(love.audio.newSource, "assets/sfx/engine.wav", "static")
    if good and engine then
        engine:setLooping(true)
        engine:setVolume(0)
        Audio.engine = engine
    end

    local mok, music = pcall(love.audio.newSource, "assets/music/loop.wav", "stream")
    if mok and music then
        music:setLooping(true)
        music:setVolume(Audio.musicOn and 0.32 or 0)
        music:play()
        Audio.music = music
    end
end

function Audio.play(name)
    if Audio.disabled then
        return
    end
    local src = Audio.sfx and Audio.sfx[name]
    if src then
        src:stop()
        src:play()
    end
end

-- Петля двигателя: громкость и тон зависят от скорости.
function Audio.updateEngine(speed, active)
    if Audio.disabled or not Audio.engine then
        return
    end
    if not active then
        Audio.engine:setVolume(0)
        if Audio.engine:isPlaying() then
            Audio.engine:pause()
        end
        return
    end
    if not Audio.engine:isPlaying() then
        Audio.engine:play()
    end
    local k = math.min(1, speed / 380)
    Audio.engine:setVolume(0.10 + 0.35 * k)
    Audio.engine:setPitch(0.8 + 0.7 * k)
end

function Audio.toggleMusic()
    Audio.musicOn = not Audio.musicOn
    if Audio.music then
        Audio.music:setVolume(Audio.musicOn and 0.32 or 0)
    end
    return Audio.musicOn
end

function Audio.playJump()
    Audio.play("spring")
end

return Audio
