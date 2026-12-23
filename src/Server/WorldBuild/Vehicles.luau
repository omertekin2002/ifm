--!strict
-- Edit time: assembles the uploaded car models into ReplicatedStorage.Vehicles, ready to be cloned by the game.
local AssetService = game:GetService("AssetService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local wb = script.Parent
local M = 1 / 0.28
local Vehicles = {}

local function v3(a: { number }): Vector3
	return Vector3.new(a[1], a[2], a[3])
end

-- car frame: X forward, Y up, Z to the right. Parts look along their -Z.
local TURN = CFrame.lookAlong(Vector3.zero, Vector3.xAxis)

local function weld(a: BasePart, b: BasePart)
	local w = Instance.new("WeldConstraint")
	w.Part0, w.Part1 = a, b
	w.Parent = b
end

local function meshes(d: any, at: CFrame, model: Instance): { MeshPart }
	local out = {}
	for _, o in d.meshes do
		local mat = d.materials[o.key]
		-- id 0: not uploaded yet, a plain block stands in
		local p = if o.id == 0 then Instance.new("Part") :: any else AssetService:CreateMeshPartAsync(Content.fromAssetId(o.id), { CollisionFidelity = Enum.CollisionFidelity.Box, RenderFidelity = Enum.RenderFidelity.Automatic })
		local lo, hi = v3(o.min), v3(o.max)
		p.Name = o.key
		p.Size = (hi - lo) * M
		-- Roblox stores GLB meshes turned 180 degrees about Y
		p.CFrame = at * CFrame.new((lo + hi) / 2 * M) * CFrame.Angles(0, math.pi, 0)
		p.Color = Color3.fromRGB(mat.color[1], mat.color[2], mat.color[3])
		p.Material = (Enum.Material :: any)[mat.material]
		p.Reflectance = mat.reflectance
		p.Transparency = mat.transparency
		p.CastShadow = mat.shadow and mat.transparency < 0.3
		p.CanCollide, p.CanTouch, p.CanQuery, p.Massless, p.Anchored = false, false, false, true, false
		p.Parent = model
		table.insert(out, p)
	end
	return out
end

local function box(name: string, lo: Vector3, hi: Vector3, model: Instance): Part
	local p = Instance.new("Part")
	p.Name = name
	p.Size = Vector3.new(hi.Z - lo.Z, hi.Y - lo.Y, hi.X - lo.X) * M
	p.CFrame = CFrame.new((lo + hi) / 2 * M) * TURN
	p.Transparency = 1
	p.CastShadow, p.CanTouch, p.Anchored = false, false, false
	p.CustomPhysicalProperties = PhysicalProperties.new(0.7, 0, 0, 100, 100)
	p.Parent = model
	return p
end

function Vehicles.build(): number
	local folder = ReplicatedStorage:FindFirstChild("Vehicles") or Instance.new("Folder")
	folder.Name = "Vehicles"
	folder:ClearAllChildren()
	folder.Parent = ReplicatedStorage
	local count = 0
	for _, module in wb.VehicleData:GetChildren() do
		if string.match(module.Name, "Wheel$") then
			continue
		end
		local d = require(module) :: any
		local wheel = require(wb.VehicleData[module.Name .. "Wheel"]) :: any
		local lo, hi = Vector3.one * 1e9, Vector3.one * -1e9
		for _, o in d.meshes do
			lo, hi = lo:Min(v3(o.min)), hi:Max(v3(o.max))
		end
		local model = Instance.new("Model")
		model.Name = module.Name
		model:SetAttribute("Car", module.Name)
		model:SetAttribute("Radius", d.radius)
		local half = d.halfWidth
		model:SetAttribute("Size", Vector3.new(half * 2, hi.Y, hi.X - lo.X))
		-- the lower body bears the weight and hits things, the cabin only hits things
		local reach = math.min(hi.X, -lo.X) - 0.06
		local root = box("Body", Vector3.new(-reach, 0.3, -half + 0.03), Vector3.new(reach, 0.82, half - 0.03), model)
		for name, r in { Nose = { reach - 0.3, hi.X - 0.04, 0.32, 0.72 }, Tail = { lo.X + 0.04, -reach + 0.3, 0.34, 0.9 }, Cabin = { lo.X * 0.72, 0.75, 0.82, hi.Y - 0.05 } } do
			if r[2] - r[1] > 0.05 then
				local b = box(name, Vector3.new(r[1], r[3], -half * 0.8), Vector3.new(r[2], r[4], half * 0.8), model)
				b.Massless = true
				weld(root, b)
			end
		end
		for _, p in meshes(d, CFrame.identity, model) do
			weld(root, p)
		end
		for _, name in { "FL", "FR", "RL", "RR" } do
			local hub = Instance.new("Attachment")
			hub.Name = "Hub" .. name
			local at = v3(d.wheels[name]) * M
			hub.CFrame = root.CFrame:ToObjectSpace(CFrame.new(at) * TURN)
			hub.Parent = root
			local group = Instance.new("Model")
			group.Name = "Wheel" .. name
			-- the outer face of the wheel model looks along +Z, the car's right
			local facing = CFrame.new(at) * (if d.wheels[name][3] < 0 then CFrame.Angles(0, math.pi, 0) else CFrame.identity)
			local core = Instance.new("Part")
			core.Name = "Core"
			core.Size = Vector3.one * 0.4
			core.Transparency = 1
			core.CanCollide, core.CanTouch, core.CanQuery, core.Massless, core.CastShadow = false, false, false, true, false
			core.CFrame = CFrame.new(at) * TURN
			core.Parent = group
			for _, p in meshes(wheel, facing, group) do
				weld(core, p)
			end
			local joint = Instance.new("Motor6D")
			joint.Name = "Joint"
			joint.Part0, joint.Part1 = root, core
			joint.C0 = hub.CFrame
			joint.Parent = core
			group.Parent = model
		end
		for i, s in d.seats do
			local seat: any = Instance.new(if i == 1 then "VehicleSeat" else "Seat")
			seat.Name = if i == 1 then "Driver" else "Seat" .. i
			seat.Size = Vector3.new(1.4, 0.3, 1.4)
			seat.CFrame = CFrame.new(v3(s) * M) * TURN
			seat.Transparency = 1
			seat.CanCollide, seat.CanTouch, seat.CanQuery, seat.Massless, seat.CastShadow = false, false, false, true, false
			if i == 1 then
				seat.HeadsUpDisplay = false
				seat.MaxSpeed, seat.Torque, seat.TurnSpeed = 0, 0, 0
			end
			seat.Parent = model
			weld(root, seat)
		end
		for kind, list in { Head = d.headlights, Tail = d.taillights } do
			for _, l in list do
				local a = Instance.new("Attachment")
				a.Name = kind
				a.CFrame = root.CFrame:ToObjectSpace(CFrame.new(v3(l) * M) * TURN * (if kind == "Tail" then CFrame.Angles(0, math.pi, 0) else CFrame.Angles(math.rad(-5), 0, 0)))
				a.Parent = root
				if kind == "Head" then
					local s = Instance.new("SpotLight")
					s.Range, s.Angle, s.Brightness, s.Enabled = 60, 65, 3, false
					s.Color = Color3.fromRGB(235, 242, 255)
					s.Parent = a
				end
			end
		end
		model.PrimaryPart = root
		model.WorldPivot = TURN
		root.PivotOffset = root.CFrame:ToObjectSpace(TURN)
		model.Parent = folder
		count += 1
	end
	return count
end

return Vehicles
