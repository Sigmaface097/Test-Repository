-- Gravity Hammer / Гравитационный молот
-- Состояния: fly -> slam -> pull -> blast -> return
-- Состояние хранится в VariableStorageComponent самого молота,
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
-- притяжение: та же схема, что у ванильных гравитационных полей —
-- PhysicsApplyForceOnArea с колбэком, сила пропорциональна массе тела
----------------------------------------------------------------------
GH_CX, GH_CY, GH_R, GH_STR = 0, 0, 0, 0

function gravity_hammer_pull_force( body_id, body_mass, body_x, body_y, body_vel_x, body_vel_y, body_vel_angular )
	local dx, dy = GH_CX - body_x, GH_CY - body_y
	local d = math.sqrt( dx * dx + dy * dy )
	if d < 60 or d > GH_R then
		return body_x, body_y, 0, 0, 0
	end

	local falloff = 1.0 - d / GH_R
	local f = GH_STR * falloff

	-- к центру + подъём, чтобы туши не просто ползли, а взлетали в воронку
	local fx = dx / d * f
	local fy = dy / d * f - f * 0.35

	return body_x, body_y, fx * 0.11 * body_mass, fy * 0.11 * body_mass, 0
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

	-- молот застрял / коснулся земли: позиция не меняется 2 кадра подряд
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
-- 2) УДАР: настоящий кратер от взрыва движка + молот проседает в него
----------------------------------------------------------------------
elseif state == "slam" then

	if vel ~= nil then ComponentSetValueVector2( vel, "mVelocity", 0, 0 ) end

	if age == 1 then
		rotate( spin )
		GamePlaySound( "data/audio/Desktop/misc.bank", "misc/temple_collapse", x, y )
		GameScreenshake( 16 )

		-- вмятина: движковый взрыв с hole_enabled, без урона
		EntityLoad( "mods/gravity_hammer/files/blast_small.xml", x, y + 6 )

		emit( "data/entities/particles/dust_explosion.xml", 0, 0 )
		emit( "data/entities/particles/particle_explosion/explosion_flare_medium.xml", 0, 0 )
		emit( "data/entities/particles/particle_explosion/explosion_flare_blue.xml", 0, 0 )
		for i = 1, 5 do
			emit( "data/entities/particles/particle_explosion/base_spark_trail.xml",
				math.random( -22, 22 ), math.random( -16, 6 ) )
		end
	end

	-- проседание в выбитую воронку (грунт уже выгрызен взрывом)
	if age >= 2 and age <= 16 then
		local sink = 1.15
		EntitySetTransform( eid, x, y + sink, spin, 1, 1 )
	end

	if age == 14 then
		emit( "data/entities/particles/particle_explosion/dust_cloud_gray.xml", 0, -4 )
	end

	if age > 22 then
		set_str( eid, "gh_state", "pull" )
		set_num( eid, "gh_age", 0 )
	end

----------------------------------------------------------------------
-- 3) ПРИТЯЖЕНИЕ: воронка, врагов реально тащит к точке удара
----------------------------------------------------------------------
elseif state == "pull" then

	local RADIUS = 330
	local power  = 1.0

	if age > 46 then power = 1.0 + ( age - 46 ) * 0.07 end          -- разгон к взрыву

	-- 1) физические тела (основной канал, как в ванильных гравиполях)
	GH_CX, GH_CY, GH_R = x, y, RADIUS
	GH_STR = 700 * power
	PhysicsApplyForceOnArea( gravity_hammer_pull_force, eid, x - RADIUS, y - RADIUS, x + RADIUS, y + RADIUS )

	-- 2) второй канал: ведём скорость к «орбите» вокруг молота —
	--    так тварей не проносит мимо, они закручиваются и висят в воронке
	for _, enemy in ipairs( EntityGetInRadiusWithTag( x, y, RADIUS, "enemy" ) or {} ) do
		local ex, ey = EntityGetTransform( enemy )
		local dx, dy = x - ex, y - ey
		local d = math.sqrt( dx * dx + dy * dy )
		if d > 8 and d < RADIUS then
			local tx, ty = dx / d, dy / d                      -- единичный вектор к молоту
			local falloff = 1.0 - d / RADIUS
			local radial  = math.min( 300, d * 2.4 ) * power    -- скорость сближения
			local swirl   = 55 * falloff                        -- закручивание по орбите

			local evel = EntityGetComponent( enemy, "VelocityComponent" )
			if evel ~= nil then
				for _, comp in ipairs( evel ) do
					local evx, evy = ComponentGetValueVector2( comp, "mVelocity" )
					local vr = evx * tx + evy * ty                  -- радиальная составляющая
					local tvx, tvy = evx - vr * tx, evy - vr * ty   -- тангенциальная
					ComponentSetValueVector2( comp, "mVelocity",
						tvx * 0.86 + tx * radial - ty * swirl,
						tvy * 0.86 + ty * radial + tx * swirl - 26 * falloff )
				end
			end
		end
	end

	-- визуал воронки: искры по спирали и вспышки
	if age % 2 == 0 then
		local a = ( age * 0.55 ) % ( math.pi * 2 ) + math.random() * 0.6
		local r = 40 + math.random() * 230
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

	-- свет пульсирует и разгорается
	local lights = EntityGetComponent( eid, "LightComponent" )
	if lights ~= nil then
		local lr = 170 + math.sin( age * 0.35 ) * 70 + ( age > 46 and ( age - 46 ) * 8 or 0 )
		ComponentSetValue2( lights[1], "radius", lr )
	end

	if age > 66 then
		set_str( eid, "gh_state", "blast" )
		set_num( eid, "gh_age", 0 )
	end

----------------------------------------------------------------------
-- 4) ВЗРЫВ: движковый взрыв с кратером + урон и отброс врагам
----------------------------------------------------------------------
elseif state == "blast" then

	local RADIUS = 210

	if age == 1 then
		GamePlaySound( "data/audio/Desktop/explosion.bank", "explosions/magic_rocket_big", x, y )
		GameScreenshake( 40 )

		-- настоящий взрыв: кратер 68 px, обломки, искры (урон берём на себя)
		EntityLoad( "mods/gravity_hammer/files/blast_big.xml", x, y )

		emit( "data/entities/particles/particle_explosion/explosion_flare.xml", 0, -6 )
		emit( "data/entities/particles/particle_explosion/explosion_flare_blue.xml", 0, -6 )
		emit( "data/entities/particles/particle_explosion/explosion_smoke_gunpowder.xml", 0, -8 )
		emit( "data/entities/particles/image_emitters/image_explosion.xml", 0, -6 )
		for i = 1, 8 do
			emit( "data/entities/particles/particle_explosion/base_spark_trail.xml",
				math.random( -46, 46 ), math.random( -40, 14 ) )
		end

		for _, enemy in ipairs( EntityGetInRadiusWithTag( x, y, RADIUS, "enemy" ) or {} ) do
			EntityInflictDamage( enemy, 2.6, "DAMAGE_PROJECTILE", "", "NONE", 0, 0, eid )
			local ex, ey = EntityGetTransform( enemy )
			local dx, dy = ex - x, ey - y
			local d = math.sqrt( dx * dx + dy * dy ) + 0.01
			local f = 300 * ( 1.0 - math.min( d, RADIUS ) / RADIUS ) + 70
			PhysicsApplyForce( enemy, dx / d * f, dy / d * f - 45 )
		end
	end

	if age > 18 then
		set_str( eid, "gh_state", "return" )
		set_num( eid, "gh_age", 0 )
	end

----------------------------------------------------------------------
-- 5) ВОЗВРАТ: вырывается из воронки и летит в руку
----------------------------------------------------------------------
elseif state == "return" then

	if age == 1 then
		GamePlaySound( "data/audio/Desktop/projectiles.bank", "player_projectiles/swapper/swap", x, y )
		if vel ~= nil then
			ComponentSetValue2( vel, "gravity_y", 0 )
		end
		emit( "data/entities/particles/particle_explosion/dust_cloud_gray.xml", 0, 0 )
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
