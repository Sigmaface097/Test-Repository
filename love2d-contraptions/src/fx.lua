-- Эффекты: частицы (дым, пыль, искры) и тряска камеры.
local FX = {}

FX.particles = {}
FX.shakeValue = 0
FX.time = 0

function FX.reset()
    FX.particles = {}
    FX.shakeValue = 0
end

function FX.shake(amount)
    if amount > FX.shakeValue then
        FX.shakeValue = amount
    end
end

function FX.emit(x, y, count, opts)
    opts = opts or {}
    local spread = opts.spread or 60
    local life = opts.life or 0.8
    local size = opts.size or 6
    local color = opts.color or { 0.75, 0.78, 0.85 }
    local rise = opts.rise or -30
    for _ = 1, count do
        FX.particles[#FX.particles + 1] = {
            x = x + (math.random() - 0.5) * spread,
            y = y + (math.random() - 0.5) * spread * 0.4,
            vx = (math.random() - 0.5) * 70,
            vy = rise + (math.random() - 0.5) * 60,
            life = life * (0.6 + math.random() * 0.8),
            max = life,
            size = size * (0.6 + math.random() * 0.9),
            color = color,
        }
    end
end

function FX.smoke(x, y)
    FX.emit(x, y, 1, {
        spread = 12, life = 1.1, size = 7,
        color = { 0.55, 0.58, 0.66 }, rise = -45,
    })
end

function FX.dust(x, y)
    FX.emit(x, y, 2, {
        spread = 20, life = 0.45, size = 5,
        color = { 0.55, 0.45, 0.32 }, rise = -20,
    })
end

function FX.sparks(x, y)
    FX.emit(x, y, 8, {
        spread = 18, life = 0.5, size = 3,
        color = { 1.0, 0.85, 0.35 }, rise = -90,
    })
end

function FX.update(dt)
    FX.time = FX.time + dt
    if FX.shakeValue > 0 then
        FX.shakeValue = FX.shakeValue - dt * 12
        if FX.shakeValue < 0 then
            FX.shakeValue = 0
        end
    end
    local alive = {}
    for _, p in ipairs(FX.particles) do
        p.life = p.life - dt
        if p.life > 0 then
            p.x = p.x + p.vx * dt
            p.y = p.y + p.vy * dt
            p.vy = p.vy - 25 * dt
            p.vx = p.vx * 0.98
            alive[#alive + 1] = p
        end
    end
    FX.particles = alive
end

function FX.draw(camX, camY)
    for _, p in ipairs(FX.particles) do
        local a = math.max(0, math.min(1, p.life / p.max))
        love.graphics.setColor(p.color[1], p.color[2], p.color[3], a * 0.8)
        love.graphics.circle("fill", p.x - camX, p.y - camY, p.size * (0.4 + a))
    end
end

function FX.offset()
    if FX.shakeValue <= 0 then
        return 0, 0
    end
    local s = FX.shakeValue
    return (math.random() - 0.5) * s * 2, (math.random() - 0.5) * s * 2
end

return FX
