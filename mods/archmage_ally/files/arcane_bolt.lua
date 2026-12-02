-- Арканный болт: самонаведение, попадание, вспышка.

dofile_once( "data/scripts/lib/utilities.lua" )

local eid = GetUpdatedEntityID()
local x, y = EntityGetTransform( eid )

local function storage( entity, key )
	for _, comp in ipairs( EntityGetComponent( entity, "VariableStorageComponent" ) or {} ) do
		if ComponentGetValue2( comp, "name" ) == key then return comp end
	end
	return nil
end

local function get_num( e, key, default )
	local c = storage( e, key )
	if c == nil then return default end
	return ComponentGetValue2( c, "value_float" )
end

local function set_num( e, key, value )
	local c = storage( e, key )
	if c == nil then
		EntityAddComponent2( e, "VariableStorageComponent", { name = key, value_float = value } )
	else
		ComponentSetValue2( c, "value_float", value )
	end
end

if get_num( eid, "ab_init", 0 ) == 0 then
	set_num( eid, "ab_init", 1 )
	set_num( eid, "ab_age", 0 )
end

local age = get_num( eid, "ab_age", 0 ) + 1
set_num( eid, "ab_age", age )

local vel = EntityGetComponent( eid, "VelocityComponent" )
if vel == nil or #vel == 0 then return end
local vx, vy = ComponentGetValueVector2( vel[1], "mVelocity" )

----------------------------------------------------------------------
-- самонаведение
----------------------------------------------------------------------
local target = EntityGetClosestWithTag( x, y, "enemy" )
if target ~= nil and target ~= 0 then
	local tx, ty = EntityGetTransform( target )
	local dx, dy = tx - x, ty - y
	local d = math.sqrt( dx * dx + dy * dy ) + 0.01

	if d < 420 then
		local speed = math.max( 520, math.sqrt( vx * vx + vy * vy ) )
		local want_x, want_y = dx / d * speed, dy / d * speed
		vx = vx + ( want_x - vx ) * 0.22
		vy = vy + ( want_y - vy ) * 0.22
		ComponentSetValueVector2( vel[1], "mVelocity", vx, vy )
	end

	-- попадание
	if d < 20 then
		EntityInflictDamage( target, 1.2, "DAMAGE_PROJECTILE", "", "NONE", 0, 0, eid )

		for _, other in ipairs( EntityGetInRadiusWithTag( x, y, 46, "enemy" ) or {} ) do
			if other ~= target then
				EntityInflictDamage( other, 0.5, "DAMAGE_PROJECTILE", "", "NONE", 0, 0, eid )
			end
		end

		EntityLoad( "data/entities/particles/particle_explosion/explosion_flare_blue_small.xml", x, y )
		for i = 1, 3 do
			EntityLoad( "data/entities/particles/particle_explosion/base_spark_trail.xml",
				x + math.random( -8, 8 ), y + math.random( -8, 8 ) )
		end
		GamePlaySound( "data/audio/Desktop/projectiles.bank", "player_projectiles/iceskull_explosion/explode", x, y )

		EntityKill( eid )
		return
	end
end

----------------------------------------------------------------------
-- истечение срока
----------------------------------------------------------------------
if age > 250 then
	EntityLoad( "data/entities/particles/particle_explosion/explosion_flare_blue_small.xml", x, y )
	EntityKill( eid )
	return
end
