-- VANTA: Defense — режим обороны: волны врагов, эскалация, HUD.
-- Версия для Factorio 2.0. Логика держится на storage, чтобы переживать сохранения.

local MAX_WAVES = 20
local FIRST_DELAY = 90 * 60          -- 90 секунд до первой волны
local WAVE_INTERVAL = 90 * 60        -- 90 секунд между волнами
local KILLS_PER_REWARD = 15
local HUD_NAME = "vanta_hud"

-- ------------------------------------------------------------------ утилиты --

local function fmt_time(ticks)
  local seconds = math.max(0, math.floor(ticks / 60))
  return string.format("%d:%02d", math.floor(seconds / 60), seconds % 60)
end

local function get_surface()
  return game.surfaces["nauvis"] or game.surfaces[1]
end

local function hud_for(player)
  if not player or not player.valid then
    return nil
  end
  local top = player.gui.top
  local hud = top[HUD_NAME]
  if not hud then
    hud = top.add({ type = "label", name = HUD_NAME, caption = "" })
  end
  return hud
end

local function base_position()
  if storage.base then
    return storage.base
  end
  local player = game.players[1]
  if player and player.valid and player.physical_position then
    storage.base = {
      x = player.physical_position.x,
      y = player.physical_position.y,
    }
  else
    storage.base = { x = 0, y = 0 }
  end
  return storage.base
end

local function spawn_point(surface)
  if storage.anchor then
    return storage.anchor
  end
  local base = base_position()
  local candidate = { x = base.x + 60, y = base.y }
  local found = surface.find_non_colliding_position("small-biter", candidate, 40, 1)
    or surface.find_non_colliding_position("small-biter", base, 120, 2)
    or candidate
  storage.anchor = { x = math.floor(found.x), y = math.floor(found.y) }
  return storage.anchor
end

local function enemies_left()
  local surface = get_surface()
  if not surface then
    return 0
  end
  local ok, count = pcall(function()
    return surface.count_entities_filtered({ force = "enemy", type = "unit" })
  end)
  if ok and count then
    return count
  end
  return 0
end

local function hud_text()
  if storage.finished then
    return string.format("[VANTA] Победа · убито %d", storage.kills)
  end
  if storage.wave >= MAX_WAVES then
    return string.format("[VANTA] Последняя волна · врагов: %d · убито %d",
      enemies_left(), storage.kills)
  end
  local state = storage.active and "волны идут" or "пауза (F8)"
  return string.format("[VANTA] Волна %d/%d · до следующей %s · убито %d · %s",
    storage.wave, MAX_WAVES, fmt_time(storage.timer), storage.kills, state)
end

local function refresh_hud()
  for _, player in pairs(game.players) do
    if player.valid and player.connected then
      local hud = hud_for(player)
      if hud then
        hud.caption = hud_text()
      end
    end
  end
end

-- ------------------------------------------------------------------- волны --

local function unit_name_for(wave)
  if wave <= 2 then
    return "small-biter"
  elseif wave <= 4 then
    return (wave % 3 == 0) and "small-spitter" or "small-biter"
  elseif wave <= 8 then
    return (wave % 4 == 0) and "small-spitter" or "biter"
  elseif wave <= 12 then
    return (wave % 5 == 0) and "medium-spitter" or "medium-biter"
  elseif wave <= 16 then
    return (wave % 6 == 0) and "big-spitter" or "big-biter"
  end
  return (wave % 7 == 0) and "behemoth-spitter" or "behemoth-biter"
end

local function spawn_wave()
  local surface = get_surface()
  if not surface then
    return
  end

  storage.wave = storage.wave + 1
  local wave = storage.wave
  local name = unit_name_for(wave)
  local count = 3 + wave * 2
  local anchor = spawn_point(surface)
  local base = base_position()

  local ok, err = pcall(function()
    game.forces.enemy.evolution_factor = math.min(1, wave * 0.05)
  end)
  if not ok then
    game.print("[VANTA] не удалось изменить эволюцию: " .. tostring(err))
  end

  local spawned = 0
  for i = 1, count do
    local angle = (i / count) * math.pi * 2
    local radius = 6 + (i % 5) * 1.5
    local position = {
      x = anchor.x + math.cos(angle) * radius,
      y = anchor.y + math.sin(angle) * radius,
    }
    local unit = surface.create_entity({
      name = name,
      position = position,
      force = game.forces.enemy,
    })
    if unit and unit.valid then
      spawned = spawned + 1
      if unit.commandable then
        pcall(function()
          unit.commandable.set_command({
            type = defines.command.attack_area,
            destination = base,
            radius = 40,
            distraction = defines.distraction.by_enemy,
          })
        end)
      end
    end
  end

  storage.spawned = (storage.spawned or 0) + spawned
  game.print(string.format("[VANTA] Волна %d/%d: %s × %d", wave, MAX_WAVES, name, spawned))
end

local function check_victory()
  if storage.finished or storage.wave < MAX_WAVES then
    return
  end
  if enemies_left() == 0 then
    storage.finished = true
    storage.active = false
    game.print("[VANTA] Победа: все " .. MAX_WAVES .. " волн отбиты!")
  end
end

-- ----------------------------------------------------------------- события --

local function reset()
  storage.wave = 0
  storage.timer = FIRST_DELAY
  storage.active = true
  storage.finished = false
  storage.kills = 0
  storage.spawned = 0
  storage.base = nil
  storage.anchor = nil
end

local function on_tick()
  check_victory()
  refresh_hud()
  if storage.finished or not storage.active then
    return
  end

  storage.timer = storage.timer - 60
  if storage.timer <= 0 then
    spawn_wave()
    storage.timer = WAVE_INTERVAL
    if storage.wave >= MAX_WAVES then
      storage.active = false
    end
  end
end

local function on_entity_died(event)
  local entity = event.entity
  if not entity or not entity.valid then
    return
  end
  if entity.type ~= "unit" then
    return
  end
  if not entity.force or entity.force.name ~= "enemy" then
    return
  end

  storage.kills = storage.kills + 1
  if storage.kills % KILLS_PER_REWARD == 0 then
    local player = game.players[1]
    if player and player.valid then
      pcall(function()
        player.insert({ name = "firearm-magazine", count = 5 })
      end)
      player.print(string.format("[VANTA] +5 магазинов за %d убийств", KILLS_PER_REWARD))
    end
  end
  refresh_hud()
end

script.on_init(function()
  reset()
  refresh_hud()
  game.print("[VANTA] Оборона началась: 20 волн, первая через 90 секунд. F8 — пауза.")
end)

script.on_configuration_changed(function()
  reset()
  refresh_hud()
end)

script.on_nth_tick(60, on_tick)
script.on_event(defines.events.on_entity_died, on_entity_died)

script.on_event(defines.events.on_player_created, function(event)
  hud_for(game.players[event.player_index])
  refresh_hud()
end)

script.on_event(defines.events.on_player_joined_game, function(event)
  hud_for(game.players[event.player_index])
  refresh_hud()
end)

script.on_event("vanta-toggle-waves", function(event)
  if storage.finished then
    return
  end
  storage.active = not storage.active
  local player = game.players[event.player_index]
  if player and player.valid then
    player.print(storage.active and "[VANTA] Волны продолжаются"
      or "[VANTA] Пауза до F8")
  end
  refresh_hud()
end)
