--!strict
-- Cars on request: one per player, put on free ground in front of them. The driver's own computer moves the car.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Shared = ReplicatedStorage:WaitForChild("Shared")
local Cars = require(Shared.Cars)
local CarPhysics = require(Shared.CarPhysics)
local M = 1 / 0.28

local remotes = Instance.new("Folder")
remotes.Name = "VehicleRemotes"
local spawnCar = Instance.new("RemoteFunction")
spawnCar.Name = "Spawn"
spawnCar.Parent = remotes
local signal = Instance.new("RemoteEvent")
signal.Name = "Signal"
signal.Parent = remotes
remotes.Parent = ReplicatedStorage

local folder = Instance.new("Folder")
folder.Name = "Cars"
folder.Parent = workspace

local owned: { [Player]: Model } = {}
local last: { [Player]: number } = {}
local fresh: { [Player]: number } = {} -- when they got a new car, until they sit in it
local rolling: { [Model]: { car: any, since: number } } = {}

-- A level spot of the car's size with nothing in the way, near `from`; tried in front first, then all around
local function spot(from: Vector3, look: Vector3, size: Vector3, skip: { Instance }): CFrame?
	local rays = RaycastParams.new()
	rays.FilterType = Enum.RaycastFilterType.Exclude
	rays.RespectCanCollide = true
	rays.FilterDescendantsInstances = skip
	local over = OverlapParams.new()
	over.FilterType = Enum.RaycastFilterType.Exclude
	over.RespectCanCollide = true
	over.FilterDescendantsInstances = skip
	local flat = Vector3.new(look.X, 0, look.Z)
	flat = if flat.Magnitude > 0.01 then flat.Unit else -Vector3.zAxis
	local base = CFrame.lookAlong(from, flat)
	for _, far in { 5, 7, 10, 14, 19 } do
		for _, turn in { 0, 25, -25, 50, -50, 80, -80, 120, -120, 180 } do
			local at = (base * CFrame.Angles(0, math.rad(turn), 0) * CFrame.new(0, 0, -far * M)).Position
			for _, spin in { 0, 90 } do
				local face = CFrame.lookAlong(at, flat) * CFrame.Angles(0, math.rad(spin), 0)
				local lowest, highest, normal = math.huge, -math.huge, Vector3.zero
				for _, c in { { 1, 1 }, { 1, -1 }, { -1, 1 }, { -1, -1 }, { 0, 0 } } do
					local p = (face * CFrame.new(c[1] * size.X * 0.45, 2.2 * M, c[2] * size.Z * 0.4)).Position
					local hit = workspace:Raycast(p, Vector3.new(0, -600, 0), rays)
					if not hit or hit.Normal.Y < 0.94 then
						lowest = -math.huge
						break
					end
					lowest, highest = math.min(lowest, hit.Position.Y), math.max(highest, hit.Position.Y)
					normal += hit.Normal
				end
				if highest - lowest > 0.45 * M then
					continue
				end
				local pose = CFrame.new(at.X, highest, at.Z) * face.Rotation
				local box = pose * CFrame.new(0, (0.55 + (size.Y / M - 0.55) / 2) * M, 0)
				if #workspace:GetPartBoundsInBox(box, Vector3.new(size.X + 1.6, size.Y - 0.55 * M, size.Z + 1.6), over) == 0 then
					return pose
				end
			end
		end
	end
	return nil
end

local function remove(player: Player)
	local old = owned[player]
	owned[player] = nil
	if old then
		rolling[old] = nil
		old:Destroy()
	end
end

local function sit(seat: Instance?, player: Player)
	local hum = player.Character and player.Character:FindFirstChildOfClass("Humanoid")
	if seat and (seat:IsA("Seat") or seat:IsA("VehicleSeat")) and hum and hum.Health > 0 and not seat.Occupant and not hum.SeatPart then
		seat:Sit(hum)
	end
end

local function free(model: Model): Seat?
	for _, s in model:GetChildren() do
		if s:IsA("Seat") and not s.Occupant then
			return s
		end
	end
	return nil
end

-- Avatars are taller than real people in a real car: whoever sits in one is made to fit under its roof, and gets their size back outside.
local function fitting(seat: any, room: number)
	local inside: { model: Model, scale: number }? = nil
	seat:GetPropertyChangedSignal("Occupant"):Connect(function()
		if inside then
			local was = inside
			inside = nil
			if was.model.Parent then
				was.model:ScaleTo(was.scale)
			end
		end
		local hum = seat.Occupant
		local who = hum and hum.Parent
		if not who or not who:IsA("Model") then
			return
		end
		task.wait(0.1)
		if seat.Occupant ~= hum then
			return
		end
		local top = 0
		for _, p in who:GetDescendants() do
			if p:IsA("BasePart") and p.Transparency < 1 then
				local half = p.Size / 2
				local up = seat.CFrame.UpVector
				local reach = math.abs(p.CFrame.RightVector:Dot(up)) * half.X + math.abs(p.CFrame.UpVector:Dot(up)) * half.Y + math.abs(p.CFrame.LookVector:Dot(up)) * half.Z
				top = math.max(top, (p.Position - seat.Position):Dot(up) + reach)
			end
		end
		local fit = math.clamp(room * M / math.max(top, 1), 0.55, 1)
		inside = { model = who, scale = who:GetScale() }
		who:ScaleTo(who:GetScale() * fit)
	end)
end

local function equip(model: Model)
	local root = model.PrimaryPart :: BasePart
	local seat = model:FindFirstChildOfClass("VehicleSeat") :: VehicleSeat
	local room = Cars.byId[model:GetAttribute("Car") :: string].room
	for _, s in model:GetChildren() do
		if s:IsA("Seat") or s:IsA("VehicleSeat") then
			fitting(s, room[if s.Name == "Driver" or s.Name == "Seat2" then 1 else 2])
		end
	end
	local doors = {}
	for _, d in { { "Drive", -1 }, { "Ride along", 1 } } do
		local a = Instance.new("Attachment")
		a.Position = Vector3.new((d[2] :: number) * root.Size.X * 0.5, 0.6, -root.Size.Z * 0.02)
		local p = Instance.new("ProximityPrompt")
		p.ActionText = d[1] :: string
		p.ObjectText = Cars.byId[model:GetAttribute("Car") :: string].name
		p.KeyboardKeyCode = Enum.KeyCode.E
		p.MaxActivationDistance = 9
		p.RequiresLineOfSight = false
		p.HoldDuration = 0
		p.Parent = a
		a.Parent = root
		doors[d[1] :: string] = p
	end
	doors["Drive"].Triggered:Connect(function(who)
		sit(seat, who)
	end)
	doors["Ride along"].Triggered:Connect(function(who)
		sit(free(model), who)
	end)
	local function seats()
		doors["Ride along"].Enabled = free(model) ~= nil
	end
	for _, s in model:GetChildren() do
		if s:IsA("Seat") then
			s:GetPropertyChangedSignal("Occupant"):Connect(seats)
		end
	end
	seat:GetPropertyChangedSignal("Occupant"):Connect(function()
		local who = seat.Occupant and Players:GetPlayerFromCharacter(seat.Occupant.Parent)
		doors["Drive"].Enabled = seat.Occupant == nil
		model:SetAttribute("Horn", false)
		if who then
			rolling[model] = nil
			root.Anchored = false
			root:SetNetworkOwner(who)
		elseif model.Parent then
			root.Anchored = false
			root:SetNetworkOwner(nil)
			rolling[model] = { car = CarPhysics.new(model), since = os.clock() }
		end
	end)
end

-- driverless cars brake; once they stand still they are fixed in place
RunService.PreSimulation:Connect(function(dt)
	for model, r in rolling do
		local root = model.PrimaryPart
		if not root or not model.Parent then
			rolling[model] = nil
			continue
		end
		r.car:step(dt, { throttle = 0, steer = 0, handbrake = false, parked = true })
		local age = os.clock() - r.since
		if age > 1.2 and root.AssemblyLinearVelocity.Magnitude < 0.6 and root.AssemblyAngularVelocity.Magnitude < 0.3 or age > 15 then
			root.Anchored = true
			rolling[model] = nil
		end
	end
end)

spawnCar.OnServerInvoke = function(player: Player, id: unknown, look: unknown): (boolean, string?)
	if typeof(id) ~= "string" or typeof(look) ~= "Vector3" or look ~= look then
		return false, nil
	end
	if id == "" then
		remove(player)
		return true, nil
	end
	local template = Cars.byId[id] and ReplicatedStorage:FindFirstChild("Vehicles") and ReplicatedStorage.Vehicles:FindFirstChild(id)
	local character = player.Character
	local body = character and character:FindFirstChild("HumanoidRootPart")
	local hum = character and character:FindFirstChildOfClass("Humanoid")
	if not template or not character or not body or not hum or hum.Health <= 0 then
		return false, "That car isn't available right now."
	end
	if os.clock() - (last[player] or 0) < 1.5 then
		return false, "One moment…"
	end
	last[player] = os.clock()
	if hum.SeatPart then
		hum.Sit = false
		task.wait(0.15)
	end
	local skip: { Instance } = { character }
	if owned[player] then
		table.insert(skip, owned[player])
	end
	local size = template:GetAttribute("Size") :: Vector3
	local pose = spot((body :: BasePart).Position, look, size * M, skip)
	if not pose then
		return false, "No room for a car here. Go to a more open spot."
	end
	remove(player)
	local car = template:Clone() :: Model
	car:SetAttribute("Owner", player.UserId)
	-- the model's pivot is on the ground between the axles
	car:PivotTo(pose + Vector3.new(0, 0.1, 0))
	equip(car)
	local body0 = car.PrimaryPart :: BasePart
	body0.Anchored = true -- until somebody drives it
	car.Parent = folder
	owned[player] = car
	fresh[player] = os.clock()
	return true, nil
end

-- lights and horn of the car somebody is driving
signal.OnServerEvent:Connect(function(player: Player, what: unknown, on: unknown)
	if what == "Arrived" then
		-- the new car exists on the player's computer: only now can its controls take over there
		if owned[player] and os.clock() - (fresh[player] or 0) < 15 then
			sit(owned[player]:FindFirstChildOfClass("VehicleSeat"), player)
		end
		fresh[player] = nil
		return
	end
	local hum = player.Character and player.Character:FindFirstChildOfClass("Humanoid")
	local seat = hum and hum.SeatPart
	local car = seat and seat:IsA("VehicleSeat") and seat.Parent
	if not car or not car:GetAttribute("Car") then
		return
	end
	if what == "Lights" then
		car:SetAttribute("Lights", not car:GetAttribute("Lights"))
	elseif what == "Horn" then
		car:SetAttribute("Horn", on == true)
	end
end)

Players.PlayerRemoving:Connect(function(player)
	remove(player)
	last[player], fresh[player] = nil, nil
end)
local function joined(player: Player)
	player.DevEnableMouseLock = false -- Shift is for running
end
Players.PlayerAdded:Connect(joined)
for _, p in Players:GetPlayers() do
	joined(p)
end
