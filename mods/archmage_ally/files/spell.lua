-- Карточка заклинания призыва архимага.
table.insert( actions, {
	id          = "ARCHMAGE_ALLY",
	name        = "Summon Archmage",
	description = "Binds an ancient battle-mage to your side. He floats after you, hurls homing arcane bolts at anything hostile, shatters crowds with frost novas, blinks away from danger and mends your wounds.\n\nOnly one archmage can serve you at a time.",
	sprite      = "mods/archmage_ally/files/gfx/icon_archmage.png",
	type        = ACTION_TYPE_PROJECTILE,
	spawn_level      = "0,1,2,3,4,5,6",
	spawn_probability = "0.25,0.3,0.35,0.35,0.3,0.25,0.2",
	price       = 600,
	mana        = 90,
	related_projectiles = { "mods/archmage_ally/files/archmage.xml" },
	action = function()
		local players = EntityGetWithTag( "player_unit" )
		if players == nil or #players == 0 then return end

		local pid = players[1]
		local px, py = EntityGetTransform( pid )

		-- старый архимаг растворяется, если призвать нового
		for _, old in ipairs( EntityGetWithTag( "archmage_ally" ) or {} ) do
			local ox, oy = EntityGetTransform( old )
			EntityLoad( "data/entities/particles/particle_explosion/explosion_flare_blue_small.xml", ox, oy )
			EntityKill( old )
		end

		EntityLoad( "mods/archmage_ally/files/archmage.xml", px - 40, py - 24 )

		GamePlaySound( "data/audio/Desktop/misc.bank", "misc/beam_from_sky_hit", px, py )
		GameScreenshake( 6 )

		c.fire_rate_wait = c.fire_rate_wait + 120
		c.screenshake    = c.screenshake + 2.0
		current_reload_time = current_reload_time + 120
	end,
} )
