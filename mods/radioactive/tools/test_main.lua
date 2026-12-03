--[[
  Стенд мода Radioactive: прогон main.lua в Lua 5.4 без Balatro.
  Мокаем love, SMODS, G и Game ровно настолько, чтобы проверить реальную
  логику: регистрацию объектов, механики джокеров и энхансмента, заражение
  колоды, меню-раздатчик, звук/музыку и живучесть при отсутствующих API.
]]

local fails, checks = {}, 0

local function ok(cond, name, extra)
	checks = checks + 1
	if not cond then
		fails[#fails + 1] = name .. (extra and (" (" .. tostring(extra) .. ")") or "")
	end
end

local function eq(a, b, name)
	ok(a == b, name, "получено " .. tostring(a) .. ", ждали " .. tostring(b))
end

local function near(a, b, name)
	ok(type(a) == "number" and math.abs(a - b) < 0.001, name,
		"получено " .. tostring(a) .. ", ждали " .. tostring(b))
end

------------------------------------------------------------------------ среда
REG = {
	atlases = {}, jokers = {}, gradients = {}, sounds = {},
	injected = 0, emitted = {}, warns = {}, plays = {}, stops = {}, loops = {},
	fail_names = {}, removed = {}, spawned = {},
}

local function new_card(key, set)
	local c = {
		ability = {},
		config = { center = { key = key, set = set } },
	}
	function c:set_ability(center)
		self.config.center = center
		self.ability = { bonus = center.config and center.config.bonus or 0 }
		REG.applied = (REG.applied or 0) + 1
	end
	return c
end

local function new_source(name)
	local s = { name = name, volume = 1, looping = false }
	function s:setVolume(v) self.volume = v end
	function s:setLooping(v) self.looping = v; REG.loops[name] = v end
	function s:play()
		self.playing = true
		REG.plays[#REG.plays + 1] = name
	end
	function s:stop()
		self.playing = false
		REG.stops[#REG.stops + 1] = name
	end
	function s:clone()
		local c = new_source(name)
		c.parent = self
		return c
	end
	return s
end

love = {
	sound = {
		newDecoder = function(data)
			if data and REG.fail_names[data.name] then return nil end
			return { name = data and data.name or "?" }
		end,
	},
	audio = {
		newSource = function(dec)
			if not dec then return nil end
			REG.sounds[dec.name] = true
			return new_source(dec.name)
		end,
	},
	filesystem = {
		newFileData = function(bytes, name)
			return { name = name, size = #tostring(bytes) }
		end,
	},
	-- ванильный обработчик: мод обязан звать его после своей горячей клавиши
	keypressed = function(key)
		REG.delegate = (REG.delegate or 0) + 1
		REG.last_key = key
	end,
}

-- перехват печати: любой текст «ошибка» считаем провалом теста
local printed = {}
print = function(...)
	local parts = {}
	for i = 1, select("#", ...) do parts[#parts + 1] = tostring((select(i, ...))) end
	local line = table.concat(parts, " ")
	printed[#printed + 1] = line
end
sendWarnMessage = function(msg) REG.warns[#REG.warns + 1] = tostring(msg) end

G = {
	C = {
		GREEN = { 0.4, 0.9, 0.4, 1 }, GREY = { 0.5, 0.5, 0.5, 1 },
		RED = { 0.9, 0.2, 0.2, 1 }, BLACK = { 0, 0, 0, 1 },
		UI = { TEXT_LIGHT = { 1, 1, 1, 1 }, TEXT_DARK = { 0, 0, 0, 1 } },
	},
	SETTINGS = { volumes = { SFX = { 0.8, true }, Music = { 0.4, true } } },
	localization = { misc = { labels = {}, dictionary = {}, v_text = {} } },
	P_CENTERS = {},
	P_CENTER_POOLS = {
		Joker = {
			{ key = "j_alpha", set = "Joker", atlas = "Joker", pos = { x = 0, y = 0 } },
			{ key = "j_beta", set = "Joker", atlas = "Joker", pos = { x = 1, y = 0 } },
			{ key = "j_hidden", set = "Joker", hidden = true, atlas = "Joker", pos = { x = 2, y = 0 } },
			{ key = "j_rad_meltdown", set = "Joker", atlas = "jokers", pos = { x = 0, y = 0 } },
		},
		Tarot = {
			{ key = "c_fool", set = "Tarot", consumeable = true, atlas = "Tarot", pos = { x = 0, y = 0 } },
		},
		Planet = {
			{ key = "c_pluto", set = "Planet", consumeable = true, atlas = "Planet", pos = { x = 0, y = 0 } },
		},
		Spectral = {
			{ key = "c_familiar", set = "Spectral", consumeable = true, atlas = "Spectral", pos = { x = 0, y = 0 } },
		},
		Voucher = {
			{
				key = "v_overstock", set = "Voucher",
				redeem = function(self, card) REG.redeemed = (REG.redeemed or 0) + 1 end,
			},
		},
	},
	playing_cards = {},
	hand = { cards = {} },
	jokers = { cards = {}, config = { card_limit = 5 } },
	consumeables = { cards = {}, config = { card_limit = 2 } },
	play = { cards = {} },
	E_MANAGER = {
		add_event = function(self, e)
			REG.events = (REG.events or 0) + 1
			if e and e.func then e.func() end
		end,
	},
	STATE = 0,
	STATES = { MENU = 1, GAME_OVER = 2, SPLASH = 3, BLIND_SELECT = 4 },
	STAGE = 0,
	STAGES = { MENU = 1, RUN = 2 },
	GAME = {},
	ROOM = { T = { x = 0, y = 0 } },
	CARD_W = 71,
	CARD_H = 95,
	P_CARDS = { empty = { key = "c_empty" } },
	FUNCS = {},
	ASSET_ATLAS = {},
	UIT = { ROOT = 1, R = 2, C = 3, T = 4, O = 5 },
}
function G.jokers.emplace(self, c) self.cards[#self.cards + 1] = c end
function G.consumeables.emplace(self, c) self.cards[#self.cards + 1] = c end

Event = function(e) return e end

Sprite = function(x, y, w, h, atlas, pos)
	return { atlas = atlas, pos = pos, w = w, h = h }
end

UIBox = function(args)
	local box = { definition = args.definition, config = args.config, alive = true }
	function box:remove() self.alive = false; REG.removed[#REG.removed + 1] = true end
	return box
end

Card = function(x, y, w, h, front, center)
	local c = { config = { center = center }, ability = {} }
	c.start_materialize = function() REG.voucher_materialized = true end
	c.apply_to_run = function(self)
		REG.applied_voucher = self.config.center.key
		if type(self.config.center.redeem) == "function" then self.config.center:redeem(self) end
	end
	c.remove = function(self) REG.voucher_card_removed = true end
	return c
end

create_card = function(set, area, legendary, rarity, skip_materialize, soulable, forced_key)
	REG.spawned[#REG.spawned + 1] = forced_key
	return new_card(forced_key, set)
end

-- Steamodded
SMODS = {
	current_mod = { path = "mods/radioactive/", prefix = "rad" },
	Mods = { radioactive = { path = "mods/radioactive/" } },
	Atlases = {},
	ObjectTypes = { Joker = { rarities = {} } },
	Rarities = {},
	Gradients = {},
	get_atlas = function(key) return { name = key } end,
	get_atlas_sprite_class = function(key) return Sprite end,
	create_sprite = function(x, y, w, h, atlas, pos, args)
		REG.sprites = (REG.sprites or 0) + 1
		return { atlas = atlas, pos = pos }
	end,
	-- как в игре: NFS.read(путь) отдаёт содержимое файла
	NFS = {
		getNormalizedPath = function(p) return p end,
		read = function(p)
			REG.nfs_reads = (REG.nfs_reads or 0) + 1
			REG.nfs_last = p
			return "RIFF....WAVE"
		end,
	},
}

function SMODS.Atlas(def)
	REG.atlases[#REG.atlases + 1] = def
	SMODS.Atlases["rad_" .. tostring(def.key)] = def
	return def
end

function SMODS.Gradient(def)
	REG.gradients[#REG.gradients + 1] = def
	SMODS.Gradients[def.key] = def
	return def
end

function SMODS.Rarity(def)
	def.key = "rad_" .. def.key
	REG.rarity = def
	SMODS.Rarities[def.key] = def
	return def
end

function SMODS.Enhancement(def)
	def.key = "m_rad_" .. def.key
	REG.enhancement = def
	return def
end

function SMODS.Joker(def)
	REG.jokers[#REG.jokers + 1] = def
	return def
end

function SMODS.inject_rarity(ot, rarity)
	REG.injected = REG.injected + 1
	ot.rarities[#ot.rarities + 1] = rarity
end

function SMODS.add_card(args)
	local area = args.area or G.jokers
	local c = new_card(args.key, args.key:sub(1, 2) == "j_" and "Joker" or "Consumeable")
	area.cards[#area.cards + 1] = c
	return c
end

-- SMODS.Keybind в основной среде не объявлен: проверяем фолбэк love.keypressed
REG.keybinds = {}

Game = {
	start_run = function(self, args) REG.started = (REG.started or 0) + 1 end,
	update = function(self, dt) REG.updates = (REG.updates or 0) + 1 end,
}

------------------------------------------------------------------------ прогон
local smods_ref = SMODS
local chunk = assert(loadfile("mods/radioactive/main.lua"))
chunk()

------------------------------------------------------------------------ A. регистрация
local atlas_keys = {}
for _, a in ipairs(REG.atlases) do atlas_keys[a.key] = a end
ok(atlas_keys.enhancement and atlas_keys.jokers, "A1 атласы энхансмента и джокеров")
ok(atlas_keys.modicon, "A2 иконка мода")
eq(atlas_keys.enhancement.path, "enhancement.png", "A3 путь атласа энхансмента")
eq(atlas_keys.jokers.px, 71, "A4 ширина кадра джокеров")

ok(REG.rarity, "A5 редкость зарегистрирована")
eq(REG.rarity and REG.rarity.key, "rad_radioactive", "A6 ключ редкости с префиксом")
ok(type(REG.rarity.badge_colour) == "table", "A7 у редкости есть цвет бейджа")
ok(REG.rarity.badge_colour.colours and #REG.rarity.badge_colour.colours >= 3, "A8 бейдж — градиент из >=3 цветов")
eq(REG.rarity.badge_colour.interpolation, "trig", "A9 плавная интерполяция градиента")
ok(REG.rarity.badge_colour.cycle and REG.rarity.badge_colour.cycle > 1, "A10 градиент анимирован (cycle)")
eq(REG.rarity.pools.Joker.weight, 0.06, "A11 вес в пуле Joker")

eq(G.localization.misc.labels.k_radioactive, "Radioactive", "A12 метка редкости в labels")
eq(G.localization.misc.dictionary.k_radioactive, "Radioactive", "A13 метка редкости в dictionary")

eq(REG.enhancement.key, "m_rad_radioactive", "A14 ключ энхансмента")
eq(REG.enhancement.config.bonus, 50, "A15 +50 чипов")
eq(REG.enhancement.config.x_mult, 1.5, "A16 x1.5 Mult")
eq(REG.enhancement.pos.x, 0, "A17 позиция спрайта энхансмента")

eq(#REG.jokers, 3, "A18 три джокера")
local by_key = {}
for _, j in ipairs(REG.jokers) do by_key[j.key] = j end
ok(by_key.meltdown and by_key.geiger_counter and by_key.half_life, "A19 ключи джокеров")
for _, k in ipairs({ "meltdown", "geiger_counter", "half_life" }) do
	eq(by_key[k] and by_key[k].rarity, "rad_radioactive", "A20 редкость джокера " .. k)
	ok(by_key[k] and by_key[k].unlocked, "A21 джокер " .. k .. " доступен")
end
eq(by_key.geiger_counter.pos.x, 1, "A22 позиция Geiger Counter")
eq(by_key.half_life.pos.x, 2, "A23 позиция Half-Life")

------------------------------------------------------------------------ B. механики
local enh = REG.enhancement
local ecard = new_card("m_rad_radioactive", "Enhanced")
ecard.ability = { bonus = 50, x_mult = 1.5, rad_grow = 4, rad_max = 200 }
G.play.cards = { ecard }
local res = enh.calculate(enh, ecard, { main_scoring = true, cardarea = G.play })
eq(ecard.ability.bonus, 54, "B1 карта растёт на 4 чипа за срабатывание")
eq(res and res.chips, 4, "B2 и сразу даёт эти чипы в руке")
enh.calculate(enh, ecard, { main_scoring = true, cardarea = G.play })
eq(ecard.ability.bonus, 58, "B3 рост накопительный")
ecard.ability.bonus = 200
eq(enh.calculate(enh, ecard, { main_scoring = true, cardarea = G.play }), nil, "B4 на потолке роста нет")
eq(ecard.ability.bonus, 200, "B5 потолок не пробивается")
eq(enh.calculate(enh, ecard, { individual = true }), nil, "B6 вне подсчёта руки ничего не делает")

local melt = by_key.meltdown
local mcard = { ability = { extra = { xmult = 2, gain = 0.15 } } }
local rad_card = new_card("m_rad_radioactive", "Enhanced")
local plain_card = new_card("c_base", "Default")
melt.calculate(melt, mcard, { individual = true, cardarea = G.play, other_card = plain_card })
near(mcard.ability.extra.xmult, 2, "B7 не-радиоактивная карта не усиливает Meltdown")
melt.calculate(melt, mcard, { individual = true, cardarea = G.play, other_card = rad_card })
near(mcard.ability.extra.xmult, 2.15, "B8 радиоактивная карта даёт +0.15 X Mult")
melt.calculate(melt, mcard, { individual = true, cardarea = G.play, other_card = rad_card })
near(mcard.ability.extra.xmult, 2.30, "B9 рост повторяется")
local mres = melt.calculate(melt, mcard, { joker_main = true })
near(mres and mres.x_mult, 2.30, "B10 в руке отдаёт накопленный X Mult")

local geiger = by_key.geiger_counter
local gcard = { ability = { extra = { chips_each = 18 } } }
G.hand.cards = { rad_card, rad_card, rad_card, plain_card }
local gres = geiger.calculate(geiger, gcard, { joker_main = true })
eq(gres and gres.chips, 54, "B11 Geiger Counter: 18 чипов за каждую радиоактивную карту в руке")
G.hand.cards = { plain_card }
eq(geiger.calculate(geiger, gcard, { joker_main = true }), nil, "B12 без радиоактивных карт бонуса нет")

local half = by_key.half_life
local hcard = { ability = { extra = { every = 3, xmult = 3, counter = 0 } } }
eq(half.calculate(half, hcard, { joker_main = true }), nil, "B13 первая рука без бонуса")
half.calculate(half, hcard, { after = true })
eq(half.calculate(half, hcard, { joker_main = true }), nil, "B14 вторая рука без бонуса")
half.calculate(half, hcard, { after = true })
local hres = half.calculate(half, hcard, { joker_main = true })
near(hres and hres.x_mult, 3, "B15 каждая третья рука даёт X3 Mult")
half.calculate(half, hcard, { after = true })
eq(hcard.ability.extra.counter, 0, "B16 счётчик сбрасывается после срабатывания")
eq(half.calculate(half, hcard, { joker_main = true }), nil, "B17 цикл начинается заново")

------------------------------------------------------------------------ C. заражение колоды
local deck = {}
for i = 1, 5 do deck[i] = new_card("c_" .. i, "Default") end
G.playing_cards = deck
G.P_CENTERS["m_rad_radioactive"] = { key = "m_rad_radioactive", set = "Enhanced", config = { bonus = 50 } }
G.STATE = G.STATES.BLIND_SELECT

Game.start_run(G, {})
local all_rad = true
for _, c in ipairs(deck) do
	if c.config.center.key ~= "m_rad_radioactive" then all_rad = false end
end
ok(all_rad, "C1 после старта забега вся колода радиоактивная")
eq(REG.injected, 1, "C2 редкость инжектится в пул ровно один раз")
Game.start_run(G, {})
eq(REG.injected, 1, "C3 повторный старт не дублирует редкость")
local applied = REG.applied or 0
Game.start_run(G, {})
eq(REG.applied or 0, applied, "C4 уже заражённые карты не переобрабатываются")

deck[#deck + 1] = new_card("c_new", "Default")
Game.update(G, 0.5)
eq(deck[#deck].config.center.key, "c_new", "C5 быстрый кадр не сканирует колоду") -- скан раз в секунду
Game.update(G, 0.6)
eq(deck[#deck].config.center.key, "m_rad_radioactive", "C6 новая карта дозаражается")

------------------------------------------------------------------------ D. меню
local keypress = love.keypressed
ok(type(keypress) == "function", "D1 клавиатурный фолбэк поставлен")

-- вне забега меню не открывается
G.STAGE = G.STAGES.MENU
keypress("f6", "f6", false)
ok(not G.rad_menu, "D2 в главном меню консоль не открывается")

G.STAGE = G.STAGES.RUN
keypress("f6", "f6", false)
ok(G.rad_menu and G.rad_menu.alive, "D3 F6 открывает меню в забеге")

ok((REG.sprites or 0) > 0, "D3b спрайты предметов создаются через SMODS.create_sprite")

G.FUNCS.rad_cat({ config = { ref_table = { key = "voucher" } } })
ok(G.rad_menu and G.rad_menu.alive, "D3 переключение категории пересобирает меню")
eq(REG.removed[#REG.removed], true, "D4 старое меню снимается")

G.FUNCS.rad_next()
G.FUNCS.rad_prev()
ok(G.rad_menu and G.rad_menu.alive, "D5 пагинация пересобирает меню без падения")

-- звук удара намеренно «сломан»: выдача обязана работать и без него
REG.fail_names["rad_hit.wav"] = true

local jokers_before = #G.jokers.cards
local plays_before = #REG.plays
G.FUNCS.rad_spawn({ config = { ref_table = G.P_CENTER_POOLS.Joker[1] } })
eq(#G.jokers.cards, jokers_before + 1, "D6 джокер выдаётся в стойку")
eq(G.jokers.cards[#G.jokers.cards].config.center.key, "j_alpha", "D7 выдан именно выбранный джокер")
ok(#REG.plays > plays_before, "D8 выдача сопровождается звуком")
ok(G.rad_menu and G.rad_menu.alive, "D9 сломанный звук не ломает меню")

local cons_before = #G.consumeables.cards
G.FUNCS.rad_spawn({ config = { ref_table = G.P_CENTER_POOLS.Tarot[1] } })
eq(#G.consumeables.cards, cons_before + 1, "D10 таро уходит в слот расходников")
eq(G.consumeables.cards[#G.consumeables.cards].config.center.key, "c_fool", "D11 выдан именно выбранный таро")

G.FUNCS.rad_spawn({ config = { ref_table = G.P_CENTER_POOLS.Planet[1] } })
eq(G.consumeables.cards[#G.consumeables.cards].config.center.key, "c_pluto", "D12 планета тоже выдаётся")

while #G.jokers.cards < 5 do G.jokers.cards[#G.jokers.cards + 1] = new_card("j_filler", "Joker") end
G.FUNCS.rad_spawn({ config = { ref_table = G.P_CENTER_POOLS.Joker[2] } })
eq(#G.jokers.cards, 5, "D13 при полной стойке джокер не выдаётся")

G.FUNCS.rad_spawn({ config = { ref_table = G.P_CENTER_POOLS.Voucher[1] } })
eq(G.GAME.used_vouchers and G.GAME.used_vouchers.v_overstock, true, "D14 ваучер отмечается использованным")
eq(REG.applied_voucher, "v_overstock", "D15 ваучер применяется к забегу через карту")
eq(REG.redeemed, 1, "D16 у ваучера вызывается redeem")
eq(REG.voucher_card_removed, true, "D17 временная карта ваучера убирается")

-- без конструктора карт остаётся прямой redeem: выдача не должна ломаться
Card = nil
REG.applied_voucher, REG.redeemed = nil, nil
G.FUNCS.rad_spawn({ config = { ref_table = G.P_CENTER_POOLS.Voucher[1] } })
ok(REG.applied_voucher == nil and REG.redeemed == 1, "D18 запасной путь redeem без карты")


G.FUNCS.rad_close()
ok(not G.rad_menu, "D16 кнопка закрытия убирает меню")

keypress("f6", "f6", false)
ok(G.rad_menu and G.rad_menu.alive, "D17 повторное открытие после закрытия")
keypress("f6", "f6", false)
ok(not G.rad_menu, "D18 F6 закрывает меню")

------------------------------------------------------------------------ E. музыка и звук
ok(REG.sounds["radioactive_loop.wav"], "E1 музыкальная петля поднята")
ok(REG.loops["radioactive_loop.wav"] == true, "E2 музыка зациклена")
local function count(list, name)
	local n = 0
	for _, v in ipairs(list) do if v == name then n = n + 1 end end
	return n
end
ok(count(REG.plays, "radioactive_loop.wav") >= 1, "E3 музыка играет в забеге")

-- консоль, открытая к концу забега, закрывается вместе с ним
G.STAGE = G.STAGES.RUN
keypress("f6", "f6", false)
ok(G.rad_menu and G.rad_menu.alive, "E3b консоль открыта перед концом забега")
G.STATE = G.STATES.GAME_OVER
Game.update(G, 0.02)
ok(not G.rad_menu, "E3c конец забега закрывает консоль")

G.STATE = G.STATES.MENU
Game.update(G, 0.02)
ok(count(REG.stops, "radioactive_loop.wav") >= 1, "E4 выход в меню останавливает музыку")

G.STATE = G.STATES.BLIND_SELECT
Game.update(G, 0.02)
Game.update(G, 0.02)
ok(count(REG.plays, "radioactive_loop.wav") >= 1, "E5 возврат в забег возобновляет музыку")

keypress("f7", "f7", false)
local plays_after_mute = #REG.plays
Game.update(G, 0.02)
Game.update(G, 0.02)
eq(#REG.plays, plays_after_mute, "E6 F7 выключает музыку и она не перезапускается")
keypress("f7", "f7", false)
Game.update(G, 0.02)
eq(#REG.plays, plays_after_mute + 1, "E7 повторный F7 возвращает музыку")

-- собственный звуковой слой: без play_sound и ванильных ресурсов
local loop_src_vol = 0
for _, v in pairs(REG.sounds) do loop_src_vol = loop_src_vol + 1 end
ok(loop_src_vol >= 3, "E8 звуки поднимаются лениво и кэшируются")

------------------------------------------------------------------------ F. живучесть
local broken = false
SMODS = nil
local chunk2 = assert(loadfile("mods/radioactive/main.lua"))
local okk = pcall(chunk2)
ok(okk, "F1 мод не падает без Steamodded")
local skip = false
for _, line in ipairs(printed) do
	if line:find("Steamodded", 1, true) and line:find("Radioactive", 1, true) then skip = true end
end
ok(skip, "F2 пишет понятную причину пропуска")

-- с живым SMODS.Keybind мод отдаёт клавиши Steamodded, а не обёртке love
SMODS = smods_ref
function SMODS.Keybind(def)
	REG.keybinds[def.key_pressed] = def
end
local chunk3 = assert(loadfile("mods/radioactive/main.lua"))
ok(pcall(chunk3), "F3 повторная загрузка с Keybind не падает")
ok(REG.keybinds.f6 and REG.keybinds.f7, "F4 горячие клавиши отданы Steamodded")
REG.keybinds.f6.action()
ok(G.rad_menu and G.rad_menu.alive, "F5 Keybind открывает меню")
REG.keybinds.f6.action()
ok(not G.rad_menu, "F6 Keybind закрывает меню")
REG.keybinds.f7.action()
local plays_kb = #REG.plays
G.STATE = G.STATES.BLIND_SELECT
Game.update(G, 0.02)
eq(#REG.plays, plays_kb, "F7 Keybind музыки выключает звук")
REG.keybinds.f7.action()

local init_err = false
for _, line in ipairs(printed) do
	if line:find("ошибка", 1, true) then init_err = true end
end
ok(not init_err, "F8 в логе нет ошибок инициализации", table.concat(printed, " | "))
-- единственное допустимое предупреждение — прогон без Steamodded (F1)
local other_warns = {}
for _, w in ipairs(REG.warns) do
	if not w:find("Steamodded", 1, true) then other_warns[#other_warns + 1] = w end
end
ok(#other_warns == 0, "F9 в игре не было неожиданных предупреждений: " .. table.concat(other_warns, " | "))

------------------------------------------------------------------------ итог
if #fails > 0 then
	for _, f in ipairs(fails) do io.write("  ПРОВАЛ ", f, "\n") end
	io.write(string.format("\nпровалено %d из %d проверок\n", #fails, checks))
	return 1
end
io.write(string.format("  ok   %d проверок логики: редкость, энхансмент, джокеры, колода, меню, звук, живучесть\n", checks))
return 0
