-- Gravity Hammer: регистрируем заклинание в списке действий оружия.
ModLuaFileAppend( "data/scripts/gun/gun_actions.lua", "mods/gravity_hammer/files/spell.lua" )

----------------------------------------------------------------------
-- Что выдаётся на старте забега (рядом с игроком, подобрать по E):
--  1) готовая палочка "Gravity Hammer" с уже вставленным заклинанием
--     и вторым свободным слотом — сразу можно стрелять;
--  2) запасная карта заклинания — на случай, если палочка потеряется.
-- Нужно только искать молот в сундуках — поставь GIVE_KIT_AT_START = false.
----------------------------------------------------------------------
local GIVE_KIT_AT_START = true
local KIT_DELAY_FRAMES = 30

local pending_player = nil
local frames_left = -1

function OnPlayerSpawned( player_entity )
	if GIVE_KIT_AT_START ~= true then return end
	if player_entity == nil then return end
	if GameHasFlagRun( "gravity_hammer_kit_given" ) then return end

	pending_player = player_entity
	frames_left = KIT_DELAY_FRAMES
end

function OnWorldPostUpdate()
	if frames_left < 0 then return end

	frames_left = frames_left - 1
	if frames_left > 0 then return end
	frames_left = -1

	local player = pending_player
	pending_player = nil
	if player == nil then return end
	if GameHasFlagRun( "gravity_hammer_kit_given" ) then return end

	local x, y = EntityGetTransform( player )
	if x == nil then return end

	-- 1) палочка с молотом внутри
	local ok_wand = pcall( EntityLoad, "mods/gravity_hammer/files/hammer_wand.xml", x - 26, y )
	-- 2) запасная карта заклинания (подбирается в инвентарь)
	local ok_card = pcall( CreateItemActionEntity, "GRAVITY_HAMMER", x + 26, y )

	if ok_wand or ok_card then
		GameAddFlagRun( "gravity_hammer_kit_given" )
	end
end
