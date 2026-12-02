-- Подрыв служебной сущности: урон по себе запускает ExplodeOnDamageComponent,
-- и движок делает настоящий взрыв с выгрызанием террейна (hole_enabled=1).
local eid = GetUpdatedEntityID()

if eid == nil or eid == 0 then return end

EntityInflictDamage( eid, 10, "DAMAGE_PHYSICS", "", "NONE", 0, 0, eid )
