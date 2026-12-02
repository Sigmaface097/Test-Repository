-- Gravity Hammer: регистрируем заклинание в списке действий оружия.
ModLuaFileAppend( "data/scripts/gun/gun_actions.lua", "mods/gravity_hammer/files/spell.lua" )

----------------------------------------------------------------------
-- Выдача заклинания сразу на старте забега.
-- В начале новой игры рядом с игроком падает карта Gravity Hammer:
-- подобрать её и вставить в палочку в инвентаре, как обычную карту.
-- Нужно искать молот только в сундуках и магазинах — поставь false.
----------------------------------------------------------------------
local GIVE_CARD_AT_START = true
local CARD_DELAY_FRAMES = 30

local pending_player = nil
local frames_left = -1

function OnPlayerSpawned( player_entity )
	if GIVE_CARD_AT_START ~= true then return end
	if player_entity == nil then return end
	if GameHasFlagRun( "gravity_hammer_card_given" ) then return end

	pending_player = player_entity
	frames_left = CARD_DELAY_FRAMES
end

function OnWorldPostUpdate()
	if frames_left < 0 then return end

	frames_left = frames_left - 1
	if frames_left > 0 then return end
	frames_left = -1

	local player = pending_player
	pending_player = nil
	if player == nil then return end
	if GameHasFlagRun( "gravity_hammer_card_given" ) then return end

	local x, y = EntityGetTransform( player )
	if x == nil then return end

	-- карта заклинания, как из сундука: подбирается в инвентарь
	local ok = pcall( CreateItemActionEntity, "GRAVITY_HAMMER", x + 26, y )
	if ok then
		GameAddFlagRun( "gravity_hammer_card_given" )
	end
end
