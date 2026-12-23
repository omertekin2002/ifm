--!strict
-- A car on four springs. Each wheel feels for the ground with a ray, so seams and small steps between the invisible floor tiles don't
-- matter. Whoever owns the car's physics calls step() before every simulation step: the driver, or the server while it rolls to a stop.
local Cars = require(script.Parent.Cars)
local M = 1 / 0.28 -- studs per metre
local SAG = 0.13 * M -- how far a spring gives under the standing car
local REACH = 0.4 * M -- how far above the hub a wheel starts to feel for the ground
local NAMES = { "FL", "FR", "RL", "RR" }

local CarPhysics = {}
CarPhysics.__index = CarPhysics

export type Input = { throttle: number, steer: number, handbrake: boolean, parked: boolean? }

function CarPhysics.new(model: Model)
	local root = model.PrimaryPart :: BasePart
	local rays = RaycastParams.new()
	rays.FilterType = Enum.RaycastFilterType.Exclude
	rays.RespectCanCollide = true
	local hubs = {}
	for i, n in NAMES do
		hubs[i] = root:FindFirstChild("Hub" .. n) :: Attachment
	end
	return setmetatable({
		model = model, root = root, rays = rays, hubs = hubs, spec = Cars.byId[model:GetAttribute("Car") :: string],
		radius = (model:GetAttribute("Radius") :: number) * M, angle = 0, speed = 0, grounded = 0, slip = 0, braking = false, ignoreAt = 0,
	}, CarPhysics)
end

export type CarPhysics = typeof(CarPhysics.new(nil :: any))

-- People, in or near the car, are not ground
local function refresh(self: CarPhysics)
	local skip: { Instance } = { self.model }
	for _, p in game:GetService("Players"):GetPlayers() do
		if p.Character then
			table.insert(skip, p.Character)
		end
	end
	self.rays.FilterDescendantsInstances = skip
end

function CarPhysics.step(self: CarPhysics, dt: number, input: Input)
	local root, spec = self.root, self.spec
	dt = math.min(dt, 1 / 25)
	if os.clock() > self.ignoreAt then
		self.ignoreAt = os.clock() + 1
		refresh(self)
	end
	local cf, mass = root.CFrame, root.AssemblyMass
	local up, look = cf.UpVector, cf.LookVector
	local centre = root.AssemblyCenterOfMass
	local speed = root.AssemblyLinearVelocity:Dot(look)
	self.speed = speed
	local kmh = math.abs(speed) / M * 3.6

	-- wheels turn less the faster the car is
	local most = spec.steer * math.max(0.09, 1 / (1 + (kmh / 42) ^ 1.45))
	local want = input.steer * most
	local rate = (if math.abs(want) < math.abs(self.angle) then 170 else 95) * dt
	self.angle += math.clamp(want - self.angle, -rate, rate)

	local throttle = if input.parked then 0 else input.throttle
	local brake = 0
	local drive = 0
	if input.parked then
		brake = 0.7
	elseif math.abs(throttle) < 0.05 then
		brake = if kmh < 4 then 0.4 else 0.045
	elseif throttle * speed < 0 and kmh > 5 then
		brake = math.abs(throttle)
	elseif throttle > 0 then
		drive = throttle * spec.pull * math.clamp(1.02 - (kmh / spec.top) ^ 2, 0, 1)
	else
		drive = throttle * spec.pull * 0.7 * math.clamp(1 - kmh / 38, 0, 1)
	end
	self.braking = brake > 0.1 and not input.parked and math.abs(throttle) > 0.05

	local quarter = mass / 4
	local stand = quarter * workspace.Gravity
	local spring = stand / SAG
	local damp = 2 * 0.42 * math.sqrt(spring * quarter)
	local grounded, slipping = 0, 0
	for i, hub in self.hubs do
		local rear = i > 2
		local at = hub.WorldPosition
		local hit = workspace:Raycast(at + up * REACH, -up * (REACH + self.radius + SAG), self.rays)
		if not hit or hit.Normal.Y < 0.55 then
			continue
		end
		grounded += 1
		local gives = self.radius + SAG - (hit.Distance - REACH)
		local v = root:GetVelocityAtPosition(hit.Position)
		local load = spring * gives - damp * v:Dot(up)
		if gives > SAG * 2.6 then
			load += spring * 3 * (gives - SAG * 2.6)
		end
		load = math.clamp(load, 0, stand * 4)
		root:ApplyImpulseAtPosition(up * load * dt, hit.Position)

		local ahead = if rear then look else (CFrame.fromAxisAngle(up, -math.rad(self.angle)) * look)
		ahead = (ahead - hit.Normal * ahead:Dot(hit.Normal)).Unit
		local side = ahead:Cross(hit.Normal)
		local weight = math.min(load / stand, 1.6)
		local along, across = v:Dot(ahead), v:Dot(side)
		local limit = spec.grip * M * quarter * weight
		local push = 0
		if rear == spec.rear then
			push = drive * M * mass / 2
		end
		local hold = brake * spec.brake * M * quarter
		if input.handbrake and rear then
			hold = spec.brake * M * quarter
			limit *= 0.55
		end
		push -= math.sign(along) * math.min(hold, math.abs(along) * quarter * 0.8 / dt)
		local turn = -across * quarter * 0.75 / dt
		local total = math.sqrt(push * push + turn * turn)
		if total > limit then
			slipping = math.max(slipping, math.min(1, (total - limit) / limit) * math.min(1, math.abs(across) / 12))
			push *= limit / total
			turn *= limit / total
		end
		-- pushed near the height of the centre of mass: some lean, no rolling over
		local lift = (centre - hit.Position):Dot(up) * 0.72
		root:ApplyImpulseAtPosition((ahead * push + side * turn) * dt, hit.Position + up * lift)
	end
	self.grounded, self.slip = grounded, slipping
	if grounded == 0 then
		-- in the air: turn level, gently
		local w = root.AssemblyAngularVelocity
		root:ApplyAngularImpulse((up:Cross(Vector3.yAxis) * 8 - w * 0.6) * mass * 6 * dt)
	end
	local v = root.AssemblyLinearVelocity
	root:ApplyImpulse(-v * v.Magnitude * mass * 0.00012 * dt)
end

return CarPhysics
