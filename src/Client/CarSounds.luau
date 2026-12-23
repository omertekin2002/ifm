--!strict
-- Engine, tyres and horn of one car, heard from where the car is. Free sounds from the Creator Store.
local ENGINE, HORN = "rbxassetid://100103543982989", "rbxassetid://128046961007479"
local GEARS = { 0, 32, 58, 88, 124, 166, 400 } -- km/h where the automatic gearbox changes up

local CarSounds = {}
CarSounds.__index = CarSounds

local function sound(parent: Instance, id: string, loud: number, far: number): Sound
	local s = Instance.new("Sound")
	s.SoundId = id
	s.Looped = true
	s.Volume = loud
	s.RollOffMode = Enum.RollOffMode.InverseTapered
	s.RollOffMinDistance, s.RollOffMaxDistance = 12, far
	s.Parent = parent
	return s
end

function CarSounds.new(root: BasePart)
	local at = Instance.new("Attachment")
	at.Position = Vector3.new(0, 0.4, -root.Size.Z * 0.35)
	at.Parent = root
	local self = setmetatable({ at = at, engine = sound(at, ENGINE, 0, 260), horn = sound(at, HORN, 0.8, 450), on = 0, revs = 0.2, model = root.Parent :: Instance }, CarSounds)
	return self
end

function CarSounds.update(self: any, dt: number, running: boolean, kmh: number, throttle: number, _slip: number)
	self.on += ((if running then 1 else 0) - self.on) * math.min(1, dt * 4)
	if self.on > 0.02 and not self.engine.Playing then
		self.engine:Play()
	elseif self.on <= 0.02 and self.engine.Playing then
		self.engine:Stop()
	end
	local gear = 1
	while gear < #GEARS - 1 and kmh > GEARS[gear + 1] do
		gear += 1
	end
	local low = if gear == 1 then 0 else GEARS[gear] * 0.62
	local want = math.clamp((kmh - low) / (GEARS[gear + 1] - low), 0, 1)
	want = if kmh < 2 then 0.05 + throttle * 0.3 else 0.12 + want * 0.88
	self.revs += (want - self.revs) * math.min(1, dt * 7)
	self.engine.PlaybackSpeed = 0.85 + self.revs * 1.75
	self.engine.Volume = self.on * (0.22 + 0.33 * throttle + 0.2 * self.revs)
	local horn = self.model:GetAttribute("Horn") == true
	if horn ~= self.horn.Playing then
		if horn then
			self.horn:Play()
		else
			self.horn:Stop()
		end
	end
end

function CarSounds.destroy(self: any)
	self.at:Destroy()
end

return CarSounds
