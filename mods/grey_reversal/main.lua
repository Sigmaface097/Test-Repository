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
	-- Синтезированы в tools/make_sfx.py: обратный свелл, тяжёлый удар, тик.
	-- В игре источник звука регистрируется по «сырому» ключу (sound_code),
	-- без префикса мода, поэтому play_sound зовётся ровно тем же именем.
	local sound_files = {
		grey_up = "grey_up.wav",
		grey_hit = "grey_hit.wav",
		grey_tick = "grey_tick.wav",
	}
	local sound_ok = {}

	if SMODS.Sound then
		for key, file in pairs(sound_files) do
			sound_ok[key] = pcall(SMODS.Sound, { key = key, path = file })
			if not sound_ok[key] then log("не удалось загрузить звук " .. file, true) end
		end
	else
		log("SMODS.Sound недоступен — звуки будут молчать")
	end

	-- Безопасный вызов звука: если файл не поднялся, джокер работает молча.
	local function sfx(key, vol)
		if not sound_ok[key] then return end
		if type(play_sound) ~= "function" then return end
		pcall(play_sound, key, 1, vol or 1)
	end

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
