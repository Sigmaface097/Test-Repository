-- Gravity Hammer / Гравитационный молот
-- Состояния: fly -> slam -> pull -> blast -> return
-- Всё считается на кадр, состояние хранится в VariableStorageComponent самого молота,
-- поэтому на экране может быть несколько молотов одновременно.

dofile_once( "data/scripts/lib/utilities.lua" )

local eid = GetUpdatedEntityID()

----------------------------------------------------------------------
-- хранилище переменных (на каждую сущность своё)
----------------------------------------------------------------------
local function storage( entity, key )
	local comps = EntityGetComponent( entity, "VariableStorageComponent" )
	if comps == nil then return nil end
	for _, comp in ipairs( comps ) do
		if ComponentGetValue2( comp, "name" ) == key then return comp end
	end
	return nil
end

local function get_str( entity, key, default )
	local comp = storage( entity, key )
	if comp == nil then return default end
	return ComponentGetValue2( comp, "value_string" )
end

local function get_num( entity, key, default )
	local comp = storage( entity, key )
	if comp == nil then return default end
	return ComponentGetValue2( comp, "value_float" )
end

local function set_str( entity, key, value )
	local comp = storage( entity, key )
	if comp == nil then
		EntityAddComponent2( entity, "VariableStorageComponent", { name = key, value_string = value } )
	else
		ComponentSetValue2( comp, "value_string", value )
	end
end

local function set_num( entity, key, value )
	local comp = storage( entity, key )
	if comp == nil then
		EntityAddComponent2( entity, "VariableStorageComponent", { name = key, value_float = value } )
	else
		ComponentSetValue2( comp, "value_float", value )
	end
end

----------------------------------------------------------------------
-- данные кадра
----------------------------------------------------------------------
local x, y   = EntityGetTransform( eid )
local state  = get_str( eid, "gh_state", "fly" )
local age    = get_num( eid, "gh_age", 0 ) + 1
local spin   = get_num( eid, "gh_spin", 0 )
set_num( eid, "gh_age", age )

local vel = EntityGetComponent( eid, "VelocityComponent" )
if vel ~= nil then vel = vel[1] end

local vx, vy = 0, 0
if vel ~= nil then
	vx, vy = ComponentGetValueVector2( vel, "mVelocity" )
end
local speed = math.sqrt( vx * vx + vy * vy )

local function rotate( angle )
	EntitySetTransform( eid, x, y, angle, 1, 1 )
end

local function emit( path, ox, oy )
	EntityLoad( path, x + ox, y + oy )
end

----------------------------------------------------------------------
-- 1) ПОЛЁТ: молот бешено крутится, плазма тянется следом
----------------------------------------------------------------------
if state == "fly" then

	if age == 1 then
		GamePlaySound( "data/audio/Desktop/projectiles.bank", "projectiles/magic/create", x, y )
	end

	-- разгон до боевой скорости, чтобы бросок всегда был мощным
	if get_num( eid, "gh_boost", 0 ) == 0 and vel ~= nil then
		set_num( eid, "gh_boost", 1 )
		if speed > 0.01 then
			local k = 720 / speed
			ComponentSetValueVector2( vel, "mVelocity", vx * k, vy * k )
			vx, vy = vx * k, vy * k
			speed = 720
		end
	end

	spin = spin + 0.52
	set_num( eid, "gh_spin", spin )
	rotate( spin )

	if age % 3 == 0 then
		emit( "data/entities/particles/particle_explosion/explosion_flare_blue_small.xml", 0, 0 )
	end

	-- проверка «молот застрял / коснулся земли»: позиция не меняется 3 кадра подряд
	local last_y = get_num( eid, "gh_last_y", y )
	local last_x = get_num( eid, "gh_last_x", x )
	local still  = get_num( eid, "gh_still", 0 )
	if age > 6 and math.abs( y - last_y ) < 0.75 and math.abs( x - last_x ) < 0.75 then
		still = still + 1
	else
		still = 0
	end
	set_num( eid, "gh_last_y", y )
	set_num( eid, "gh_last_x", x )
	set_num( eid, "gh_still", still )

	if ( still >= 2 and age > 8 ) or age > 360 then
		set_str( eid, "gh_state", "slam" )
		set_num( eid, "gh_age", 0 )
	end

----------------------------------------------------------------------
-- 2) УДАР: остановка, пыль, тряска; молот вминается в грунт
----------------------------------------------------------------------
elseif state == "slam" then

	if vel ~= nil then ComponentSetValueVector2( vel, "mVelocity", 0, 0 ) end

	if age == 1 then
		-- фиксируем угол, чтобы молот «застрял» под наклоном
		rotate( spin )
		GamePlaySound( "data/audio/Desktop/misc.bank", "misc/temple_collapse", x, y )
		GameScreenshake( 14 )
		emit( "data/entities/particles/dust_explosion.xml", 0, 0 )
		emit( "data/entities/particles/particle_explosion/explosion_flare_medium.xml", 0, 0 )
		if ConvertMaterialOnAreaInstantly ~= nil then
			pcall( ConvertMaterialOnAreaInstantly, x, y + 4, 8, "air" )
		end
		emit( "data/entities/particles/particle_explosion/explosion_flare_blue.xml", 0, 0 )
		for i = 1, 4 do
			emit( "data/entities/particles/particle_explosion/base_spark_trail.xml",
				math.random( -18, 18 ), math.random( -14, 6 ) )
		end
	end

	-- немного вдавливаем в землю
	if age <= 10 and vel ~= nil then
		PhysicsApplyForce( eid, 0, 140 )
	end
	if age == 10 then
		emit( "data/entities/particles/particle_explosion/dust_cloud_gray.xml", 0, -4 )
	end

	if age > 20 then
		set_str( eid, "gh_state", "pull" )
		set_num( eid, "gh_age", 0 )
	end

----------------------------------------------------------------------
-- 3) ПРИТЯЖЕНИЕ: воронка, врагов тащит к точке удара
----------------------------------------------------------------------
elseif state == "pull" then

	local RADIUS = 300
	local power  = 1.0

	-- пульсация на последних кадрах — «заряжается»
	if age > 45 then power = 1.0 + ( age - 45 ) * 0.06 end

	for _, enemy in ipairs( EntityGetInRadiusWithTag( x, y, RADIUS, "enemy" ) or {} ) do
		local ex, ey = EntityGetTransform( enemy )
		local dx, dy = x - ex, y - ey
		local d = math.sqrt( dx * dx + dy * dy )
		if d > 6 and d < RADIUS then
			local falloff = 1.0 - d / RADIUS
			local f = 340 * falloff * power
			-- к центру + закручивание по орбите
			PhysicsApplyForce( enemy, dx / d * f, dy / d * f - 25 * falloff )
			PhysicsApplyForce( enemy, -dy / d * f * 0.35, dx / d * f * 0.35 )

			-- дополнительный «магнитный» подхват скорости для тяжёлых туш
			local evel = EntityGetComponent( enemy, "VelocityComponent" )
			if evel ~= nil then
				for _, comp in ipairs( evel ) do
					local evx, evy = ComponentGetValueVector2( comp, "mVelocity" )
					ComponentSetValueVector2( comp, "mVelocity",
						evx + dx / d * 2.2 * falloff,
						evy + dy / d * 2.2 * falloff )
				end
			end
		end
	end

	-- визуал воронки
	if age % 2 == 0 then
		local a = math.random() * math.pi * 2
		local r = 40 + math.random() * 200
		emit( "data/entities/particles/particle_explosion/base_spark_trail.xml",
			math.cos( a ) * r, math.sin( a ) * r * 0.7 )
	end
	if age % 12 == 0 then
		emit( "data/entities/particles/particle_explosion/explosion_flare_blue_small.xml",
			math.random( -24, 24 ), math.random( -24, 24 ) )
	end
	if age % 10 == 0 then
		GamePlaySound( "data/audio/Desktop/projectiles.bank", "projectiles/magic/create", x, y )
	end

	-- свет пульсирует
	local lights = EntityGetComponent( eid, "LightComponent" )
	if lights ~= nil then
		local lr = 150 + math.sin( age * 0.35 ) * 70 + ( age > 45 and ( age - 45 ) * 6 or 0 )
		ComponentSetValue2( lights[1], "radius", lr )
	end

	if age > 62 then
		set_str( eid, "gh_state", "blast" )
		set_num( eid, "gh_age", 0 )
	end

----------------------------------------------------------------------
-- 4) ВЗРЫВ: сносит всё в радиусе, вырывает воронку
----------------------------------------------------------------------
elseif state == "blast" then

	local RADIUS = 190

	if age == 1 then
		GamePlaySound( "data/audio/Desktop/explosion.bank", "explosions/magic_rocket_big", x, y )
		GameScreenshake( 34 )

		-- воронка (если движок даёт функцию — иначе просто пропускаем)
		if ConvertMaterialOnAreaInstantly ~= nil then
			pcall( ConvertMaterialOnAreaInstantly, x, y, 22, "air" )
		end

		emit( "data/entities/particles/particle_explosion/explosion_flare.xml", 0, -6 )
		emit( "data/entities/particles/particle_explosion/explosion_flare_blue.xml", 0, -6 )
		emit( "data/entities/particles/particle_explosion/explosion_smoke_gunpowder.xml", 0, -8 )
		emit( "data/entities/particles/image_emitters/image_explosion.xml", 0, -6 )
		for i = 1, 6 do
			emit( "data/entities/particles/particle_explosion/base_spark_trail.xml",
				math.random( -40, 40 ), math.random( -34, 12 ) )
		end

		-- урон + отброс врагов
		for _, enemy in ipairs( EntityGetInRadiusWithTag( x, y, RADIUS, "enemy" ) or {} ) do
			EntityInflictDamage( enemy, 2.6, "DAMAGE_PROJECTILE", "", "NONE", 0, 0, eid )
			local ex, ey = EntityGetTransform( enemy )
			local dx, dy = ex - x, ey - y
			local d = math.sqrt( dx * dx + dy * dy ) + 0.01
			local f = 260 * ( 1.0 - math.min( d, RADIUS ) / RADIUS ) + 60
			PhysicsApplyForce( enemy, dx / d * f, dy / d * f - 40 )
		end
	end

	if age > 16 then
		set_str( eid, "gh_state", "return" )
		set_num( eid, "gh_age", 0 )
	end

----------------------------------------------------------------------
-- 5) ВОЗВРАТ: вырывается из земли и летит в руку
----------------------------------------------------------------------
elseif state == "return" then

	if age == 1 then
		GamePlaySound( "data/audio/Desktop/projectiles.bank", "player_projectiles/swapper/swap", x, y )
		if vel ~= nil then
			ComponentSetValue2( vel, "gravity_y", 0 )
		end
		if ConvertMaterialOnAreaInstantly ~= nil then
			pcall( ConvertMaterialOnAreaInstantly, x, y, 10, "air" )
		end
	end

	local players = EntityGetWithTag( "player_unit" )
	local player = nil
	if players ~= nil then player = players[1] end

	if player == nil then
		EntityKill( eid )
		return
	end

	local px, py = EntityGetTransform( player )
	local dx, dy = px - x, py - y
	local d = math.sqrt( dx * dx + dy * dy ) + 0.01

	spin = spin + 0.75
	set_num( eid, "gh_spin", spin )
	rotate( spin )

	if vel ~= nil then
		ComponentSetValueVector2( vel, "mVelocity", dx / d * 760, dy / d * 760 )
	end

	if age % 4 == 0 then
		emit( "data/entities/particles/particle_explosion/explosion_flare_blue_small.xml", 0, 0 )
	end

	if d < 30 or age > 300 then
		GamePlaySound( "data/audio/Desktop/misc.bank", "misc/chest_dark_open", x, y )
		emit( "data/entities/particles/particle_explosion/explosion_flare_blue_small.xml", 0, 0 )
		EntityKill( eid )
		return
	end
end
