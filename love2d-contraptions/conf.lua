function love.conf(t)
    t.identity = "vanta_contraptions"
    t.version = "11.5"        -- целевая версия движка (11.4 и новее тоже работают)
    t.console = false
    t.accelerometerjoystick = false

    t.window.title = "VANTA Contraptions"
    t.window.width = 1280
    t.window.height = 720
    t.window.minwidth = 900
    t.window.minheight = 560
    t.window.resizable = true
    t.window.vsync = 1
    t.window.msaa = 2
    t.window.highdpi = true   -- корректные размеры на Retina/4K (11.x)

    t.modules.physics = true
    t.modules.audio = true
    t.modules.joystick = false
    t.modules.video = false
    t.modules.touch = false
end
