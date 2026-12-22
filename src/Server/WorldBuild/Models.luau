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

-- Colours matched against Street View inside Roblox, where light and reflections differ from the export renderer.
-- Large façade glass uses SmoothPlastic: Glass mirrors the sun as white streaks on round and folded towers. Thin mullions
-- stay close to the colour of their glass, or they break up into dark dashes at a distance.
local TINT: { [string]: { [string]: { any } } } = {
	CBRT = { Stone = { 216, 210, 196 }, Inlay = { 138, 124, 110 }, Glass = { 112, 152, 162 }, CrownGlass = { 84, 142, 122 }, Metal = { 104, 144, 130 }, Rib = { 160, 178, 162 } },
	HalkA = { Gate = { 84, 116, 160 }, Office = { 92, 120, 156 }, Link = { 78, 106, 128 }, Dark = { 72, 88, 106 }, Pylon = { 78, 81, 84 } },
	HalkB = { Gate = { 84, 116, 160 }, Office = { 92, 120, 156 }, Link = { 78, 106, 128 }, Dark = { 72, 88, 106 }, Pylon = { 78, 81, 84 } },
	VakifA = { Glass = { 84, 110, 126 }, Smoke = { 74, 98, 112 }, Hall = { 112, 134, 148 }, Mullion = { 66, 86, 98 } },
	VakifB = { Glass = { 84, 110, 126 }, Smoke = { 74, 98, 112 }, Hall = { 112, 134, 148 }, Mullion = { 66, 86, 98 } },
	ZiraatA = { Dark = { 84, 92, 98 }, Louvre = { 112, 121, 128 }, Glass = { 134, 149, 163 }, Edge = { 84, 91, 96 }, Spandrel = { 112, 124, 134 }, Blade = { 132, 139, 145 } },
	ZiraatB = { Dark = { 84, 92, 98 }, Louvre = { 112, 121, 128 }, Glass = { 134, 149, 163 }, Edge = { 84, 91, 96 }, Spandrel = { 112, 124, 134 }, Blade = { 132, 139, 145 } },
	BlocksDEF = { Teal = { 98, 128, 136 }, Shadow = { 78, 104, 112 }, Link = { 96, 128, 144 }, Frame = { 54, 68, 74 } },
	BlocksMN = { Green = { 108, 146, 164 }, Glass = { 104, 140, 160 }, Slit = { 104, 122, 132 }, Trim = { 98, 108, 112 } },
	BlocksIJ = { Waist = { 122, 152, 162 }, Glass = { 104, 124, 138 }, Dark = { 78, 82, 84 } },
	BlocksKL = { Joint = { 86, 94, 98 } },
	BlocksBC = { Joint = { 88, 95, 99 } },
	-- mesh grass draws darker than terrain grass of the same colour
	Roads = { Grass = { 138, 172, 82 } },
	RoadFurniture = { HexA = { 186, 180, 162 }, HexB = { 172, 166, 148 }, HexC = { 196, 188, 168 } },
	GroundWest = { White = { 214, 213, 207 } },
	GroundSW1 = { White = { 214, 213, 207 } },
	GroundSW2 = { White = { 214, 213, 207 } },
}

local function grade(mat: any, model: string, key: string): (Color3, Enum.Material, number)
	local rgb = TINT[model] and TINT[model][key]
	local c = if rgb then Color3.fromRGB(rgb[1], rgb[2], rgb[3]) else Color3.fromRGB(mat.color[1], mat.color[2], mat.color[3])
	if mat.material == "Glass" and mat.transparency < 0.3 then
		return c, if rgb then Enum.Material.SmoothPlastic else Enum.Material.Glass, 0
	elseif mat.material == "Metal" and (key == "Louvre" or rgb) then
		return c, Enum.Material.SmoothPlastic, 0
	elseif mat.material == "LeafyGrass" then
		-- LeafyGrass renders as brown rock on meshes
		return Color3.new(math.min(c.R * 1.2, 1), math.min(c.G * 1.25, 1), math.min(c.B * 1.15, 1)), Enum.Material.Grass, 0
	elseif mat.material == "Limestone" and string.sub(key, 1, 3) ~= "Hex" then
		-- Limestone is blotchy on large pale faces; only the rough hexagon wall keeps it
		return c, Enum.Material.Concrete, mat.reflectance
	elseif mat.material == "Cobblestone" then
		-- Cobblestone draws metre-wide boulders; the drives are laid with small blocks, which Pavement shows
		return Color3.new(math.min(c.R * 1.25, 1), math.min(c.G * 1.25, 1), math.min(c.B * 1.25, 1)), Enum.Material.Pavement, 0
	elseif mat.material == "Pavement" then
		-- the Pavement texture is dark herringbone; the real slabs are plain light grey and the joints are modelled
		return c, Enum.Material.Concrete, mat.reflectance
	elseif mat.material == "Asphalt" then
		return Color3.new(math.min(c.R * 1.22, 1), math.min(c.G * 1.21, 1), math.min(c.B * 1.18, 1)), Enum.Material.Asphalt, 0
	end
	return c, (Enum.Material :: any)[mat.material], mat.reflectance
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
	p.Color, p.Material, p.Reflectance = grade(mat, model, o.key)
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
