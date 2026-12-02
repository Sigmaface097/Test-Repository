-- Архимаг-союзник: ИИ, анимация, способности.
-- Всё состояние — в VariableStorageComponent самого мага (можно призывать
-- несколько, каждый живёт своей жизнью).

dofile_once( "data/scripts/lib/utilities.lua" )

local eid = GetUpdatedEntityID()
local t   = GameGetFrameNum()

----------------------------------------------------------------------
-- хранилище
----------------------------------------------------------------------
local function storage( entity, key )
	for _, comp in ipairs( EntityGetComponent( entity, "VariableStorageComponent" ) or {} ) do
		if ComponentGetValue2( comp, "name" ) == key then return comp end
	end
	return nil
end

local function get_str( e, key, default )
	local c = storage( e, key )
	if c == nil then return default end
	return ComponentGetValue2( c, "value_string" )
end

local function get_num( e, key, default )
	local c = storage( e, key )
	if c == nil then return default end
	return ComponentGetValue2( c, "value_float" )
end

local function set_str( e, key, value )
	local c = storage( e, key )
	if c == nil then
		EntityAddComponent2( e, "VariableStorageComponent", { name = key, value_string = value } )
	else
		ComponentSetValue2( c, "value_string", value )
	end
end

local function set_num( e, key, value )
	local c = storage( e, key )
	if c == nil then
		EntityAddComponent2( e, "VariableStorageComponent", { name = key, value_float = value } )
	else
		ComponentSetValue2( c, "value_float", value )
	end
end

----------------------------------------------------------------------
-- анимация: 4 кадра парения + кадр каста
----------------------------------------------------------------------
local ANIM_TAGS = { "frame0", "frame1", "frame2", "frame3", "cast" }

local function set_anim( tag )
	if get_str( eid, "am_anim", "" ) == tag then return end
	set_str( eid, "am_anim", tag )

	local all = EntityGetComponentIncludingDisabled( eid, "SpriteComponent" ) or {}

	for i, name in ipairs( ANIM_TAGS ) do
		local found = EntityGetComponentIncludingDisabled( eid, "SpriteComponent", name )
		local comp = nil
		if found ~= nil and #found > 0 then
			comp = found[1]
		elseif all[i] ~= nil then
			comp = all[i]              -- запасной путь: порядок компонентов в XML
		end

		if comp ~= nil then
			EntitySetComponentIsEnabled( eid, comp, name == tag )
		end
	end
end

----------------------------------------------------------------------
-- вводные данные
----------------------------------------------------------------------
local x, y = EntityGetTransform( eid )

if get_num( eid, "am_init", 0 ) == 0 then
	set_num( eid, "am_init", 1 )
	set_num( eid, "am_seed", math.random( 0, 40 ) )
	set_num( eid, "am_attack_cd", 30 )
	set_num( eid, "am_nova_cd", 240 )
	set_num( eid, "am_heal_cd", 600 )
	set_num( eid, "am_blink_cd", 0 )
	set_str( eid, "am_state", "idle" )
end

local seed    = get_num( eid, "am_seed", 0 )
local state   = get_str( eid, "am_state", "idle" )
local players = EntityGetWithTag( "player_unit" )
local player  = nil
if players ~= nil and #players > 0 then player = players[1] end

----------------------------------------------------------------------
-- смерть: прощальная сверхновая (по факту почти недостижима)
----------------------------------------------------------------------
local dm = EntityGetComponent( eid, "DamageModelComponent" )
if dm ~= nil then
	local hp = ComponentGetValue2( dm[1], "hp" )
	if hp ~= nil and hp <= 0 then
		for i = 1, 6 do
			EntityLoad( "data/entities/particles/particle_explosion/explosion_flare_blue.xml",
				x + math.random( -20, 20 ), y + math.random( -20, 20 ) )
		end
		GamePlaySound( "data/audio/Desktop/misc.bank", "misc/sun/supernova", x, y )
		GameScreenshake( 30 )
		EntityKill( eid )
		return
	end
end

if player == nil then
	set_anim( ( seed + math.floor( t / 7 ) ) % 4 == 0 and "frame0" or "frame1" )
	return
end

local px, py = EntityGetTransform( player )
local pdx, pdy = px - x, py - y
local pdist = math.sqrt( pdx * pdx + pdy * pdy )

----------------------------------------------------------------------
-- телепорт, если отстал или застрял
----------------------------------------------------------------------
local blink_cd = get_num( eid, "am_blink_cd", 0 ) - 1
set_num( eid, "am_blink_cd", blink_cd )

if pdist > 340 and blink_cd <= 0 then
	for i = 1, 4 do
		EntityLoad( "data/entities/particles/particle_explosion/explosion_flare_blue_small.xml",
			x + math.random( -12, 12 ), y + math.random( -12, 12 ) )
	end
	local nx = px - 34 - math.random( 0, 14 )
	local ny = py - 26 + math.random( -8, 8 )
	EntitySetTransform( eid, nx, ny, 0, 1, 1 )
	x, y = nx, ny
	for i = 1, 4 do
		EntityLoad( "data/entities/particles/particle_explosion/explosion_flare_blue_small.xml",
			x + math.random( -12, 12 ), y + math.random( -12, 12 ) )
	end
	GamePlaySound( "data/audio/Desktop/projectiles.bank", "player_projectiles/swapper/swap", x, y )
	set_num( eid, "am_blink_cd", 90 )
end

----------------------------------------------------------------------
-- парение рядом с игроком (плавно, с покачиванием)
----------------------------------------------------------------------
if state ~= "cast" then
	local target_x = px - 36 + math.cos( ( t + seed * 10 ) * 0.02 ) * 16
	local target_y = py - 30 + math.sin( ( t + seed * 10 ) * 0.05 ) * 7

	local nx = x + ( target_x - x ) * 0.11
	local ny = y + ( target_y - y ) * 0.11
	EntitySetTransform( eid, nx, ny, 0, 1, 1 )
	x, y = nx, ny
end

----------------------------------------------------------------------
-- поиск цели
----------------------------------------------------------------------
local function nearest_enemy( max_dist )
	local target = EntityGetClosestWithTag( x, y, "enemy" )
	if target == nil or target == 0 then return nil, 0 end
	local tx, ty = EntityGetTransform( target )
	local d = math.sqrt( ( tx - x ) ^ 2 + ( ty - y ) ^ 2 )
	if d > max_dist then return nil, d end
	return target, d
end

----------------------------------------------------------------------
-- каст: подготовка -> выстрел -> возврат в парение
----------------------------------------------------------------------
if state == "cast" then
	local timer = get_num( eid, "am_cast_timer", 0 ) - 1
	set_num( eid, "am_cast_timer", timer )

	if timer == 8 then
		local target = nearest_enemy( 460 )
		if target ~= nil then
			local tx, ty = EntityGetTransform( target )
			local dx, dy = tx - x, ty - y
			local d = math.sqrt( dx * dx + dy * dy ) + 0.01

			local bolt = EntityLoad( "mods/archmage_ally/files/arcane_bolt.xml", x, y - 4 )
			local vel = EntityGetComponent( bolt, "VelocityComponent" )
			if vel ~= nil and #vel > 0 then
				ComponentSetValueVector2( vel[1], "mVelocity", dx / d * 520, dy / d * 520 )
			end

			GamePlaySound( "data/audio/Desktop/projectiles.bank", "projectiles/magic/create", x, y )
			for i = 1, 3 do
				EntityLoad( "data/entities/particles/particle_explosion/base_spark_trail.xml",
					x + math.random( -6, 6 ), y - 4 + math.random( -6, 6 ) )
			end
		end
	end

	if timer <= 0 then
		set_str( eid, "am_state", "idle" )
	end
end

----------------------------------------------------------------------
-- таймеры способностей
----------------------------------------------------------------------
local attack_cd = get_num( eid, "am_attack_cd", 0 ) - 1
local nova_cd   = get_num( eid, "am_nova_cd", 0 ) - 1
local heal_cd   = get_num( eid, "am_heal_cd", 0 ) - 1

----------------------------------------------------------------------
-- 1) арканные болты
----------------------------------------------------------------------
if attack_cd <= 0 and state == "idle" then
	local target = nearest_enemy( 460 )
	if target ~= nil then
		set_str( eid, "am_state", "cast" )
		set_num( eid, "am_cast_timer", 14 )
		attack_cd = 34 + math.random( 0, 14 )
	end
end

----------------------------------------------------------------------
-- 2) морозная новая: сносит толпу вокруг мага
----------------------------------------------------------------------
if nova_cd <= 0 and state ~= "cast" then
	local enemies = EntityGetInRadiusWithTag( x, y, 210, "enemy" ) or {}
	local near_player = EntityGetInRadiusWithTag( px, py, 190, "enemy" ) or {}
	for _, e in ipairs( near_player ) do
		local known = false
		for _, e2 in ipairs( enemies ) do if e2 == e then known = true end end
		if not known then enemies[#enemies + 1] = e end
	end
	if #enemies >= 2 then
		for _, enemy in ipairs( enemies ) do
			EntityInflictDamage( enemy, 1.8, "DAMAGE_PROJECTILE", "", "NONE", 0, 0, eid )
			local ex, ey = EntityGetTransform( enemy )
			PhysicsApplyForce( enemy, ( ex - x ) * 2.0, ( ey - y ) * 2.0 - 90 )
		end

		EntityLoad( "data/entities/particles/particle_explosion/explosion_flare_blue.xml", x, y )
		EntityLoad( "data/entities/particles/particle_explosion/explosion_flare_blue_small.xml", x, y )
		for i = 1, 8 do
			local a = math.random() * math.pi * 2
			EntityLoad( "data/entities/particles/particle_explosion/base_spark_trail.xml",
				x + math.cos( a ) * 40, y + math.sin( a ) * 40 )
		end

		GamePlaySound( "data/audio/Desktop/explosion.bank", "explosions/magic_rocket_big", x, y )
		GameScreenshake( 14 )
		nova_cd = 300
	end
end

----------------------------------------------------------------------
-- 3) лечение игрока
----------------------------------------------------------------------
if heal_cd <= 0 then
	local pdm = EntityGetComponent( player, "DamageModelComponent" )
	if pdm ~= nil then
		local hp = ComponentGetValue2( pdm[1], "hp" )
		local hp_max = ComponentGetValue2( pdm[1], "hp_max" )
		if hp ~= nil and hp_max ~= nil and hp_max > 0 and hp < hp_max * 0.6 then
			pcall( EntityInflictDamage, player, -6, "DAMAGE_HEALING", "", "NONE", 0, 0, eid )
			for i = 1, 5 do
				EntityLoad( "data/entities/particles/particle_explosion/explosion_flare_blue_small.xml",
					px + math.random( -12, 12 ), py + math.random( -14, 10 ) )
			end
			GamePlaySound( "data/audio/Desktop/misc.bank", "misc/chest_dark_open", px, py )
			heal_cd = 900
		end
	end
end

set_num( eid, "am_attack_cd", attack_cd )
set_num( eid, "am_nova_cd", nova_cd )
set_num( eid, "am_heal_cd", heal_cd )

----------------------------------------------------------------------
-- анимация и свечение
----------------------------------------------------------------------
if state == "cast" then
	set_anim( "cast" )
else
	set_anim( "frame" .. ( ( seed + math.floor( t / 7 ) ) % 4 ) )
end

local lights = EntityGetComponent( eid, "LightComponent" )
if lights ~= nil then
	local radius = 130
	if state == "cast" then radius = 210 end
	if nova_cd > 292 then radius = 260 end
	ComponentSetValue2( lights[1], "radius", radius )
end
