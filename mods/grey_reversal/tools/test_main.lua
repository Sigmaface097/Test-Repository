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
}

function play_sound(code, per, vol)
	table.insert(played, { code = code, per = per, vol = vol })
end

function localize(...) return "loc" end

SMODS = {
	Atlas = function(t) table.insert(captured.atlases, t) return t end,
	Sound = function(t) table.insert(captured.sounds, t) return t end,
	Joker = function(t) table.insert(captured.jokers, t) return t end,
}

dofile("mods/grey_reversal/main.lua")

---------------------------------------------------------------- структура
eq("#атласов", #captured.atlases, 1)
eq("атлас px", captured.atlases[1].px, 71)
eq("атлас py", captured.atlases[1].py, 95)
eq("атлас path", captured.atlases[1].path, "jokers.png")

eq("#звуков", #captured.sounds, 3)
local snd = {}
for _, s in ipairs(captured.sounds) do snd[s.key] = s.path end
eq("звук up", snd.grey_up, "grey_up.wav")
eq("звук hit", snd.grey_hit, "grey_hit.wav")
eq("звук tick", snd.grey_tick, "grey_tick.wav")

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
check("сработал звук up", played[#played] and played[#played].code == "grey_up", played[#played] and played[#played].code)
check("джокер дёрнулся", card.juices > 0)

-- три сброса -> 2.5
J:calculate(card, { pre_discard = true })
J:calculate(card, { pre_discard = true })
eq("три сброса дают 2.5", card.ability.extra.xmult, 2.5)

-- scoring
local s = J:calculate(card, { joker_main = true })
eq("в руке отдаёт текущий xMult", s and s.x_mult, 2.5)
local hit_sound = false
for _, p in ipairs(played) do if p.code == "grey_hit" then hit_sound = true end end
check("звук удара на разогретом джокере", hit_sound)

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

---------------------------------------------------------------- итог
print(table.concat(results.log, "\n"))
print(("\nитого: %d ок, %d провалов"):format(results.passed, results.failed))

if results.failed > 0 then os.exit(1) end
