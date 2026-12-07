-- Коса Жнеца: замах, расчленение, голос скелета.
-- API взят из Data/Ronin.rte/Devices/Weapons/Chainsaw/Chainsaw.lua (CCCP),
-- поэтому используются только те вызовы, которые точно есть в движке.
-- Файл-источник: tools/lua/Scythe.lua (build_mod.py копирует его в мод).

function Create(self)
	self.swingPhase = 0;          -- 0 — замах, 1 — удар
	self.voiceTimer = Timer();
	self.introPlayed = false;

	self.swingSound = CreateSoundContainer("Reaper Voice Smert", "VantaSkeleton.rte");
	self.harvestSound = CreateSoundContainer("Reaper Voice Dusha", "VantaSkeleton.rte");
	self.introSound = CreateSoundContainer("Reaper Voice Idu", "VantaSkeleton.rte");
	self.bellSound = CreateSoundContainer("Reaper Death Bell", "VantaSkeleton.rte");

	self.dismemberStrength = 220;
	self.length = ToMOSprite(self):GetSpriteWidth();
	self.origSharpLength = self.SharpLength;
end

local function ActorOf(self)
	local actor = MovableMan:GetMOFromID(self.RootID);
	if actor and IsAHuman(actor) then
		return ToAHuman(actor);
	end
	return nil;
end

function Update(self)
	local parent = ActorOf(self);

	if parent then
		if not self.introPlayed then
			self.introSound:Play(parent.Pos);
			self.introPlayed = true;
		end

		-- ИИ держит оружие "острым": бьёт в упор, а не целится издалека
		parent:GetController():SetState(Controller.AIM_SHARP, false);

		-- замах и удар
		if self:IsActivated() and self.Magazine and self.Magazine.RoundCount > 0 then
			self.swingPhase = math.min(self.swingPhase + 0.16, 1);
		else
			self.swingPhase = math.max(self.swingPhase - 0.10, 0);
		end
		local ang = -0.95 + 1.65 * self.swingPhase;
		self.InheritedRotAngleOffset = -ang;
		self.SharpLength = self.origSharpLength + 6 * self.swingPhase;

		-- голос: редкие реплики при взмахах
		if self:IsActivated() and self.voiceTimer:IsPastSimMS(2600) then
			if math.random(3) == 1 then
				self.swingSound:Play(self.Pos);
			end
			self.voiceTimer:Reset();
		end

		-- расчленение: если лезвие прошло по конечности — отрываем
		if self:IsActivated() and self.Magazine and self.Magazine.RoundCount ~= 0 then
			local reach = self.length * 0.85 * self.FlipFactor;
			local moCheck = SceneMan:CastMORay(self.Pos, Vector(reach, 0):RadRotate(self.RotAngle),
				self.ID, self.Team, rte.airID, true, 2);
			if moCheck ~= rte.NoMOID then
				local mo = MovableMan:GetMOFromID(moCheck);
				if mo and IsAttachable(mo) and ToAttachable(mo):IsAttached()
					and not (IsHeldDevice(mo) or IsThrownDevice(mo)) then
					mo = ToAttachable(mo);
					local jointPos = mo.Pos + Vector(mo.JointOffset.X * mo.FlipFactor, mo.JointOffset.Y):RadRotate(mo.RotAngle);
					if SceneMan:ShortestDistance(self.Pos, jointPos, SceneMan.SceneWrapsX):MagnitudeIsLessThan(8)
						and math.random(self.dismemberStrength) > mo.JointStrength then
						local owner = mo:GetParent();
						if owner then
							ToMOSRotating(owner):RemoveAttachable(mo.UniqueID, true, true);
							self.harvestSound:Play(mo.Pos);
						end
					end
				end
			end
		end
	else
		-- коса лежит на земле
		self.swingPhase = 0;
		self.InheritedRotAngleOffset = 0;
	end
end

function Destroy(self)
	if self.bellSound then
		self.bellSound:Play(self.Pos);
	end
end
