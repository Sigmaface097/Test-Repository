-- Карточка заклинания. Файл дописывается в конец gun_actions.lua,
-- поэтому все глобалы (actions, ACTION_TYPE_*, add_projectile, c) уже есть.
table.insert( actions, {
	id          = "GRAVITY_HAMMER",
	name        = "Gravity Hammer",
	description = "A hammer forged in a collapsed star. Spins through the air, slams into the ground, drags every nearby enemy to the impact point, detonates, then returns to your hand.\n\nUnlimited uses, heavy mana cost.",
	sprite      = "mods/gravity_hammer/files/gfx/icon_gravity_hammer.png",
	type        = ACTION_TYPE_PROJECTILE,
	spawn_level      = "0,1,2,3,4,5,6",
	spawn_probability = "0.35,0.45,0.55,0.55,0.45,0.35,0.25",
	price       = 400,
	mana        = 60,
	related_projectiles = { "mods/gravity_hammer/files/hammer.xml" },
	action = function()
		add_projectile( "mods/gravity_hammer/files/hammer.xml" )
		c.fire_rate_wait = c.fire_rate_wait + 40
		c.screenshake    = c.screenshake + 1.5
		current_reload_time = current_reload_time + 60
	end,
} )
