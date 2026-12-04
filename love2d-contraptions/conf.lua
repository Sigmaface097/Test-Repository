function love.conf(t)
    t.identity = "vanta_contraptions"
    t.version = "11.4"
    t.console = false

    t.window.title = "VANTA Contraptions"
    t.window.width = 1280
    t.window.height = 720
    t.window.resizable = true
    t.window.vsync = 1
    t.window.msaa = 2

    t.modules.physics = true
    t.modules.audio = true
    t.modules.joystick = false
    t.modules.video = false
    t.modules.touch = false
end
