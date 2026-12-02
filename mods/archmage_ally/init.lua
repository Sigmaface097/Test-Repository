-- Archmage Ally: регистрируем заклинание призыва.
ModLuaFileAppend( "data/scripts/gun/gun_actions.lua", "mods/archmage_ally/files/spell.lua" )

----------------------------------------------------------------------
-- На старте забега выдаём палочку с уже вставленным призывом и запасную карту.
-- Нужно искать призыв в сундуках — GIVE_KIT_AT_START = false.
----------------------------------------------------------------------
local GIVE_KIT_AT_START = true
local KIT_DELAY_FRAMES = 45

local pending_player = nil
local frames_left = -1

function OnPlayerSpawned( player_entity )
	if GIVE_KIT_AT_START ~= true then return end
	if player_entity == nil then return end
	if GameHasFlagRun( "archmage_kit_given" ) then return end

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
	if GameHasFlagRun( "archmage_kit_given" ) then return end

	local x, y = EntityGetTransform( player )
	if x == nil then return end

	local ok_wand = pcall( EntityLoad, "mods/archmage_ally/files/archmage_wand.xml", x - 26, y )
	local ok_card = pcall( CreateItemActionEntity, "ARCHMAGE_ALLY", x + 26, y )

	if ok_wand or ok_card then
		GameAddFlagRun( "archmage_kit_given" )
	end
end
