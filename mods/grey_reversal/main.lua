--[[
  Grey Reversal — серый джокер-«негатив» для Balatro (Steamodded).

  Механика: джокер кормится пустотой. Каждый сброс (discard) даёт ему
  +0.5 X Mult навсегда, а каждая сыгранная рука отнимает 0.25 X Mult
  (но не ниже x1). То есть сила берётся из отказов от карт и тает от игры —
  «обратный» скейлинг, которого в ванильной игре нет.

  Все ассеты (спрайт, иконка, звуки) сгенерированы кодом:
    tools/make_gfx.py — пиксель-арт, tools/make_sfx.py — звук.
]]

-- Округление до сотых: иначе 0.1+0.2 и прочие хвосты float лезут в тултип.
local function round2(x)
	return math.floor(x * 100 + 0.5) / 100
end

-- Палитра на случай, если игра не отдала нужный цвет.
local C_MULT = (G and G.C and G.C.MULT) or { 1, 0.4, 0.2, 1 }
local C_RED = (G and G.C and G.C.RED) or { 1, 0.2, 0.2, 1 }

--------------------------------------------------------------------- атлас
-- Один кадр 71x95 — ровно как у ванильных джокеров.
SMODS.Atlas {
	key = "jokers",
	path = "jokers.png",
	px = 71,
	py = 95,
}

--------------------------------------------------------------------- звуки
-- Синтезированы в tools/make_sfx.py: обратный свелл, тяжёлый удар, тик.
if SMODS.Sound then
	-- Важно: в игре источник звука регистрируется по «сырому» ключу (sound_code),
	-- без префикса мода, поэтому play_sound зовётся ровно тем же именем.
	SMODS.Sound { key = "grey_up", path = "grey_up.wav" }
	SMODS.Sound { key = "grey_hit", path = "grey_hit.wav" }
	SMODS.Sound { key = "grey_tick", path = "grey_tick.wav" }
end

-- Безопасный вызов звука: если файла нет (или SMODS.Sound не загрузился),
-- джокер продолжает работать молча, а не падает.
local function sfx(key, vol)
	if type(play_sound) == "function" then
		pcall(play_sound, "grey_" .. key, 1, vol or 1)
	end
end

--------------------------------------------------------------------- джокер
SMODS.Joker {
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

	loc_txt = {
		name = "Grey Reversal",
		text = {
			"{X:mult,C:white} X#1# {} Mult",
			"{C:inactive}Gains {C:mult}+#2#{C:inactive} X Mult per discard.{}",
			"{C:inactive}Loses {C:red}-#3#{C:inactive} X Mult per hand played.{}",
			"{C:inactive}(Never drops below {C:mult}X1{C:inactive}){}",
		},
	},

	loc_vars = function(self, info_queue, card)
		local extra = (card and card.ability and card.ability.extra) or {}
		return {
			vars = {
				extra.xmult or 1,
				extra.gain or 0.5,
				extra.decay or 0.25,
			},
		}
	end,

	calculate = function(self, card, context)
		local extra = card.ability.extra
		-- подстраховка для старых сейвов и для копий через Blueprint
		extra.xmult = extra.xmult or 1
		extra.gain = extra.gain or 0.5
		extra.decay = extra.decay or 0.25

		-------------------------------------------------- сброс: накопление
		if context.pre_discard and not context.blueprint then
			extra.xmult = round2(extra.xmult + extra.gain)
			if card.juice_up then card:juice_up(0.3, 0.6) end
			sfx("up", 0.85)
			return {
				message = "X" .. extra.xmult,
				colour = C_MULT,
				card = card,
			}
		end

		-------------------------------------------------- рука: множитель
		if context.joker_main then
			if extra.xmult > 1 then
				-- «тяжёлый» удар только когда джокер реально разогнан
				if extra.xmult >= 2.5 then sfx("hit", 0.9) end
				return {
					x_mult = extra.xmult,
				}
			end
			return
		end

		-------------------------------------------------- после руки: угасание
		if context.after and not context.blueprint then
			if extra.xmult > 1 then
				local before = extra.xmult
				extra.xmult = round2(math.max(1, extra.xmult - extra.decay))
				if extra.xmult ~= before then
					if card.juice_up then card:juice_up(0.2, 0.3) end
					sfx("tick", 0.75)
					return {
						message = "-" .. (before - extra.xmult),
						colour = C_RED,
					}
				end
			end
		end
	end,
}

--------------------------------------------------------------------- старт забега
--[[ Джокер сразу попадает в стойку в начале любой катки (новая игра, испытание,
     любая колода). Хук ставится поверх Game:start_run — так же делает сам
     Steamodded, поэтому порядок вызовов безопасен.

     Ключ объекта ищется по original_key, а не хардкодится: Steamodded сам
     склеивает префиксы мода и класса (j_<prefix>_<key>), и хардкод ломался бы
     при смене prefix в манифесте. ]]
local GIVE_AT_START = true

local function find_joker_key()
	local centers = (G and G.P_CENTERS) or {}
	for k, v in pairs(centers) do
		if v and v.original_key == "grey_reversal" then
			return k
		end
	end
	-- страховка на случай, если original_key не проставился
	if centers["j_greyrev_grey_reversal"] then
		return "j_greyrev_grey_reversal"
	end
end

local function has_joker(key)
	if not (G and G.jokers and G.jokers.cards) then return false end
	for _, c in ipairs(G.jokers.cards) do
		if c.config and c.config.center and c.config.center.key == key then
			return true
		end
	end
	return false
end

local retry_scheduled = false

local function give_joker(args)
	if not GIVE_AT_START then return end
	if not (G and G.GAME) then return end
	if G.GAME.greyrev_granted then return end

	-- продолжаем сохранение: джокер уже должен лежать в стойке
	local key = find_joker_key()
	if not key then return end

	if has_joker(key) then
		G.GAME.greyrev_granted = true
		return
	end

	-- бывает, что стойка ещё не создана (быстрый старт, испытания) — ждём кадр
	if not G.jokers then
		if not retry_scheduled and G.E_MANAGER then
			retry_scheduled = true
			G.E_MANAGER:add_event(Event({
				trigger = "immediate",
				func = function()
					retry_scheduled = false
					give_joker(args)
					return true
				end,
			}))
		end
		return
	end

	local card
	if SMODS and SMODS.add_card then
		card = SMODS.add_card({ key = key, set = "Joker", area = G.jokers })
	elseif type(create_card) == "function" then
		card = create_card("Joker", G.jokers, nil, nil, nil, nil, key)
		if card then
			card:add_to_deck()
			G.jokers:emplace(card)
		end
	end

	if card then
		G.GAME.greyrev_granted = true
	end
end

if Game and Game.start_run and GIVE_AT_START then
	local start_run_ref = Game.start_run
	function Game:start_run(args)
		start_run_ref(self, args)

		-- Выдаём не в самом start_run, а на ближайшем тике: к этому моменту
		-- забег, стойка и HUD уже собраны, и карта не попадает в полу-инициализированное состояние.
		pcall(function()
			if not (G and G.GAME) then return end
			if G.E_MANAGER then
				G.E_MANAGER:add_event(Event({
					trigger = "immediate",
					func = function()
						give_joker(args)
						return true
					end,
				}))
			else
				give_joker(args)
			end
		end)
	end
end
