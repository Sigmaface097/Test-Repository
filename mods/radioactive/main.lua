--[[
  Radioactive — мод для Balatro (Steamodded).

  * новая редкость джокеров «Radioactive» с живым зелёным градиентом на бейдже
    (надпись остаётся белой) и тремя джокерами этой редкости;
  * модификатор карт «Radioactive»: зелёный светящийся оверлей, значок
    токсичности внизу слева, +50 чипов и x1.5 Mult, и карта навсегда прибавляет
    себе чипы за каждое срабатывание;
  * вся колода становится радиоактивной в начале любого забега (и дозаражается
    по ходу игры);
  * собственный звуковой слой + зацикленная эмбиент-тема (F7 — вкл/выкл);
  * меню-раздатчик по F6: любые джокеры, таро, планеты, спектралки и ваучеры,
    включая содержимое других модов.

  Принцип тот же, что в Grey Reversal: мод не должен ронять игру, поэтому
  инициализация и колбэки в pcall, а звук идёт своим путём (не через
  SMODS.Sound/play_sound — их ванильный фолбэк уже ломал игру).

  Ассеты и звук сгенерированы кодом: tools/make_assets.py, tools/make_sfx.py.
]]

local MOD_ID = "radioactive"
local DEBUG_LOG = true
local HOTKEY_MENU = "f6"
local HOTKEY_MUSIC = "f7"

--------------------------------------------------------------------- утилиты
local function log(msg, is_warning)
	if DEBUG_LOG or is_warning then
		print("[Radioactive] " .. tostring(msg))
	end
	if is_warning and type(sendWarnMessage) == "function" then
		pcall(sendWarnMessage, tostring(msg), "Radioactive")
	end
end

local function round2(x)
	return math.floor(x * 100 + 0.5) / 100
end

local function safe(fn, ...)
	local ok, res = pcall(fn, ...)
	if ok then return res end
	return nil
end

local function init()
	if type(SMODS) ~= "table" then
		log("Steamodded не загружен — мод пропущен", true)
		return
	end

	----------------------------------------------------------------- градиент
	-- SMODS.Gradient — таблица цвета, которая переливается каждый кадр.
	-- Отдаём её в badge_colour редкости, и бейдж начинает жить.
	local badge_colour = safe(function()
		return SMODS.Gradient and SMODS.Gradient {
			key = "radioactive_green",
			interpolation = "trig",
			cycle = 7,
			-- зелёный перелив с почти белой вершиной: бейдж «вспыхивает»
			colours = {
				{ 0.13, 0.52, 0.22, 1 },
				{ 0.78, 1.00, 0.80, 1 },
				{ 0.30, 0.86, 0.38, 1 },
				{ 0.60, 1.00, 0.55, 1 },
			},
		}
	end) or { 0.35, 0.92, 0.42, 1 }

	----------------------------------------------------------------- атласы
	safe(function()
		SMODS.Atlas { key = "enhancement", path = "enhancement.png", px = 71, py = 95 }
		return true
	end)
	safe(function()
		SMODS.Atlas { key = "jokers", path = "jokers.png", px = 71, py = 95 }
		return true
	end)

	-- иконка мода: новые сборки создают её из manifest.icon_path сами,
	-- старые ищут атлас <prefix>_modicon — регистрируем, если его нет
	safe(function()
		local prefix = (SMODS.current_mod and SMODS.current_mod.prefix) or "rad"
		if SMODS.Atlas and not (SMODS.Atlases and SMODS.Atlases[prefix .. "_modicon"]) then
			SMODS.Atlas { key = "modicon", path = "icon.png", px = 256, py = 256 }
		end
		return true
	end)

	----------------------------------------------------------------- редкость
	local rarity = safe(function()
		return SMODS.Rarity {
			key = "radioactive",
			badge_colour = badge_colour,
			default_weight = 0.06,
			pools = { Joker = { weight = 0.06 } },
			loc_txt = { name = "Radioactive" },
			get_weight = function(self, weight, object_type)
				return weight
			end,
		}
	end)
	local rarity_key = (rarity and rarity.key) or "rad_radioactive"

	-- Локализация с запасом: разные сборки ищут метку по разным ключам.
	safe(function()
		local misc = G.localization.misc
		for _, k in ipairs({ "k_radioactive", "k_" .. rarity_key:lower(), "k_rad_radioactive" }) do
			misc.labels[k] = "Radioactive"
			misc.dictionary[k] = "Radioactive"
		end
	end)

	-- Если Steamodded не успел добавить редкость в пул — добавляем сами,
	-- ровно один раз (дубликат удвоил бы шанс выпадения).
	local function ensure_rarity_injected()
		safe(function()
			local ot = SMODS.ObjectTypes and SMODS.ObjectTypes.Joker
			if not (ot and ot.rarities and rarity) then return end
			for _, v in ipairs(ot.rarities) do
				if v.key == rarity_key then return end
			end
			SMODS.inject_rarity(ot, rarity)
		end)
	end

	----------------------------------------------------------------- энхансмент
	local enhancement = safe(function()
		return SMODS.Enhancement {
			key = "radioactive",
			atlas = "enhancement",
			pos = { x = 0, y = 0 },
			config = {
				bonus = 50,    -- +50 чипов
				x_mult = 1.5,  -- x1.5 Mult
				rad_grow = 4,  -- +4 чипа за срабатывание
				rad_max = 200, -- потолок роста
			},
			loc_txt = {
				name = "Radioactive",
				text = {
					"{C:chips}+#1#{} Chips",
					"{X:mult,C:white} X#2# {} Mult",
					"{C:inactive}(gains {C:chips}+#3#{C:inactive} Chips when scored){}",
				},
			},
			loc_vars = function(self, info_queue, card)
				local a = (card and card.ability) or {}
				return { vars = { a.bonus or 50, a.x_mult or 1.5, a.rad_grow or 4 } }
			end,
			calculate = function(self, card, context)
				-- отыграла: фонит и навсегда прибавляет себе чипы
				if context and context.main_scoring and context.cardarea == G.play then
					local a = card.ability
					local grow = a.rad_grow or 4
					local max = a.rad_max or 200
					if (a.bonus or 0) < max then
						a.bonus = (a.bonus or 0) + grow
						if card.juice_up then pcall(card.juice_up, card, 0.15, 0.2) end
						return { chips = grow }
					end
				end
			end,
		}
	end)
	local enh_key = (enhancement and enhancement.key) or "m_rad_radioactive"

	----------------------------------------------------------------- джокеры
	local function is_radioactive(card)
		return (card and card.config and card.config.center and card.config.center.key == enh_key) and true or false
	end

	local joker_defs = {
		{
			key = "meltdown",
			pos = { x = 0, y = 0 },
			cost = 10,
			config = { extra = { xmult = 2, gain = 0.15 } },
			loc_txt = {
				name = "Meltdown",
				text = {
					"{X:mult,C:white} X#1# {} Mult",
					"{C:inactive}Gains {C:mult}+#2#{C:inactive} X Mult for{}",
					"{C:inactive}each Radioactive card scored{}",
				},
			},
			loc_vars = function(self, info_queue, card)
				local e = (card and card.ability and card.ability.extra) or {}
				return { vars = { e.xmult or 2, e.gain or 0.15 } }
			end,
			calculate = function(self, card, context)
				local e = card.ability.extra
				e.xmult = tonumber(e.xmult) or 2
				e.gain = tonumber(e.gain) or 0.15

				if context and context.individual and context.cardarea == G.play and is_radioactive(context.other_card) then
					e.xmult = round2(e.xmult + e.gain)
					if card.juice_up then pcall(card.juice_up, card, 0.2, 0.3) end
				end

				if context and context.joker_main and e.xmult > 1 then
					return { x_mult = e.xmult }
				end
			end,
		},
		{
			key = "geiger_counter",
			pos = { x = 1, y = 0 },
			cost = 8,
			config = { extra = { chips_each = 18 } },
			loc_txt = {
				name = "Geiger Counter",
				text = {
					"{C:chips}+#1#{} Chips for each",
					"{C:inactive}Radioactive card held in hand{}",
				},
			},
			loc_vars = function(self, info_queue, card)
				local e = (card and card.ability and card.ability.extra) or {}
				return { vars = { e.chips_each or 18 } }
			end,
			calculate = function(self, card, context)
				if context and context.joker_main then
					local n = 0
					for _, c in ipairs((G.hand and G.hand.cards) or {}) do
						if is_radioactive(c) then n = n + 1 end
					end
					if n > 0 then
						return { chips = (card.ability.extra.chips_each or 18) * n }
					end
				end
			end,
		},
		{
			key = "half_life",
			pos = { x = 2, y = 0 },
			cost = 9,
			config = { extra = { every = 3, xmult = 3, counter = 0 } },
			loc_txt = {
				name = "Half-Life",
				text = {
					"Every {C:attention}#1#{} hands played,",
					"the next hand scores {X:mult,C:white} X#2# {} Mult",
					"{C:inactive}(next in #3#){}",
				},
			},
			loc_vars = function(self, info_queue, card)
				local e = (card and card.ability and card.ability.extra) or {}
				local every = e.every or 3
				return { vars = { every, e.xmult or 3, math.max(1, every - ((e.counter or 0) % every)) } }
			end,
			calculate = function(self, card, context)
				local e = card.ability.extra
				e.counter = tonumber(e.counter) or 0
				e.every = math.max(1, tonumber(e.every) or 3)

				if context and context.joker_main and (e.counter + 1) % e.every == 0 then
					return { x_mult = e.xmult or 3 }
				end
				if context and context.after and not context.blueprint then
					e.counter = (e.counter + 1) % e.every
				end
			end,
		},
	}

	-- Редкость в Joker должна существовать в G.P_JOKER_RARITY_POOLS, иначе
	-- Steamodded падает на assert при инжекте. Пул создаёт сама редкость,
	-- поэтому проверяем реестр SMODS.Rarities, а не пул.
	local joker_rarity = "Rare"
	if rarity and SMODS.Rarities and SMODS.Rarities[rarity_key] then
		joker_rarity = rarity_key
	else
		log("редкость Radioactive недоступна — джокеры уйдут в Rare", true)
	end

	for _, def in ipairs(joker_defs) do
		def.atlas = "jokers"
		def.unlocked = true
		def.blueprint_compat = true
		def.eternal_compat = true
		def.rarity = joker_rarity
		if not safe(function() return SMODS.Joker(def) ~= nil end) then
			log("джокер " .. def.key .. " не зарегистрировался", true)
		end
	end

	----------------------------------------------------------------- звук
	local MOD_PATH = (SMODS.current_mod and SMODS.current_mod.path)
		or (SMODS.Mods and SMODS.Mods[MOD_ID] and SMODS.Mods[MOD_ID].path)

	local function mod_path_now()
		if MOD_PATH then return MOD_PATH end
		local m = SMODS.Mods and SMODS.Mods[MOD_ID]
		return m and m.path
	end

	-- Читаем wav с диска. NFS.read принимает один путь и отдаёт содержимое;
	-- io.open — запасной путь на случай, если nativefs не поднялся.
	local function read_file(name)
		local base = mod_path_now()
		if not base then return nil end
		if base:sub(-1) ~= "/" then base = base .. "/" end
		local path = base .. "assets/sounds/" .. name

		local nfs = SMODS.NFS or NFS
		if nfs and nfs.getNormalizedPath then
			path = safe(nfs.getNormalizedPath, path) or path
		end

		local bytes
		if nfs and nfs.read then
			bytes = safe(nfs.read, path)
		end
		if not bytes and type(io) == "table" and io.open then
			local f = io.open(path, "rb")
			if f then
				bytes = f:read("*a")
				f:close()
			end
		end
		if type(bytes) ~= "string" or #bytes == 0 then return nil end

		if love.filesystem and love.filesystem.newFileData then
			return love.filesystem.newFileData(bytes, name)
		end
		return nil
	end

	local sources, attempts = {}, {}

	local function get_source(name)
		if sources[name] then return sources[name] end
		if (attempts[name] or 0) >= 3 then return nil end
		attempts[name] = (attempts[name] or 0) + 1
		local ok, src = pcall(function()
			local data = read_file(name)
			if not data then return nil end
			local dec = love.sound.newDecoder(data)
			if not dec then return nil end
			return love.audio.newSource(dec, "static")
		end)
		if ok and src then
			sources[name] = src
			return src
		end
		if attempts[name] >= 3 then log("звук " .. name .. " не поднялся — тишина") end
		return nil
	end

	local function volume(kind)
		local vols = G and G.SETTINGS and G.SETTINGS.volumes
		local v = vols and (vols[kind] or vols[kind:lower()] or vols[kind:upper()])
		if type(v) == "number" then return v end
		if type(v) == "table" then
			if v[2] == false then return 0 end
			if type(v[1]) == "number" then return v[1] end
		end
		return 1
	end

	local function sfx(name, vol, kind)
		local src = get_source(name)
		if not src then return end
		pcall(function()
			local v = (vol or 1) * volume(kind or "SFX")
			if v <= 0 then return end
			local s = src:clone()
			s:setVolume(math.min(1, v))
			s:play()
		end)
	end

	----------------------------------------------------------------- музыка
	local music = { source = nil, playing = false, enabled = true }

	local function music_start()
		if not music.enabled or music.playing then return end
		local src = music.source or get_source("radioactive_loop.wav")
		if not src then return end
		music.source = src
		pcall(function()
			local vol = volume("Music")
			if vol <= 0 then return end
			src:setLooping(true)
			src:setVolume(math.min(1, vol * 0.55))
			src:play()
			music.playing = true
		end)
	end

	local function music_stop()
		if not (music.source and music.playing) then return end
		pcall(function()
			music.source:stop()
			music.playing = false
		end)
	end

	local function music_toggle()
		music.enabled = not music.enabled
		if music.enabled then music_start() else music_stop() end
	end

	----------------------------------------------------------------- колода
	local function irradiate(card)
		if not (card and card.set_ability) then return end
		local center = G.P_CENTERS and G.P_CENTERS[enh_key]
		if not center then return end
		if card.config and card.config.center and card.config.center.key == enh_key then return end
		safe(function() card:set_ability(center) end)
	end

	local function irradiate_deck(announce)
		local n = 0
		for _, card in ipairs((G and G.playing_cards) or {}) do
			if not is_radioactive(card) then
				irradiate(card)
				n = n + 1
			end
		end
		if n > 0 and announce then
			sfx("rad_irradiate.wav", 0.8)
			log("заражено карт: " .. n)
		end
		return n
	end

	----------------------------------------------------------------- меню (F6)
	local browser = { open = false, category = "joker", page = 1, per_page = 20 }

	local CATEGORIES = {
		{ key = "joker", label = "Jokers", set = "Joker" },
		{ key = "tarot", label = "Tarots", set = "Tarot" },
		{ key = "planet", label = "Planets", set = "Planet" },
		{ key = "spectral", label = "Spectral", set = "Spectral" },
		{ key = "voucher", label = "Vouchers", set = "Voucher" },
	}

	local function pool_for(set_name)
		local out = {}
		for _, center in ipairs((G.P_CENTER_POOLS or {})[set_name] or {}) do
			if not center.hidden and not center.omit then
				out[#out + 1] = center
			end
		end
		table.sort(out, function(a, b) return tostring(a.key) < tostring(b.key) end)
		return out
	end

	local function spawn(center)
		if not center then return end

		if center.set == "Voucher" then
			-- как магазин: карта ваучера -> apply_to_run (внутри вызывается redeem)
			local applied = safe(function()
				G.GAME.used_vouchers = G.GAME.used_vouchers or {}
				G.GAME.used_vouchers[center.key] = true
				if type(Card) ~= "function" or not (G.ROOM and G.CARD_W and G.P_CARDS and G.P_CARDS.empty) then
					return false
				end
				local card = Card(G.ROOM.T.x, G.ROOM.T.y, G.CARD_W, G.CARD_H, G.P_CARDS.empty, center)
				if not card then return false end
				if card.start_materialize then pcall(card.start_materialize, card) end
				pcall(card.apply_to_run, card)
				if card.remove then pcall(card.remove, card) end
				return true
			end)
			if not applied then
				-- запасной путь: у новых ваучеров redeem умеет работать без карты
				safe(function()
					if type(center.redeem) == "function" then center:redeem() end
				end)
			end
			sfx("rad_open.wav", 0.9)
			return
		end

		local area = center.consumeable and G.consumeables or G.jokers
		if not area then return end
		if #area.cards >= (area.config.card_limit or 5) then
			sfx("rad_close.wav", 0.8) -- нет места
			return
		end

		local card = safe(function()
			if SMODS.add_card then
				return SMODS.add_card { key = center.key, area = area }
			end
			local c = create_card(center.set, area, nil, nil, nil, nil, center.key)
			if c then
				c:add_to_deck()
				area:emplace(c)
			end
			return c
		end)

		if card then
			sfx("rad_open.wav", 0.9)
			if center.set == "Joker" then sfx("rad_hit.wav", 0.45) end
		end
	end

	local function close_menu()
		browser.open = false
		if G.rad_menu then
			safe(function() G.rad_menu:remove() end)
			G.rad_menu = nil
		end
		sfx("rad_close.wav", 0.85)
	end

	local function build_menu()
		local node = safe(function()
			local items = pool_for("Joker")
			for _, c in ipairs(CATEGORIES) do
				if c.key == browser.category then items = pool_for(c.set) end
			end
			local pages = math.max(1, math.ceil(#items / browser.per_page))
			if browser.page > pages then browser.page = pages end
			local start_i = (browser.page - 1) * browser.per_page + 1

			local nodes = {}

			-- строка категорий
			local cat_row = {}
			for _, cat in ipairs(CATEGORIES) do
				cat_row[#cat_row + 1] = {
					n = G.UIT.C,
					config = {
						align = "cm", padding = 0.05, r = 0.1,
						colour = (browser.category == cat.key) and G.C.GREEN or G.C.GREY,
						button = "rad_cat", ref_table = cat,
					},
					nodes = { { n = G.UIT.T, config = { text = cat.label, scale = 0.26, colour = G.C.UI.TEXT_LIGHT } } },
				}
			end

			nodes[#nodes + 1] = {
				n = G.UIT.R,
				config = { align = "cm", padding = 0.05 },
				nodes = {
					{ n = G.UIT.C, config = { align = "cm", r = 0.1, colour = G.C.RED, padding = 0.06, button = "rad_close" },
					  nodes = { { n = G.UIT.T, config = { text = "X", scale = 0.3, colour = G.C.UI.TEXT_LIGHT } } } },
					{ n = G.UIT.C, config = { align = "cm", padding = 0.08 },
					  nodes = { { n = G.UIT.T, config = { text = "RADIATION CONSOLE", scale = 0.38, colour = G.C.GREEN } } } },
					{ n = G.UIT.C, config = { align = "cm", padding = 0.04 }, nodes = cat_row },
				},
			}

			-- сетка 5 x 4
			for row = 0, math.ceil(browser.per_page / 5) - 1 do
				local cells = {}
				for col = 0, 4 do
					local item = items[start_i + row * 5 + col]
					if item then
						local sprite = safe(function()
							local key = item.atlas or "Joker"
							local atlas = (SMODS.get_atlas and SMODS.get_atlas(key))
								or (G.ASSET_ATLAS and (G.ASSET_ATLAS[key] or G.ASSET_ATLAS["Joker"]))
							if not atlas then return nil end
							local pos = item.pos or { x = 0, y = 0 }
							-- SMODS.create_sprite учитывает sprite_args и state-атласы
							if SMODS.create_sprite then
								return SMODS.create_sprite(0, 0, 0.34, 0.34, atlas, pos, item.sprite_args)
							end
							local cls = (SMODS.get_atlas_sprite_class and SMODS.get_atlas_sprite_class(key)) or Sprite
							if type(cls) ~= "function" then cls = Sprite end
							return cls(0, 0, 0.34, 0.34, atlas, pos)
						end)

						local cell_nodes
						if sprite then
							cell_nodes = { { n = G.UIT.O, config = { object = sprite } } }
						else
							-- без спрайта всё равно даём кнопку: консоль должна работать
							local label = tostring(item.name or item.key or "?")
							if #label > 9 then label = label:sub(1, 9) end
							cell_nodes = { { n = G.UIT.T, config = { text = label, scale = 0.2, colour = G.C.UI.TEXT_LIGHT } } }
						end

						cells[#cells + 1] = {
							n = G.UIT.C,
							config = {
								align = "cm", padding = 0.05, r = 0.08, minw = 0.7, minh = 0.9,
								colour = G.C.BLACK, emboss = 0.04,
								button = "rad_spawn", ref_table = item,
							},
							nodes = cell_nodes,
						}
					end
				end
				if #cells > 0 then
					nodes[#nodes + 1] = { n = G.UIT.R, config = { align = "cm", padding = 0.02 }, nodes = cells }
				end
			end

			nodes[#nodes + 1] = {
				n = G.UIT.R,
				config = { align = "cm", padding = 0.06 },
				nodes = {
					{ n = G.UIT.C, config = { align = "cm", r = 0.1, colour = G.C.GREY, padding = 0.06, button = "rad_prev" },
					  nodes = { { n = G.UIT.T, config = { text = "<", scale = 0.3, colour = G.C.UI.TEXT_LIGHT } } } },
					{ n = G.UIT.C, config = { align = "cm", padding = 0.1 },
					  nodes = { { n = G.UIT.T, config = { text = browser.page .. " / " .. pages, scale = 0.3, colour = G.C.UI.TEXT_LIGHT } } } },
					{ n = G.UIT.C, config = { align = "cm", r = 0.1, colour = G.C.GREY, padding = 0.06, button = "rad_next" },
					  nodes = { { n = G.UIT.T, config = { text = ">", scale = 0.3, colour = G.C.UI.TEXT_LIGHT } } } },
				},
			}

			return UIBox {
				definition = {
					n = G.UIT.ROOT,
					config = { align = "cm", colour = G.C.BLACK, r = 0.1, padding = 0.12, emboss = 0.05 },
					nodes = nodes,
				},
				config = { align = "cm", offset = { x = 0, y = 0 } },
			}
		end)
		return node
	end

	local function refresh_menu()
		if not browser.open then return end
		if G.rad_menu then
			safe(function() G.rad_menu:remove() end)
			G.rad_menu = nil
		end
		G.rad_menu = build_menu()
		if not G.rad_menu then
			log("меню не собралось (нет UI-данных)", true)
			browser.open = false
		end
	end

	local function in_run()
		return (G and G.GAME and G.STAGES and G.STAGE == G.STAGES.RUN and G.jokers) and true or false
	end

	local function open_menu()
		if not in_run() then
			-- в главном меню и в лобби раздавать некуда
			sfx("rad_close.wav", 0.6)
			log("меню доступно только в забеге")
			return
		end
		browser.open = true
		browser.page = 1
		sfx("rad_open.wav", 0.9)
		refresh_menu()
	end

	local function toggle_menu()
		if browser.open then close_menu() else open_menu() end
	end

	G.FUNCS.rad_close = function() close_menu() end
	G.FUNCS.rad_cat = function(e)
		local cat = e and e.config and e.config.ref_table
		if cat then
			browser.category = cat.key
			browser.page = 1
			refresh_menu()
		end
	end
	G.FUNCS.rad_spawn = function(e)
		spawn(e and e.config and e.config.ref_table)
	end
	G.FUNCS.rad_prev = function()
		browser.page = math.max(1, browser.page - 1)
		refresh_menu()
	end
	G.FUNCS.rad_next = function()
		browser.page = browser.page + 1
		refresh_menu()
	end

	----------------------------------------------------------------- клавиши
	local bind_menu, bind_music = false, false
	if SMODS.Keybind then
		bind_menu = safe(function()
			SMODS.Keybind { key_pressed = HOTKEY_MENU, action = function() toggle_menu() end }
			return true
		end) or false
		bind_music = safe(function()
			SMODS.Keybind { key_pressed = HOTKEY_MUSIC, action = function() music_toggle() end }
			return true
		end) or false
	end

	if not (bind_menu and bind_music) and love and love.keypressed then
		local kp_ref = love.keypressed
		function love.keypressed(key, ...)
			safe(function()
				if key == HOTKEY_MENU then toggle_menu()
				elseif key == HOTKEY_MUSIC then music_toggle() end
			end)
			return kp_ref(key, ...)
		end
	end

	----------------------------------------------------------------- старт забега
	local run_ref = Game.start_run
	function Game:start_run(args)
		safe(run_ref, self, args)
		safe(function()
			ensure_rarity_injected()
			if G.E_MANAGER then
				G.E_MANAGER:add_event(Event {
					trigger = "immediate",
					func = function()
						safe(function() irradiate_deck(true) end)
						safe(music_start)
						return true
					end,
				})
			end
		end)
	end

	----------------------------------------------------------------- апдейт
	local scan_timer, last_count = 0, -1
	local update_ref = Game.update
	function Game:update(dt)
		safe(update_ref, self, dt)
		safe(function()
			-- музыка живёт только в забеге
			if G and G.STATE then
				if G.STATE == G.STATES.MENU or G.STATE == G.STATES.GAME_OVER then
					music_stop()
					-- забег кончился — консоль закрываем, раздавать больше некуда
					if browser.open then close_menu() end
				elseif music.enabled and not music.playing and G.GAME and G.STATE ~= G.STATES.SPLASH then
					music_start()
				end
			end

			-- раз в секунду дозаражаем карты, полученные по ходу забега
			scan_timer = scan_timer + (dt or 0)
			if scan_timer < 1.0 then return end
			scan_timer = 0
			if G and G.GAME and G.playing_cards then
				local count = #G.playing_cards
				if count ~= last_count then
					last_count = count
					irradiate_deck(false)
				end
			end
		end)
	end

	log("загружен: редкость '" .. rarity_key .. "', энхансмент, 3 джокера, меню по " .. HOTKEY_MENU:upper())
end

local ok, err = pcall(init)
if not ok then
	log("ошибка инициализации: " .. tostring(err), true)
end
