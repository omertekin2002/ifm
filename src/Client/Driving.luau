--!strict
-- The car somebody drives here is moved by this computer; the wheels, lamps and engine sound of every car are drawn by each computer itself.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Shared = ReplicatedStorage:WaitForChild("Shared")
local CarPhysics = require(Shared.CarPhysics)
local CarSounds = require(script.Parent.CarSounds)
local Controls = require(script.Parent.Controls)
local player = Players.LocalPlayer
local M = 1 / 0.28

local Driving = { car = nil :: any, seat = nil :: VehicleSeat?, kmh = 0, changed = Instance.new("BindableEvent") }
type Wheel = { joint: Motor6D, hub: Attachment, front: boolean, spin: number, drop: number, left: boolean }
type View = { root: BasePart, wheels: { Wheel }, tail: { BasePart }, lamps: { SpotLight }, radius: number, last: number, steer: number, brake: number, sound: any, rays: RaycastParams }
local views: { [Model]: View } = {}

local function view(model: Model)
	if not model:IsA("Model") or views[model] then
		return
	end
	local root = model.PrimaryPart or model:WaitForChild("Body", 10) :: BasePart
	if not root then
		return
	end
	local wheels, tail, lamps = {}, {}, {}
	for _, n in { "FL", "FR", "RL", "RR" } do
		local core = model:WaitForChild("Wheel" .. n, 10) and (model :: any)["Wheel" .. n]:WaitForChild("Core", 10)
		if core then
			table.insert(wheels, { joint = core:WaitForChild("Joint"), hub = root:WaitForChild("Hub" .. n), front = n:sub(1, 1) == "F", left = n:sub(2, 2) == "L", spin = 0, drop = 0 } :: any)
		end
	end
	for _, d in model:GetDescendants() do
		if d.Name == "TailGlow" and d:IsA("BasePart") then
			table.insert(tail, d)
		elseif d:IsA("SpotLight") then
			table.insert(lamps, d)
		end
	end
	local rays = RaycastParams.new()
	rays.FilterType = Enum.RaycastFilterType.Exclude
	rays.RespectCanCollide = true
	rays.FilterDescendantsInstances = { model }
	views[model] = { root = root, wheels = wheels, tail = tail, lamps = lamps, radius = (model:GetAttribute("Radius") :: number) * M, last = 0, steer = 0, brake = 0, sound = CarSounds.new(root), rays = rays }
end

-- Follows the humanoid's seat. (Humanoid.Seated can fire before a new car has arrived here.)
local function character(c: Model)
	local hum = c:WaitForChild("Humanoid") :: Humanoid
	local root = c:WaitForChild("HumanoidRootPart") :: BasePart
	local from: { car: Model, side: number }? = nil
	local function leave(f: { car: Model, side: number })
		-- out through the door rather than through the roof
		local body = f.car.PrimaryPart
		if not body or hum.Health <= 0 then
			return
		end
		for _, s in { f.side, -f.side } do
			local over = OverlapParams.new()
			over.RespectCanCollide = true
			over.FilterDescendantsInstances = { c }
			local at = body.CFrame * CFrame.new(s * (body.Size.X / 2 + 2.6), 2.2, 0)
			if #workspace:GetPartBoundsInBox(at, Vector3.new(2, 3.4, 2), over) == 0 then
				root.CFrame = CFrame.lookAlong(at.Position, body.CFrame.LookVector)
				root.AssemblyLinearVelocity = body.AssemblyLinearVelocity * 0.3
				return
			end
		end
	end
	local function update()
		local seat = hum.SeatPart
		local model = seat and seat.Parent
		local isCar = seat ~= nil and model ~= nil and model:GetAttribute("Car") ~= nil and (model :: Model).PrimaryPart ~= nil
		if seat and seat:IsA("VehicleSeat") and isCar then
			if not Driving.car or Driving.car.model ~= model then
				Driving.car, Driving.seat = CarPhysics.new(model :: Model), seat
			end
		else
			Driving.car, Driving.seat = nil, nil
		end
		Controls.car.Enabled = Driving.car ~= nil
		Controls.foot.Enabled = seat == nil
		if seat and isCar then
			local x = ((model :: Model).PrimaryPart :: BasePart).CFrame:PointToObjectSpace(seat.Position).X
			from = { car = model :: Model, side = if x < 0 then -1 else 1 }
		elseif not seat and from then
			local f = from
			from = nil
			leave(f)
		end
		Driving.changed:Fire()
	end
	hum:GetPropertyChangedSignal("SeatPart"):Connect(function()
		task.defer(update)
	end)
	update()
end

local function draw(model: Model, v: View, dt: number, cam: Vector3)
	local root = v.root
	local cf = root.CFrame
	local far = (cf.Position - cam).Magnitude
	local speed = root.AssemblyLinearVelocity:Dot(cf.LookVector)
	local mine = Driving.car and Driving.car.model == model
	local slows = (v.last - speed * math.sign(speed)) / math.max(dt, 1e-3)
	v.last = math.abs(speed)
	v.brake += ((if (if mine then Driving.car.braking else slows > 14 and v.last > 2) then 1 else 0) - v.brake) * math.min(1, dt * 10)
	local lit = model:GetAttribute("Lights") == true
	for _, t in v.tail do
		t.Material = if v.brake > 0.5 or lit then Enum.Material.Neon else Enum.Material.SmoothPlastic
		t.Color = if v.brake > 0.5 then Color3.fromRGB(255, 36, 24) else Color3.fromRGB(150, 14, 12)
	end
	for _, l in v.lamps do
		l.Enabled = lit
	end
	local occupied = model:FindFirstChildOfClass("VehicleSeat")
	v.sound:update(dt, occupied ~= nil and occupied.Occupant ~= nil, math.abs(speed) / M * 3.6, if mine then math.abs(Driving.seat and Driving.seat.ThrottleFloat or 0) else math.clamp(-slows / 12, 0, 1), if mine then Driving.car.slip else 0)
	if far > 900 then
		return
	end
	local turn = if mine then Driving.car.angle else 0
	if not mine and math.abs(speed) > 3 then
		-- others: the angle that fits the curve they drive
		turn = math.clamp(-math.deg(math.atan(root.AssemblyAngularVelocity:Dot(cf.UpVector) * 2.7 * M / speed)), -34, 34)
	end
	v.steer += (turn - v.steer) * math.min(1, dt * 14)
	for _, w in v.wheels do
		local at = w.hub.WorldPosition
		local drop = 0
		if far < 250 then
			local hit = workspace:Raycast(at + cf.UpVector * 0.4 * M, -cf.UpVector * (0.4 * M + v.radius + 0.13 * M), v.rays)
			drop = if hit then math.clamp(hit.Distance - 0.4 * M - v.radius, -0.11 * M, 0.1 * M) else 0.1 * M
		end
		w.drop += (drop - w.drop) * math.min(1, dt * 22)
		w.spin = (w.spin + speed / v.radius * dt) % (2 * math.pi)
		w.joint.Transform = CFrame.new(0, -w.drop, 0) * CFrame.Angles(0, if w.front then -math.rad(v.steer) else 0, 0) * CFrame.Angles(-w.spin, 0, 0)
	end
end

function Driving.start()
	local folder = workspace:WaitForChild("Cars")
	folder.ChildAdded:Connect(view)
	folder.ChildRemoved:Connect(function(m)
		local v = views[m :: Model]
		if v then
			v.sound:destroy()
			views[m :: Model] = nil
		end
	end)
	for _, m in folder:GetChildren() do
		task.spawn(view, m)
	end
	player.CharacterAdded:Connect(character)
	if player.Character then
		task.spawn(character, player.Character)
	end
	local remotes = ReplicatedStorage:WaitForChild("VehicleRemotes")
	local signal = remotes:WaitForChild("Signal") :: RemoteEvent
	folder.ChildAdded:Connect(function(m)
		if m:GetAttribute("Owner") == player.UserId and m:WaitForChild("Driver", 10) and m:WaitForChild("Body", 10) then
			task.wait(0.1)
			signal:FireServer("Arrived")
		end
	end)
	Controls.lights.Pressed:Connect(function()
		signal:FireServer("Lights")
	end)
	Controls.horn.StateChanged:Connect(function(on)
		if Driving.car then
			signal:FireServer("Horn", on)
		end
	end)
	Controls.reset.Pressed:Connect(function()
		local car = Driving.car
		if car then
			local cf = car.root.CFrame
			local look = Vector3.new(cf.LookVector.X, 0, cf.LookVector.Z)
			car.root.CFrame = CFrame.lookAlong(cf.Position + Vector3.new(0, 4, 0), if look.Magnitude > 0.05 then look else Vector3.xAxis)
			car.root.AssemblyLinearVelocity, car.root.AssemblyAngularVelocity = Vector3.zero, Vector3.zero
		end
	end)
	RunService.PreSimulation:Connect(function(dt)
		local car, seat = Driving.car, Driving.seat
		if car and seat and car.root.Parent and not car.root.Anchored then
			car:step(dt, { throttle = seat.ThrottleFloat, steer = seat.SteerFloat, handbrake = Controls.handbrake:GetState() })
			Driving.kmh = math.abs(car.speed) / M * 3.6
		end
		local cam = workspace.CurrentCamera
		for model, v in views do
			if v.root.Parent and cam then
				draw(model, v, dt, cam.CFrame.Position)
			end
		end
	end)
end

return Driving
