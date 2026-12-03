--[[
  Стенд для main.lua без живой игры: подменяем SMODS/игру заглушками,
  загружаем мод и прогоняем механику джокера.

  Запуск: python3 mods/grey_reversal/tools/run_tests.py
]]

local results = { passed = 0, failed = 0, log = {} }

local function check(name, cond, detail)
	if cond then
		results.passed = results.passed + 1
		table.insert(results.log, "  ok   " .. name)
	else
		results.failed = results.failed + 1
		table.insert(results.log, "  FAIL " .. name .. (detail and (" -> " .. tostring(detail)) or ""))
	end
end

local function eq(name, got, want)
	check(name, got == want, "got " .. tostring(got) .. ", want " .. tostring(want))
end

---------------------------------------------------------------- заглушки игры
captured = { atlases = {}, sounds = {}, jokers = {} }
played = {}

G = {
	C = {
		MULT = { 1, 0.4, 0.2, 1 },
		RED = { 1, 0.2, 0.2, 1 },
	},
	SETTINGS = { volumes = { SFX = { 0.5, true } } },
}

-- LÖVE: аудио и чтение файлов мода
played_audio = {}
love = {
	audio = {
		newSource = function(decoder, kind)
			local src = { decoder = decoder, kind = kind }
			function src:clone()
				local inst = { volume = 1, pitch = nil, played = false }
				function inst:setVolume(v) self.volume = v end
				function inst:setPitch(p) self.pitch = p end
				function inst:play() self.played = true; table.insert(played_audio, self) end
				return inst
			end
			return src
		end,
	},
	sound = {
		newDecoder = function(data) return { data = data } end,
	},
	filesystem = {
		newFileData = function(bytes, name) return { bytes = bytes, name = name } end,
	},
}
NFS = {
	read = function(kind, path)
		if type(path) == "string" and path:find("grey_", 1, true) then
			return { path = path }
		end
		return nil
	end,
	getNormalizedPath = function(p) return p end,
}

function play_sound(code, per, vol)
	table.insert(played, { code = code, per = per, vol = vol })
end

function localize(...) return "loc" end

-- старт забега: стойка, менеджер событий, мультиплеерный add_card
granted = {}
Event = function(t) return t end
G.jokers = {
	cards = {},
	emplace = function(self, c) table.insert(self.cards, c) end,
}
G.P_CENTERS = {}
events = {}
G.E_MANAGER = { add_event = function(self, e) table.insert(events, e) end }
function flush(limit)
	limit = limit or 32
	local n = 0
	while #events > 0 and n < limit do
		local e = table.remove(events, 1)
		n = n + 1
		if e and e.func then e.func() end
	end
end

Game = {}
function Game:start_run(args) self.started = (self.started or 0) + 1 end

SMODS = {
	current_mod = { prefix = "greyrev", id = "grey_reversal" },
	Atlases = {},
	NFS = NFS,
	current_mod = { prefix = "greyrev", id = "grey_reversal", path = "mods/grey_reversal/" },
	Mods = { grey_reversal = { path = "mods/grey_reversal/", prefix = "greyrev" } },
	Atlas = function(t) table.insert(captured.atlases, t) return t end,
	Sound = function(t) table.insert(captured.sounds, t) return t end,
	Joker = function(t) table.insert(captured.jokers, t) return t end,
	add_card = function(t)
		local card = { config = { center = { key = t.key } } }
		table.insert(granted, t.key)
		t.area:emplace(card)
		return card
	end,
}

dofile("mods/grey_reversal/main.lua")

---------------------------------------------------------------- структура
local atl = {}
for _, a in ipairs(captured.atlases) do atl[a.key] = a end
eq("два атласа: джокер и иконка", #captured.atlases, 2)
check("есть атлас джокера", atl.jokers ~= nil)
eq("атлас px", atl.jokers and atl.jokers.px, 71)
eq("атлас py", atl.jokers and atl.jokers.py, 95)
eq("атлас path", atl.jokers and atl.jokers.path, "jokers.png")
check("есть атлас иконки", atl.modicon ~= nil)
eq("иконка 256x256", atl.modicon and atl.modicon.px * atl.modicon.py, 65536)

eq("звуки не идут через SMODS.Sound", #captured.sounds, 0)
check("есть свой звуковой слой (love.audio)", type(love.audio.newSource) == "function")

eq("#джокеров", #captured.jokers, 1)
local J = captured.jokers[1]
eq("ключ джокера", J.key, "grey_reversal")
eq("атлас джокера", J.atlas, "jokers")
eq("редкость (3 = Rare)", J.rarity, 3)
eq("цена", J.cost, 9)
check("позиция 0,0", J.pos.x == 0 and J.pos.y == 0)
check("есть loc_txt.name", J.loc_txt and J.loc_txt.name == "Grey Reversal")
check("есть calculate", type(J.calculate) == "function")

---------------------------------------------------------------- механика
local function new_card(extra)
	local c = { ability = { extra = extra or { xmult = 1, gain = 0.5, decay = 0.25 } }, juices = 0 }
	function c:juice_up() self.juices = self.juices + 1 end
	return c
end

local card = new_card()

-- сброс: +0.5
local r = J:calculate(card, { pre_discard = true })
eq("сброс даёт 1.5", card.ability.extra.xmult, 1.5)
eq("сообщение сброса", r and r.message, "X1.5")
eq("прозвучал звук апгрейда", #played_audio, 1)
eq("громкость учитывает настройки игры", math.floor(played_audio[1].volume * 100 + 0.5), 43)
check("джокер дёрнулся", card.juices > 0)

-- три сброса -> 2.5
J:calculate(card, { pre_discard = true })
J:calculate(card, { pre_discard = true })
eq("три сброса дают 2.5", card.ability.extra.xmult, 2.5)

-- scoring
local plays_before_hit = #played_audio
local s = J:calculate(card, { joker_main = true })
eq("в руке отдаёт текущий xMult", s and s.x_mult, 2.5)
eq("звук удара на разогретом джокере", #played_audio, plays_before_hit + 1)

-- после руки: угасание на 0.25
local d = J:calculate(card, { after = true })
eq("после руки 2.25", card.ability.extra.xmult, 2.25)
eq("сообщение угасания", d and d.message, "-0.25")

-- blueprint-копия не должна крутить счётчик второй раз
local before = card.ability.extra.xmult
J:calculate(card, { pre_discard = true, blueprint = true })
eq("blueprint не начисляет", card.ability.extra.xmult, before)

-- пол: не ниже x1
for _ = 1, 40 do J:calculate(card, { after = true }) end
eq("дно x1", card.ability.extra.xmult, 1)
local nil_at_one = J:calculate(card, { joker_main = true })
check("на дне не отдаёт эффект", nil_at_one == nil)
local no_decay = J:calculate(card, { after = true })
check("на дне нет сообщения", no_decay == nil)

-- рост и округление: 20 сбросов по 0.1
local c2 = new_card({ xmult = 1, gain = 0.1, decay = 0.1 })
for _ = 1, 20 do J:calculate(c2, { pre_discard = true }) end
eq("0.1*20 = 3 (без хвостов float)", c2.ability.extra.xmult, 3)

-- старый сейв без полей extra
local c3 = { ability = { extra = {} } }
J:calculate(c3, { pre_discard = true })
eq("дефолты для пустого extra", c3.ability.extra.xmult, 1.5)

-- loc_vars
local lv = J:loc_vars(J, nil, card)
check("loc_vars вернул 3 переменные", lv and lv.vars and #lv.vars == 3)
local lv_nil = J:loc_vars(J, nil, nil)
check("loc_vars не падает без карты", lv_nil and lv_nil.vars and #lv_nil.vars == 3)

---------------------------------------------------------------- старт забега
local KEY = "j_greyrev_grey_reversal"
G.P_CENTERS[KEY] = { original_key = "grey_reversal", key = KEY }

local function reset_run(keep_cards)
	G.GAME = {}
	if not keep_cards then G.jokers.cards = {} end
end

reset_run(false)
Game:start_run({})
eq("выдача отложена до следующего тика", #G.jokers.cards, 0)
flush()
eq("джокер выдан на старте", #granted, 1)
eq("выдан правильный ключ", granted[1], KEY)
eq("джокер в стойке", #G.jokers.cards, 1)
check("флаг забега выставлен", G.GAME.greyrev_granted == true)

-- продолжение того же забега не должно дублировать
Game:start_run({})
flush()
eq("повторный start_run не дублирует", #G.jokers.cards, 1)

-- продали джокер и перезашли: повторно не выдаём (флаг в сейве)
reset_run(true)
G.jokers.cards = {}
G.GAME.greyrev_granted = true
Game:start_run({})
flush()
eq("после продажи не выдаётся снова", #granted, 1)

-- новый забег: старый флаг не мешает
reset_run(false)
Game:start_run({})
flush()
eq("новый забег получает джокера", #granted, 2)
eq("в стойке ровно один", #G.jokers.cards, 1)

-- сейв без джокера (забег начат до установки мода) — выдаём
reset_run(false)
G.jokers.cards = {}
Game:start_run({})
flush()
eq("старый сейв получает джокера", #granted, 3)

-- забег, где стойки ещё нет: не падаем и дожидаемся её появления
reset_run(false)
local saved_area = G.jokers
G.jokers = nil
local ok_nil = pcall(function() Game:start_run({}) end)
check("нет стойки — без падения", ok_nil)
G.jokers = saved_area
flush()
eq("джокер выдан, как только стойка появилась", #granted, 4)
eq("в стойке ровно один", #G.jokers.cards, 1)

---------------------------------------------------------------- иконка мода
local function count_atlases(key)
	local n = 0
	for _, a in ipairs(captured.atlases) do
		if a.key == key then n = n + 1 end
	end
	return n
end

eq("иконка зарегистрирована один раз", count_atlases("modicon"), 1)

-- новый Steamodded уже создал <prefix>_modicon из icon_path: дубликата быть не должно
local before_icon = count_atlases("modicon")
SMODS.Atlases["greyrev_modicon"] = {}
pcall(dofile, "mods/grey_reversal/main.lua")
eq("нет дубликата иконки, если её создал загрузчик", count_atlases("modicon"), before_icon)
SMODS.Atlases["greyrev_modicon"] = nil

-- старый Steamodded (без icon_path) — иконку регистрируем сами
pcall(dofile, "mods/grey_reversal/main.lua")
eq("без атласа загрузчика иконка регистрируется", count_atlases("modicon"), before_icon + 1)

---------------------------------------------------------------- устойчивость
-- Всё ниже проверяет, что мод не может уронить игру.

-- 1. calculate на мусорных данных не бросает исключение
local junk = {
	{ nil, nil },
	{ { ability = {} }, {} },
	{ { ability = { extra = { xmult = "abc" } } }, { joker_main = true } },
	{ { ability = { extra = {} } }, "мусор" },
}
local calc_ok = true
for i, case in ipairs(junk) do
	local ok = pcall(function() J:calculate(J, case[1], case[2]) end)
	if not ok then calc_ok = false end
end
check("calculate не падает на любых данных", calc_ok)

-- 2. loc_vars на мусоре
local lv_ok = pcall(function()
	J:loc_vars(J, nil, { ability = { extra = { xmult = "x", gain = nil, decay = {} } } })
	J:loc_vars(J, nil, { ability = nil })
end)
check("loc_vars не падает на любых данных", lv_ok)

-- 3. РЕГРЕССИЯ КРАША: play_sound не должен вызываться никогда.
-- Именно его ванильный фолбэк на resources/sounds/<code>.ogg ронял игру.
local saved_play = play_sound
play_sound = function(code)
	error("play_sound не должен вызываться, а вызван с " .. tostring(code))
end
local silent_card = new_card()
local silent_ok = pcall(function()
	J:calculate(silent_card, { pre_discard = true })
	J:calculate(silent_card, { joker_main = true })
	J:calculate(silent_card, { after = true })
end)
check("джокер не зовёт play_sound (нет краша в корутине)", silent_ok)
-- +0.5 за сброс, -0.25 после руки
eq("механика работает и без аудио", silent_card.ability.extra.xmult, 1.25)
play_sound = saved_play

-- 3a. если nativefs молчит, файл всё равно читается вторым путём
local saved_nfs_read = NFS.read
NFS.read = function() return nil end
local before_fallback = #played_audio
pcall(function()
	pcall(dofile, "mods/grey_reversal/main.lua")
	local c = new_card()
	J:calculate(c, { pre_discard = true })
end)
check("звук читается и без nativefs (через io)", #played_audio > before_fallback)
NFS.read = saved_nfs_read

-- 3a2. в игре SMODS.current_mod уже nil — путь должен браться иначе
local saved_cm = SMODS.current_mod
SMODS.current_mod = nil
local before_nomod = #played_audio
pcall(function()
	pcall(dofile, "mods/grey_reversal/main.lua")
	local c = new_card()
	J:calculate(c, { pre_discard = true })
end)
check("звук работает без SMODS.current_mod", #played_audio > before_nomod)
SMODS.current_mod = saved_cm

-- 3b. битый/отсутствующий файл: тишина вместо падения
local saved_read = NFS.read
NFS.read = function() return nil end
local broken_ok = pcall(function()
	pcall(dofile, "mods/grey_reversal/main.lua")
	local c = new_card({ xmult = 3, gain = 0.5, decay = 0.25 })
	J:calculate(c, { pre_discard = true })
	J:calculate(c, { joker_main = true })
	J:calculate(c, { after = true })
end)
check("битый звуковой файл не роняет игру", broken_ok)
NFS.read = saved_read

-- 3c. звук выключен в настройках — не играем
G.SETTINGS.volumes.SFX = { 0.5, false }
local before_mute = #played_audio
pcall(function()
	pcall(dofile, "mods/grey_reversal/main.lua")
	local c = new_card()
	J:calculate(c, { pre_discard = true })
end)
eq("при выключенном SFX звука нет", #played_audio, before_mute)
G.SETTINGS.volumes.SFX = { 0.5, true }

-- 4. перезагрузка мода без SMODS.Sound и SMODS.Atlas
local saved_sound, saved_atlas = SMODS.Sound, SMODS.Atlas
SMODS.Sound = nil
SMODS.Atlas = nil
local before_jokers = #captured.jokers
local load_ok = pcall(dofile, "mods/grey_reversal/main.lua")
check("мод грузится без звука и атласа", load_ok)
eq("джокер всё равно зарегистрирован", #captured.jokers, before_jokers + 1)
SMODS.Sound, SMODS.Atlas = saved_sound, saved_atlas

-- 5. полностью отсутствующий Steamodded не роняет загрузку
local saved_smods = SMODS
SMODS = nil
local load_no_smods = pcall(dofile, "mods/grey_reversal/main.lua")
check("мод грузится без Steamodded", load_no_smods)
SMODS = saved_smods

-- 6. выдача джокера не падает, если create_card и add_card кидают ошибку
local boom_ok = pcall(function()
	local saved_add = SMODS.add_card
	SMODS.add_card = function() error("бум") end
	G.GAME = {}
	G.jokers.cards = {}
	Game:start_run({})
	flush()
	SMODS.add_card = saved_add
end)
check("ошибка add_card не ломает start_run", boom_ok)

---------------------------------------------------------------- итог
print(table.concat(results.log, "\n"))
print(("\nитого: %d ок, %d провалов"):format(results.passed, results.failed))

if results.failed > 0 then os.exit(1) end
