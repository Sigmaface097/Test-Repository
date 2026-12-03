--[[
  Grey Reversal — серый джокер-«негатив» для Balatro (Steamodded).

  Механика: джокер кормится пустотой. Каждый сброс (discard) даёт ему
  +0.5 X Mult навсегда, а каждая сыгранная рука отнимает 0.25 X Mult
  (но не ниже x1). То есть сила берётся из отказов от карт и тает от игры —
  «обратный» скейлинг, которого в ванильной игре нет.

  Все ассеты (спрайт, иконка, звуки) сгенерированы кодом:
    tools/make_gfx.py — пиксель-арт, tools/make_sfx.py — звук.

  Принцип: мод не имеет права уронить игру. Любой шаг инициализации и любой
  колбэк обёрнуты в pcall — при проблеме в лог уходит предупреждение, а игра
  продолжает работать (в худшем случае без джокера/звука).
]]

local MOD_ID = "grey_reversal"
local GIVE_AT_START = true -- false — не выдавать джокера в начале забега
local DEBUG_LOG = true     -- писать в lovely.log строку о загрузке

--------------------------------------------------------------------- утилиты
local function log(msg, is_warning)
	local line = "[Grey Reversal] " .. tostring(msg)
	if DEBUG_LOG or is_warning then print(line) end
	if is_warning and type(sendWarnMessage) == "function" then
		pcall(sendWarnMessage, tostring(msg), "GreyReversal")
	end
end

-- Округление до сотых: иначе 0.1+0.2 и прочие хвосты float лезут в тултип.
local function round2(x)
	return math.floor(x * 100 + 0.5) / 100
end

local function safe(fn, ...)
	local ok, res = pcall(fn, ...)
	if ok then return res end
	return nil
end

--------------------------------------------------------------------- мод
local function init()
	-- Цвета берём из игры; если их нет (старая сборка) — свои значения.
	local C_MULT = (G and G.C and G.C.MULT) or { 1, 0.4, 0.2, 1 }

	if type(SMODS) ~= "table" then
		log("Steamodded не загружен — мод пропущен", true)
		return
	end

	----------------------------------------------------------------- атлас
	if SMODS.Atlas then
		local ok = pcall(SMODS.Atlas, {
			key = "jokers",
			path = "jokers.png",
			px = 71,
			py = 95,
		})
		if not ok then log("не удалось зарегистрировать атлас jokers.png", true) end
	else
		log("SMODS.Atlas недоступен — спрайт не загрузится", true)
	end

	----------------------------------------------------------------- иконка мода
	--[[ Новый Steamodded рисует иконку из manifest.icon_path и сам создаёт атлас
	     <prefix>_modicon. Версии начала 2025 про icon_path не знают вообще:
	     старое меню модов ищет ровно такой же атлас руками
	     (mod.prefix .. '_modicon'), а если его нет — тихо подставляет заглушку.
	     Поэтому регистрируем иконку сами, но только если её ещё нет: иначе
	     получили бы предупреждение о дубликате ключа. ]]
	local prefix = (SMODS.current_mod and SMODS.current_mod.prefix) or "greyrev"
	local icon_key = prefix .. "_modicon"
	local icon_registered = SMODS.Atlases and SMODS.Atlases[icon_key]
	if SMODS.Atlas and not icon_registered then
		local ok = pcall(SMODS.Atlas, {
			key = "modicon",
			path = "icon.png",
			px = 256,
			py = 256,
		})
		if not ok then log("не удалось зарегистрировать иконку мода (icon.png)", true) end
	end

	----------------------------------------------------------------- звуки
	--[[ Своя звуковая подсистема вместо SMODS.Sound.

	     Почему не SMODS.Sound: если Steamodded по какой-то причине не поднял
	     источник в SMODS_Sounds (сбой чтения файла, порядок инициализации,
	     несовпадение ключа), play_sound() уходит в ванильный фолбэк и пытается
	     открыть resources/sounds/<код>.ogg. Такого файла нет — и игра падает
	     в корутине звукового менеджера, где pcall уже не спасает.

	     Здесь файлы читаются сами (nativefs) и декодируются LÖVE напрямую:
	     ноль зависимости от внутренностей Steamodded, полный контроль над
	     громкостью, питчем и наложением звуков. ]]
	local sound_files = {
		grey_up = "grey_up.wav",
		grey_hit = "grey_hit.wav",
		grey_tick = "grey_tick.wav",
	}
	local sound_sources = {}  -- key -> love Source-шаблон для клонирования
	local sound_attempts = {} -- key -> сколько раз пробовали поднять файл

	-- Путь к папке мода фиксируем сейчас: SMODS.current_mod живёт только во
	-- время загрузки, в игре он уже nil (на этом легко обжечься).
	local MOD_PATH = (SMODS.current_mod and SMODS.current_mod.path)
		or (SMODS.Mods and SMODS.Mods["grey_reversal"] and SMODS.Mods["grey_reversal"].path)

	local function mod_path_now()
		if MOD_PATH then return MOD_PATH end
		local mod = SMODS.Mods and SMODS.Mods["grey_reversal"]
		return mod and mod.path
	end

	local function sound_file_path(name)
		local base = mod_path_now()
		if not base then return nil end
		local path = base .. "assets/sounds/" .. name
		local nfs = SMODS.NFS or NFS
		if nfs and nfs.getNormalizedPath then
			path = safe(nfs.getNormalizedPath, path) or path
		end
		return path
	end

	-- Загрузка файла: читаем через nativefs (как это делает Steamodded) и
	-- декодируем LÖVE. До трёх попыток — вдруг первый кадр ещё слишком ранний.
	local function get_source(key)
		if sound_sources[key] then return sound_sources[key] end
		if (sound_attempts[key] or 0) >= 3 then return nil end
		sound_attempts[key] = (sound_attempts[key] or 0) + 1

		local ok, src = pcall(function()
			local name = sound_files[key]
			if not name then return nil end
			local path = sound_file_path(name)
			if not path then return nil end

			-- путь 1: nativefs, как это делает сам Steamodded
			local nfs = SMODS.NFS or NFS
			local data = nfs and nfs.read and nfs.read("data", path) or nil

			-- путь 2: обычное чтение байтов (если nativefs недоступен/сломан)
			if not data and type(io) == "table" and io.open then
				local f = io.open(path, "rb")
				if f then
					local bytes = f:read("*a")
					f:close()
					if bytes and #bytes > 0 and love.filesystem and love.filesystem.newFileData then
						data = love.filesystem.newFileData(bytes, name)
					end
				end
			end
			if not data then return nil end

			local decoder = love.sound.newDecoder(data)
			if not decoder then return nil end
			return love.audio.newSource(decoder, "static")
		end)

		if ok and src then
			sound_sources[key] = src
			return src
		end

		if sound_attempts[key] >= 3 then
			log("звук " .. tostring(sound_files[key] or key) .. " не поднялся — будет тишина")
		end
		return nil
	end

	-- Громкость SFX из настроек игры; поддерживаем и число, и пару {vol, on}.
	local function game_volume()
		local sv = G and G.SETTINGS and G.SETTINGS.volumes and G.SETTINGS.volumes.SFX
		if type(sv) == "number" then return sv end
		if type(sv) == "table" then
			if sv[2] == false then return 0 end
			if type(sv[1]) == "number" then return sv[1] end
		end
		return 1
	end

	local function sfx(key, vol)
		local src = get_source(key)
		if not src then return end
		pcall(function()
			local v = (vol or 1) * game_volume()
			if v <= 0 then return end
			local s = src:clone()
			s:setVolume(math.min(1, v))
			s:setPitch(1)
			s:play()
		end)
	end

	-- Предзагрузка: поднимаем файлы сразу и повторяем на ближайшем тике.
	-- Так первое срабатывание в бою не тратит время на чтение и декодирование,
	-- а если ранний старт не удался — попытка повторится, когда игра готова.
	for key in pairs(sound_files) do safe(get_source, key) end
	safe(function()
		if G and G.E_MANAGER then
			G.E_MANAGER:add_event(Event({
				trigger = "immediate",
				func = function()
					for key in pairs(sound_files) do safe(get_source, key) end
					return true
				end,
			}))
		end
	end)

	----------------------------------------------------------------- джокер
	-- Внутренняя логика. Вынесена отдельно, чтобы снаружи её можно было
	-- обернуть в pcall и не уронить игру даже при неожиданных данных.
	local function calc(self, card, context)
		local extra = card and card.ability and card.ability.extra
		if not extra then return end

		-- подстраховка для старых сейвов и для копий через Blueprint
		extra.xmult = tonumber(extra.xmult) or 1
		extra.gain = tonumber(extra.gain) or 0.5
		extra.decay = tonumber(extra.decay) or 0.25

		-------------------------------------------------- сброс: накопление
		if context and context.pre_discard and not context.blueprint then
			extra.xmult = round2(extra.xmult + extra.gain)
			if card.juice_up then pcall(card.juice_up, card, 0.3, 0.6) end
			sfx("grey_up", 0.85)
			return {
				message = "X" .. extra.xmult,
				colour = C_MULT,
				card = card,
			}
		end

		-------------------------------------------------- рука: множитель
		if context and context.joker_main then
			if extra.xmult > 1 then
				-- «тяжёлый» удар только когда джокер реально разогнан
				if extra.xmult >= 2.5 then sfx("grey_hit", 0.9) end
				return { x_mult = extra.xmult }
			end
			return
		end

		-------------------------------------------------- после руки: угасание
		if context and context.after and not context.blueprint then
			if extra.xmult > 1 then
				local before = extra.xmult
				extra.xmult = round2(math.max(1, extra.xmult - extra.decay))
				if extra.xmult ~= before then
					if card.juice_up then pcall(card.juice_up, card, 0.2, 0.3) end
					sfx("grey_tick", 0.75)
					return {
						message = "-" .. round2(before - extra.xmult),
						colour = C_MULT,
					}
				end
			end
		end
	end

	local joker_def = {
		key = "grey_reversal",
		atlas = "jokers",
		pos = { x = 0, y = 0 },
		rarity = 3, -- Rare
		cost = 9,
		unlocked = true,
		blueprint_compat = true,
		eternal_compat = true,
		perishable_compat = false,

		config = { extra = { xmult = 1, gain = 0.5, decay = 0.25 } },

		-- Только проверенные теги: X:mult, C:mult, C:inactive, C:white.
		loc_txt = {
			name = "Grey Reversal",
			text = {
				"{X:mult,C:white} X#1# {} Mult",
				"{C:inactive}Gains {C:mult}+#2#{C:inactive} X Mult per discard.{}",
				"{C:inactive}Loses {C:mult}-#3#{C:inactive} X Mult per hand played.{}",
				"{C:inactive}(never drops below {C:mult}X1{C:inactive}){}",
			},
		},

		loc_vars = function(self, info_queue, card)
			local vars = safe(function()
				local extra = (card and card.ability and card.ability.extra) or {}
				return {
					tonumber(extra.xmult) or 1,
					tonumber(extra.gain) or 0.5,
					tonumber(extra.decay) or 0.25,
				}
			end) or { 1, 0.5, 0.25 }
			return { vars = vars }
		end,

		calculate = function(self, card, context)
			-- Ни одна ошибка внутри джокера не должна долетать до игры.
			return safe(calc, self, card, context)
		end,
	}

	if SMODS.Joker then
		local ok = pcall(SMODS.Joker, joker_def)
		if not ok then log("не удалось зарегистрировать джокера", true) end
	else
		log("SMODS.Joker недоступен — джокер не появится", true)
	end

	----------------------------------------------------------------- старт забега
	--[[ Джокер сразу попадает в стойку в начале любой катки (новая игра,
	     испытание, любая колода). Хук ставится поверх Game:start_run — так же
	     делает сам Steamodded, поэтому порядок вызовов безопасен.

	     Ключ объекта ищется по original_key, а не хардкодится: Steamodded сам
	     склеивает префиксы мода и класса (j_<prefix>_<key>), и хардкод ломался
	     бы при смене prefix в манифесте. ]]
	if not (GIVE_AT_START and Game and Game.start_run) then
		log("джокер загружен без авто-выдачи")
		return
	end

	local function find_joker_key()
		local centers = (G and G.P_CENTERS) or {}
		for k, v in pairs(centers) do
			if v and v.original_key == "grey_reversal" then return k end
		end
		-- страховка на случай, если original_key не проставился
		if centers["j_greyrev_grey_reversal"] then return "j_greyrev_grey_reversal" end
		return nil
	end

	local function has_joker(key)
		if not (G and G.jokers and G.jokers.cards) then return false end
		for _, c in ipairs(G.jokers.cards) do
			local center = c and c.config and c.config.center
			if center and center.key == key then return true end
		end
		return false
	end

	local function place_card(key)
		-- основной путь: штатный хелпер Steamodded
		if SMODS.add_card then
			local card = safe(SMODS.add_card, { key = key, set = "Joker", area = G.jokers })
			if card then return card end
		end
		-- фолбэк: ванильное создание карты
		if type(create_card) == "function" then
			local card = safe(create_card, "Joker", G.jokers, nil, nil, nil, nil, key)
			if card then
				safe(function()
					card:add_to_deck()
					G.jokers:emplace(card)
				end)
				return card
			end
		end
		return nil
	end

	local retry_scheduled = false

	local function give_joker()
		if not (G and G.GAME) then return end
		if G.GAME.greyrev_granted then return end

		local key = find_joker_key()
		if not key then return end

		-- продолжаем сохранение: джокер уже должен лежать в стойке
		if has_joker(key) then
			G.GAME.greyrev_granted = true
			return
		end

		-- бывает, что стойка ещё не создана (быстрый старт, испытания) — ждём тик
		if not G.jokers then
			if not retry_scheduled and G.E_MANAGER then
				retry_scheduled = true
				G.E_MANAGER:add_event(Event({
					trigger = "immediate",
					func = function()
						retry_scheduled = false
						safe(give_joker)
						return true
					end,
				}))
			end
			return
		end

		if place_card(key) then
			G.GAME.greyrev_granted = true
			log("джокер выдан в начале забега")
		end
	end

	local start_run_ref = Game.start_run
	function Game:start_run(args)
		safe(start_run_ref, self, args)

		-- Выдаём не в самом start_run, а на ближайшем тике: к этому моменту
		-- забег, стойка и HUD собраны, и карта не попадает в
		-- полу-инициализированное состояние.
		safe(function()
			if not (G and G.GAME) then return end
			if G.E_MANAGER then
				G.E_MANAGER:add_event(Event({
					trigger = "immediate",
					func = function()
						safe(give_joker)
						return true
					end,
				}))
			else
				give_joker()
			end
		end)
	end

	log("загружен: атлас, звуки и джокер на месте")
end

-- Даже грубая ошибка при инициализации не должна доходить до игры.
local ok, err = pcall(init)
if not ok then
	log("ошибка инициализации: " .. tostring(err), true)
end
