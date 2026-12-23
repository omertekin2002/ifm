--!strict
-- Places the exported models (assets/models/*.py): meshes, lettering and trees, and the invisible floors and walls people meet.
local AssetService = game:GetService("AssetService")
local wb = script.Parent
local Kit = require(wb.Kit)
local Trees = require(wb.Trees)
local M = Kit.M

local Models = {}

local function v3(a: { number }): Vector3
	return Vector3.new(a[1], a[2], a[3])
end

local function ghost(p: BasePart)
	p.Transparency = 1
	p.CastShadow = false
	p.CanTouch = false
	p.Anchored = true
end

-- The far city keeps its shapes but casts no shadows: that is a third of the drawing work.
local FAR = { CityWest = true, CityEast = true, LandmarksFar = true, CityTrees = true }

local function meshPart(o: any, mat: any, model: string): MeshPart
	local p = AssetService:CreateMeshPartAsync(Content.fromAssetId(o.id), {
		CollisionFidelity = Enum.CollisionFidelity.Box,
		RenderFidelity = Enum.RenderFidelity.Automatic,
	})
	local lo, hi = v3(o.min), v3(o.max)
	p.Name = o.key
	p.Size = (hi - lo) * M
	-- Roblox stores GLB meshes turned 180 degrees about Y (glTF +X/+Z become -X/-Z)
	p.CFrame = CFrame.new((lo + hi) / 2 * M) * CFrame.Angles(0, math.pi, 0)
	p.Color = Color3.fromRGB(mat.color[1], mat.color[2], mat.color[3])
	p.Material = (Enum.Material :: any)[mat.material]
	p.Reflectance = mat.reflectance
	p.Transparency = mat.transparency
	p.CastShadow = mat.shadow and mat.transparency < 0.3 and not FAR[model]
	p.Anchored = true
	p.CanTouch = false
	-- players collide with FloorData and WallData instead: Roblox simplifies the shape of long meshes too much
	p.CanCollide = false
	p.CanQuery = false
	return p
end

local function sign(parent: Instance, s: any)
	local n = Vector3.new(s.normal[1], 0, s.normal[2])
	local p = Instance.new("Part")
	p.Name = "Sign"
	p.Size = Vector3.new(s.w * M, s.h * M, 0.05)
	-- the front face (-Z) looks outward
	p.CFrame = CFrame.lookAlong(v3(s.pos) * M, n)
	ghost(p)
	p.CanCollide = false
	p.CanQuery = false
	local g = Instance.new("SurfaceGui")
	g.Face = Enum.NormalId.Front
	g.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
	-- TextScaled never goes above 100 pixels, so the panel must not be higher than that per line
	local lines = select(2, string.gsub(s.text, "\n", "")) + 1
	g.PixelsPerStud = math.clamp(math.min(900 / (s.w * M), 100 * lines / (s.h * M)), 1, 50)
	g.LightInfluence = if s.glow then 0 else 0.8
	g.MaxDistance = 0
	local l = Instance.new("TextLabel")
	l.BackgroundTransparency = 1
	l.Size = UDim2.fromScale(1, 1)
	local ok, font = pcall(function()
		return (Enum.Font :: any)[s.font]
	end)
	l.Font = if ok then font else Enum.Font.GothamBold
	l.TextScaled = true
	l.TextColor3 = Color3.fromRGB(s.color[1], s.color[2], s.color[3])
	l.Text = s.text
	l.Parent = g
	g.Parent = p
	p.Parent = parent
end

local function lamp(parent: Instance, s: any)
	local p = Instance.new("Part")
	p.Name = "Lamp"
	p.Size = Vector3.new(0.05, 0.05, 0.05)
	p.Position = v3(s.pos) * M
	ghost(p)
	p.CanCollide = false
	p.CanQuery = false
	local l = Instance.new("PointLight")
	l.Range = s.reach * M
	l.Brightness = s.brightness
	l.Color = Color3.fromRGB(s.color[1], s.color[2], s.color[3])
	l.Parent = p
	p.Parent = parent
end

local function solid(parent: Instance, s: { number })
	local lo, hi = Vector3.new(s[1], s[3], s[5]), Vector3.new(s[2], s[4], s[6])
	local p = Instance.new("Part")
	p.Name = "Solid"
	p.Size = (hi - lo) * M
	p.Position = (lo + hi) / 2 * M
	ghost(p)
	p.Parent = parent
end

-- Runs `make` for every record of the generated modules in a folder: numbers separated by commas, records by spaces.
local function records(parent: Instance, name: string, folder: Instance, make: ((number) -> number) -> Part): number
	local old = parent:FindFirstChild(name)
	if old then
		old:Destroy()
	end
	local root = Kit.model(parent, name)
	local n = 0
	for _, module in folder:GetChildren() do
		local group = Kit.model(nil, module.Name)
		for row in string.gmatch(require(module) :: any, "%S+") do
			local t = string.split(row, ",")
			local p = make(function(i: number): number
				return tonumber(t[i]) :: number
			end)
			p.Name = name
			ghost(p)
			p.Parent = group
			n += 1
			if n % 1000 == 0 then
				group.Parent = root
				task.wait()
				group = Kit.model(nil, module.Name)
			end
		end
		group.Parent = root
	end
	return n
end

-- What people stand on and bump into, worked out from the drawn meshes by tools/campus/collision.mjs.
function Models.floor(parent: Instance): number
	return records(parent, "Floor", wb.FloorData, function(v)
		local right = Vector3.new(1, v(6) / 1000, 0).Unit
		local up = Vector3.new(0, v(7) / 1000, 1):Cross(right).Unit
		local p = Instance.new("Part")
		p.Size = Vector3.new(v(4) / 100, 0.4, v(5) / 100) * M
		p.CFrame = CFrame.fromMatrix(Vector3.new(v(1), v(2), v(3)) / 100 * M - up * 0.2 * M, right, up)
		return p
	end)
end

function Models.walls(parent: Instance): number
	return records(parent, "Wall", wb.WallData, function(v)
		local p = Instance.new("Part")
		p.Size = Vector3.new(v(3), v(6) - v(5), v(4)) / 100 * M
		local along = Vector3.new(v(7), 0, v(8)).Unit
		p.CFrame = CFrame.fromMatrix(Vector3.new(v(1), (v(5) + v(6)) / 2, v(2)) / 100 * M, along, Vector3.yAxis)
		return p
	end)
end

-- Builds the named models, or every model there is data for. Needs Studio (mesh parts, leaf textures).
function Models.build(parent: Instance, only: { [string]: boolean }?): { [string]: number }
	local count = { meshes = 0, signs = 0, trees = 0 }
	local queue, failed, running = {}, {}, 0
	local wantsTrees = false
	for _, module in wb.ModelData:GetChildren() do
		if module:IsA("ModuleScript") and (not only or only[module.Name]) then
			local d = require(module) :: any
			local old = parent:FindFirstChild(module.Name)
			if old then
				old:Destroy()
			end
			local m = Kit.model(parent, module.Name)
			for _, o in d.meshes do
				table.insert(queue, { o = o, mat = d.materials[o.key], m = m, name = module.Name })
			end
			for _, s in d.signs do
				sign(m, s)
				count.signs += 1
			end
			for _, s in d.solids or {} do
				solid(m, s)
			end
			for _, s in d.lights or {} do
				lamp(m, s)
			end
			if #d.trees > 0 then
				if not wantsTrees then
					Trees.load()
					wantsTrees = true
				end
				local t = Kit.model(m, "Trees")
				for i, q in d.trees do
					Trees.place(t, q[1], q[2], q[3], q[4], q[5])
					if i % 60 == 0 then
						task.wait()
					end
				end
				count.trees += #d.trees
			end
		end
	end
	for _, q in queue do
		while running >= 8 do
			task.wait()
		end
		running += 1
		task.spawn(function()
			local ok, r = pcall(meshPart, q.o, q.mat, q.name)
			if ok then
				(r :: MeshPart).Parent = q.m
				count.meshes += 1
			else
				table.insert(failed, q.name .. "/" .. q.o.key .. ": " .. tostring(r))
			end
			running -= 1
		end)
	end
	while running > 0 do
		task.wait()
	end
	assert(#failed == 0, #failed .. " meshes failed: " .. table.concat(failed, "; ", 1, math.min(#failed, 5)))
	return count
end

return Models
