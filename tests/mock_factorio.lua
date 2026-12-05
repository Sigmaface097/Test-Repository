-- Минимальный макет Factorio 2.0 API: позволяет гонять control.lua без игры.
-- Реализовано только то, что использует мод.

MOCK = { printed = {}, events = {}, tick_handlers = {}, inserted = 0, commands = 0 }
local units = {}

local function new_gui()
  local top = {}
  function top.add(spec)
    local element = { caption = spec.caption or "" }
    top[spec.name] = element
    return element
  end
  return { top = top }
end

local player = {
  index = 1,
  valid = true,
  connected = true,
  physical_position = { x = 0, y = 0 },
  gui = new_gui(),
}

function player.insert(stack)
  MOCK.inserted = MOCK.inserted + ((stack and stack.count) or 0)
end

function player.print(text)
  MOCK.printed[#MOCK.printed + 1] = tostring(text)
end

local surface = {}

function surface.create_entity(spec)
  local unit = {
    valid = true,
    name = spec.name,
    position = spec.position,
    force = spec.force,
    commandable = {
      set_command = function()
        MOCK.commands = MOCK.commands + 1
      end,
    },
  }
  units[#units + 1] = unit
  return unit
end

function surface.find_non_colliding_position(name, position)
  return position
end

function surface.count_entities_filtered(filter)
  local count = 0
  for _, unit in ipairs(units) do
    if unit.valid then
      count = count + 1
    end
  end
  return count
end

game = {
  players = { player },
  forces = {
    enemy = { name = "enemy", evolution_factor = 0 },
    player = { name = "player" },
  },
  surfaces = setmetatable({}, { __index = function() return surface end }),
  print = function(text)
    MOCK.printed[#MOCK.printed + 1] = tostring(text)
  end,
}
game.connected_players = game.players

defines = {
  events = {
    on_entity_died = "on_entity_died",
    on_player_created = "on_player_created",
    on_player_joined_game = "on_player_joined_game",
  },
  command = { attack_area = "attack_area" },
  distraction = { by_enemy = "by_enemy" },
}

script = {
  on_init = function(fn) MOCK.init = fn end,
  on_configuration_changed = function(fn) MOCK.configuration_changed = fn end,
  on_nth_tick = function(interval, fn) MOCK.tick_handlers[interval] = fn end,
  on_event = function(name, fn) MOCK.events[name] = fn end,
}

storage = {}

function MOCK.start()
  assert(MOCK.init, "script.on_init не зарегистрирован")
  MOCK.init()
end

function MOCK.run_ticks(count)
  local handler = MOCK.tick_handlers[60]
  assert(handler, "script.on_nth_tick(60) не зарегистрирован")
  for _ = 1, count do
    handler()
  end
end

function MOCK.text()
  return table.concat(MOCK.printed, "\n")
end

function MOCK.unit_count()
  local count = 0
  for _, unit in ipairs(units) do
    if unit.valid then
      count = count + 1
    end
  end
  return count
end

function MOCK.unit_names()
  local names = {}
  for _, unit in ipairs(units) do
    if unit.valid then
      names[#names + 1] = unit.name
    end
  end
  return table.concat(names, ",")
end

function MOCK.clear_units()
  for _, unit in ipairs(units) do
    unit.valid = false
  end
end

function MOCK.hud()
  local hud = player.gui.top.vanta_hud
  if hud then
    return hud.caption
  end
  return ""
end

function MOCK.kill_units(count)
  local killed = 0
  for _, unit in ipairs(units) do
    if unit.valid and killed < count then
      unit.valid = false
      killed = killed + 1
      MOCK.events.on_entity_died({
        entity = { valid = true, type = "unit", force = unit.force },
      })
    end
  end
  return killed
end

function MOCK.toggle()
  MOCK.events["vanta-toggle-waves"]({ player_index = 1 })
end

function MOCK.evolution()
  return game.forces.enemy.evolution_factor
end
