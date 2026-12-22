--!strict
-- Places the exported models (assets/models/*.py): meshes, invisible collision solids, lettering and trees.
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
	-- players collide with the coarse solids and the floor tiles instead of the detailed meshes
	p.CanCollide = false
	p.CanQuery = false
	return p
end

-- A solid for players: rectangles become one block, any other outline is cut into prisms.
local function collider(parent: Instance, c: any)
	local r = c.ring
	local h = c.y1 - c.y0
	if h <= 0.01 or #r < 3 then
		return
	end
	if #r == 4 then
		local ux, uz = r[2][1] - r[1][1], r[2][2] - r[1][2]
		local vx, vz = r[3][1] - r[2][1], r[3][2] - r[2][2]
		local wx, wz = r[4][1] - r[3][1], r[4][2] - r[3][2]
		local lu, lv = math.sqrt(ux * ux + uz * uz), math.sqrt(vx * vx + vz * vz)
		if lu > 0.01 and lv > 0.01 and math.abs(ux * vx + uz * vz) < 0.02 * lu * lv and math.abs(ux + wx) + math.abs(uz + wz) < 0.05 * lu + 0.05 then
			local p = Kit.block(parent, "concrete", lu, h, lv, (r[1][1] + r[3][1]) / 2, (c.y0 + c.y1) / 2, (r[1][2] + r[3][2]) / 2, math.deg(math.atan2(uz, ux)))
			ghost(p)
			p.CanCollide = true
			p.CanQuery = true
			return
		end
	end
	local before = #parent:GetChildren()
	Kit.volume(parent, "concrete", r, c.y0, c.y1)
	for i, p in parent:GetChildren() do
		if i > before and p:IsA("BasePart") then
			ghost(p)
			p.CanCollide = true
			p.CanQuery = true
		end
	end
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

-- Exact invisible floor of roads, pavements and lawns (tools/campus/floor_tiles.py). Collision shapes of the long ground meshes
-- themselves are too coarse: players would float above the road or sink into it.
function Models.floor(parent: Instance): number
	local old = parent:FindFirstChild("Floor")
	if old then
		old:Destroy()
	end
	local root = Kit.model(parent, "Floor")
	local n = 0
	for _, module in wb.FloorData:GetChildren() do
		local group = Kit.model(nil, module.Name)
		for row in string.gmatch(require(module) :: any, "%S+") do
			local t = string.split(row, ",")
			local function v(i: number): number
				return tonumber(t[i]) :: number
			end
			local right = Vector3.new(1, v(6) / 1000, 0).Unit
			local up = Vector3.new(0, v(7) / 1000, 1):Cross(right).Unit
			local p = Instance.new("Part")
			p.Name = "Floor"
			p.Size = Vector3.new(v(4) / 100, 0.4, v(5) / 100) * M
			p.CFrame = CFrame.fromMatrix(Vector3.new(v(1), v(2), v(3)) / 100 * M - up * 0.2 * M, right, up)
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

-- Builds the named models, or every model there is data for. Needs Studio (mesh parts, leaf textures).
function Models.build(parent: Instance, only: { [string]: boolean }?): { [string]: number }
	local count = { meshes = 0, colliders = 0, signs = 0, trees = 0 }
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
			if #d.colliders > 0 then
				local c = Kit.model(m, "Collision")
				for i, q in d.colliders do
					collider(c, q)
					if i % 60 == 0 then
						task.wait()
					end
				end
				count.colliders += #d.colliders
			end
			for _, s in d.signs do
				sign(m, s)
				count.signs += 1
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
