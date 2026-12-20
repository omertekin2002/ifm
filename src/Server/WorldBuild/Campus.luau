--!strict
-- Edit-time builder for the Istanbul Finance Center campus.
--
-- Run it from Studio (command bar or MCP execute_luau) in Edit mode:
--   local wb = game.ServerScriptService.Server.WorldBuild
--   require(wb.Campus:Clone()).build(require(wb.CampusData:Clone()))
-- Cloning the modules sidesteps the require cache after Rojo syncs new source.
--
-- Layout data is in metres in the campus frame (see CampusData.luau). One stud is 0.28 m.
-- The builder replaces Workspace.IFC (except Workspace.IFC.Towers, which holds the imported
-- hero meshes) and leaves everything else in the place alone.

local Campus = {}

local M = 1 / 0.28 -- studs per metre

type Ring = { { number } }

local PALETTE = {
	grass = { Enum.Material.Grass, Color3.fromRGB(92, 118, 60) },
	lawn = { Enum.Material.Grass, Color3.fromRGB(104, 132, 66) },
	plaza = { Enum.Material.Pavement, Color3.fromRGB(196, 188, 172) },
	asphalt = { Enum.Material.Asphalt, Color3.fromRGB(56, 57, 60) },
	officeGlass = { Enum.Material.Glass, Color3.fromRGB(58, 76, 92) },
	lobbyGlass = { Enum.Material.Glass, Color3.fromRGB(44, 56, 66) },
	stone = { Enum.Material.Limestone, Color3.fromRGB(214, 203, 182) },
	stoneDark = { Enum.Material.Limestone, Color3.fromRGB(186, 174, 152) },
	roof = { Enum.Material.Concrete, Color3.fromRGB(150, 148, 142) },
	trunk = { Enum.Material.Wood, Color3.fromRGB(96, 74, 52) },
	leaves = { Enum.Material.LeafyGrass, Color3.fromRGB(74, 108, 52) },
	water = { Enum.Material.Glass, Color3.fromRGB(62, 110, 132) },
	planter = { Enum.Material.Concrete, Color3.fromRGB(170, 162, 148) },
}

local function style(p: BasePart, key: string)
	local s = PALETTE[key]
	p.Material = s[1]
	p.Color = s[2]
end

local function newPart(parent: Instance, key: string, size: Vector3, cf: CFrame, shape: Enum.PartType?): Part
	local p = Instance.new("Part")
	p.Anchored = true
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	if shape then
		p.Shape = shape
	end
	p.Size = size
	p.CFrame = cf
	style(p, key)
	p.Parent = parent
	return p
end

local function v3(xm: number, ym: number, zm: number): Vector3
	return Vector3.new(xm * M, ym * M, zm * M)
end

-- Wedge-pair triangle, extruded vertically from y0 to y0 + h (metres). a, b, c are {x, z} in metres.
local function triPrism(parent: Instance, key: string, a: { number }, b: { number }, c: { number }, y0: number, h: number)
	local A = v3(a[1], y0, a[2])
	local B = v3(b[1], y0, b[2])
	local C = v3(c[1], y0, c[2])
	local ab, ac, bc = B - A, C - A, C - B
	local abd, acd, bcd = ab:Dot(ab), ac:Dot(ac), bc:Dot(bc)
	if abd > acd and abd > bcd then
		C, A = A, C
	elseif acd > bcd and acd > abd then
		A, B = B, A
	end
	ab, ac, bc = B - A, C - A, C - B
	local right = ac:Cross(ab)
	if right.Magnitude < 1e-6 then
		return
	end
	right = right.Unit
	local up = bc:Cross(right).Unit
	local back = bc.Unit
	local height = math.abs(ab:Dot(up))
	local lift = Vector3.new(0, h * M / 2, 0)
	local t = h * M
	local w1 = Instance.new("WedgePart")
	w1.Anchored = true
	w1.Size = Vector3.new(t, height, math.abs(ab:Dot(back)))
	w1.CFrame = CFrame.fromMatrix((A + B) / 2 + lift, right, up, back)
	style(w1, key)
	w1.Parent = parent
	local w2 = Instance.new("WedgePart")
	w2.Anchored = true
	w2.Size = Vector3.new(t, height, math.abs(ac:Dot(back)))
	w2.CFrame = CFrame.fromMatrix((A + C) / 2 + lift, -right, up, -back)
	style(w2, key)
	w2.Parent = parent
end

-- Ear-clipping triangulation of a simple polygon given as {x, z} points (any winding).
local function triangulate(ring: Ring): { { { number } } }
	local pts = table.clone(ring)
	local n = #pts
	local area = 0
	for i = 1, n do
		local p, q = pts[i], pts[i % n + 1]
		area += p[1] * q[2] - q[1] * p[2]
	end
	local sign = if area > 0 then 1 else -1
	local idx = {}
	for i = 1, n do
		idx[i] = i
	end
	local tris = {}
	local function cross(o, a, b)
		return (a[1] - o[1]) * (b[2] - o[2]) - (a[2] - o[2]) * (b[1] - o[1])
	end
	local guard = 0
	while #idx > 3 and guard < 10000 do
		guard += 1
		local found = false
		for k = 1, #idx do
			local i0, i1, i2 = idx[(k - 2) % #idx + 1], idx[k], idx[k % #idx + 1]
			local a, b, c = pts[i0], pts[i1], pts[i2]
			if cross(a, b, c) * sign > 1e-9 then
				local inside = false
				for _, j in idx do
					if j ~= i0 and j ~= i1 and j ~= i2 then
						local p = pts[j]
						local d1, d2, d3 = cross(a, b, p) * sign, cross(b, c, p) * sign, cross(c, a, p) * sign
						if d1 >= 0 and d2 >= 0 and d3 >= 0 then
							inside = true
							break
						end
					end
				end
				if not inside then
					table.insert(tris, { a, b, c })
					table.remove(idx, k)
					found = true
					break
				end
			end
		end
		if not found then
			break
		end
	end
	if #idx == 3 then
		table.insert(tris, { pts[idx[1]], pts[idx[2]], pts[idx[3]] })
	end
	return tris
end

local function polyPrism(parent: Instance, key: string, ring: Ring, y0: number, h: number)
	for _, t in triangulate(ring) do
		triPrism(parent, key, t[1], t[2], t[3], y0, h)
	end
end

-- Box along an edge: centred on the edge line, offset outward by `out` metres.
local function edgeBox(parent: Instance, key: string, p: { number }, q: { number }, y0: number, h: number, depth: number, out: number, len: number?, at: number?)
	local dx, dz = q[1] - p[1], q[2] - p[2]
	local L = math.sqrt(dx * dx + dz * dz)
	if L < 0.01 then
		return
	end
	local ux, uz = dx / L, dz / L
	local nx, nz = -uz, ux -- outward normal for counter-clockwise rings (X right, -Z up)
	local t = at or L / 2
	local cx, cz = p[1] + ux * t + nx * out, p[2] + uz * t + nz * out
	local length = len or L
	newPart(parent, key, Vector3.new(length * M, h * M, depth * M),
		CFrame.fromMatrix(v3(cx, y0 + h / 2, cz), Vector3.new(ux, 0, uz), Vector3.yAxis))
end

local function isRect(ring: Ring): boolean
	if #ring ~= 4 then
		return false
	end
	for i = 1, 4 do
		local a, b, c = ring[i], ring[i % 4 + 1], ring[(i + 1) % 4 + 1]
		local d = (b[1] - a[1]) * (c[1] - b[1]) + (b[2] - a[2]) * (c[2] - b[2])
		if math.abs(d) > 1 then
			return false
		end
	end
	return true
end

local function rectBox(parent: Instance, key: string, ring: Ring, y0: number, h: number, inset: number)
	local a, b, d = ring[1], ring[2], ring[4]
	local ux, uz = b[1] - a[1], b[2] - a[2]
	local vx, vz = d[1] - a[1], d[2] - a[2]
	local lu, lv = math.sqrt(ux * ux + uz * uz), math.sqrt(vx * vx + vz * vz)
	local cx = (ring[1][1] + ring[2][1] + ring[3][1] + ring[4][1]) / 4
	local cz = (ring[1][2] + ring[2][2] + ring[3][2] + ring[4][2]) / 4
	return newPart(parent, key, Vector3.new((lu - 2 * inset) * M, h * M, (lv - 2 * inset) * M),
		CFrame.fromMatrix(v3(cx, y0 + h / 2, cz), Vector3.new(ux / lu, 0, uz / lu), Vector3.yAxis))
end

local function buildBlock(b, parent: Instance)
	local model = Instance.new("Model")
	model.Name = "Block_" .. b.id
	local ring: Ring = b.footprint
	local H: number = b.height
	local floors: number = b.floors
	local ground = 6.5
	local fh = (H - ground - 1.5) / math.max(floors - 1, 1)
	local rect = isRect(ring)

	-- curtain-wall body
	if rect then
		rectBox(model, "lobbyGlass", ring, 0, ground, 0.6)
		rectBox(model, "officeGlass", ring, ground, H - ground, 0)
		rectBox(model, "roof", ring, H, 0.4, 0.8)
		-- rooftop plant room
		local pr = rectBox(model, "stoneDark", ring, H, 4.5, 0)
		pr.Size = Vector3.new(pr.Size.X * 0.45, pr.Size.Y, pr.Size.Z * 0.5)
	else
		polyPrism(model, "lobbyGlass", ring, 0, ground)
		polyPrism(model, "officeGlass", ring, ground, H - ground)
		polyPrism(model, "roof", ring, H, 0.3)
	end

	local n = #ring
	for i = 1, n do
		local p, q = ring[i], ring[i % n + 1]
		local dx, dz = q[1] - p[1], q[2] - p[2]
		local L = math.sqrt(dx * dx + dz * dz)
		if L > 2 then
			-- stone pilasters, full height
			local count = math.max(1, math.floor(L / 4.6))
			for k = 0, count do
				edgeBox(model, "stone", p, q, 0, H + 1.2, 0.8, 0.35, 0.8, k * L / count)
			end
			-- floor bands
			edgeBox(model, "stoneDark", p, q, ground - 1.2, 1.4, 0.7, 0.3, L + 0.6)
			local y = ground + fh
			while y < H - 0.5 do
				edgeBox(model, "stone", p, q, y - 0.45, 0.55, 0.55, 0.28, L + 0.4)
				y += fh
			end
			-- parapet
			edgeBox(model, "stone", p, q, H - 0.4, 1.6, 0.9, 0.3, L + 0.9)
		end
	end
	model.Parent = parent
end

local function tree(parent: Instance, xm: number, zm: number, size: number)
	local s = size
	newPart(parent, "trunk", v3(0.45 * s, 3.2 * s, 0.45 * s), CFrame.new(v3(xm, 1.6 * s, zm)))
	newPart(parent, "leaves", v3(4.2 * s, 3.6 * s, 4.2 * s), CFrame.new(v3(xm, 4.3 * s, zm)), Enum.PartType.Ball)
end

local function buildRoads(data, parent: Instance)
	local count = 0
	for _, r in data.roads do
		local w: number = r.width
		local y = 0.16 + (if r.kind == "motorway" or r.kind == "trunk" then 0.04 else 0)
		local pts = r.pts
		for i = 1, #pts - 1 do
			local p, q = pts[i], pts[i + 1]
			edgeBox(parent, "asphalt", p, q, y - 0.1, 0.1, w, 0, nil, nil)
			count += 1
		end
		for i = 2, #pts - 1 do
			local p = pts[i]
			newPart(parent, "asphalt", Vector3.new(0.1 * M, w * M, w * M),
				CFrame.new(v3(p[1], y - 0.05, p[2])) * CFrame.Angles(0, 0, math.pi / 2), Enum.PartType.Cylinder)
		end
		if count % 150 == 0 then
			task.wait()
		end
	end
end

-- Inner edge of the ring road (campus metres), traced from the 2025 satellite mosaic.
local PLAZA: Ring = {
	{ -497, -100 }, { -470, -150 }, { -420, -157 }, { 200, -157 }, { 300, -168 }, { 400, -172 },
	{ 455, -150 }, { 478, -95 }, { 470, 0 }, { 440, 62 }, { 390, 112 }, { 320, 150 }, { 230, 180 },
	{ -470, 182 }, { -497, 150 },
}

local function buildBoulevard(parent: Instance)
	-- central landscaped axis with the mall's open-air pavilions on both sides
	local x0, x1 = -88, 128
	newPart(parent, "lawn", v3(x1 - x0, 0.25, 14), CFrame.new(v3((x0 + x1) / 2, 0.125, 16)))
	newPart(parent, "water", v3(x1 - x0 - 40, 0.3, 3), CFrame.new(v3((x0 + x1) / 2, 0.15, 16)))
	local x = x0 + 4
	while x < x1 - 14 do
		for _, z in { -10, 41 } do
			local m = Instance.new("Model")
			m.Name = "MallPavilion"
			newPart(m, "stone", v3(16, 6.5, 12), CFrame.new(v3(x + 8, 3.25, z)))
			newPart(m, "lobbyGlass", v3(15.4, 4.2, 12.4), CFrame.new(v3(x + 8, 2.3, z)))
			newPart(m, "roof", v3(17, 0.5, 13), CFrame.new(v3(x + 8, 6.75, z)))
			m.Parent = parent
		end
		tree(parent, x + 2, 6.5, 1.3)
		tree(parent, x + 2, 25.5, 1.3)
		x += 22
	end
end

local function placeHeroes(data, root: Model)
	local towers = root:FindFirstChild("Towers") :: Model?
	if not towers then
		local t = Instance.new("Model")
		t.Name = "Towers"
		t.Parent = root
		towers = t
	end
	assert(towers)
	local placed = {}
	-- imported models arrive in Workspace as "Scene" or under their id; adopt them by mesh-part prefix
	local candidates = {}
	for _, c in workspace:GetChildren() do
		if c:IsA("Model") and c ~= root then
			table.insert(candidates, c)
		end
	end
	for _, c in towers:GetChildren() do
		table.insert(candidates, c)
	end
	for _, model in candidates do
		local id: string? = nil
		for _, d in model:GetDescendants() do
			if d:IsA("MeshPart") then
				id = string.match(d.Name, "^(%w+)_")
				break
			end
		end
		local hero = id and data.heroes[id]
		if id and hero then
			model.Name = id
			for _, d in model:GetDescendants() do
				if d:IsA("MeshPart") then
					local key = string.match(d.Name, "^%w+_(%w+)")
					local m = key and hero.materials[key]
					if m then
						d.Material = (Enum.Material :: any)[m.material]
						d.Color = Color3.fromRGB(m.color[1], m.color[2], m.color[3])
						d.Reflectance = m.reflectance
						d.Transparency = m.transparency
					end
					d.Anchored = true
				end
			end
			if math.abs(model:GetScale() - M) > 1e-3 then
				model:ScaleTo(M)
			end
			-- The importer sets the pivot to the GLB scene origin (building origin at street level) but turns
			-- the scene 180 degrees about Y (glTF +X/+Z arrive as Roblox -X/-Z). Turn it back.
			local turn = if model:GetAttribute("IFCImportYawFixed") then 0 else math.pi
			model:SetAttribute("IFCImportYawFixed", true)
			local yaw = select(2, model:GetPivot():ToEulerAnglesYXZ()) + turn
			model:PivotTo(CFrame.new(v3(hero.origin[1], 0, hero.origin[2])) * CFrame.Angles(0, yaw, 0))
			model.Parent = towers
			placed[id] = true
		end
	end
	return placed
end

function Campus.build(data, opts: { skip: { [string]: boolean }? }?)
	local skip = (opts and opts.skip) or {}
	local root = workspace:FindFirstChild("IFC") :: Model?
	if not root then
		local r = Instance.new("Model")
		r.Name = "IFC"
		r.Parent = workspace
		root = r
	end
	assert(root)
	for _, c in root:GetChildren() do
		if c.Name ~= "Towers" and not skip[c.Name] then
			c:Destroy()
		end
	end
	task.wait()

	local function section(name: string, fn: (Model) -> ())
		if skip[name] then
			return
		end
		local m = Instance.new("Model")
		m.Name = name
		fn(m)
		m.Parent = root
		task.wait()
	end

	section("Ground", function(m)
		local half = { x = 760, z = 560 }
		local tile = 2000 / M -- metres per tile
		local x = -half.x
		while x < half.x do
			local z = -half.z
			local wx = math.min(tile, half.x - x)
			while z < half.z do
				local wz = math.min(tile, half.z - z)
				newPart(m, "grass", v3(wx, 1.5, wz), CFrame.new(v3(x + wx / 2, -0.75, z + wz / 2)))
				z += wz
			end
			x += wx
		end
		polyPrism(m, "plaza", PLAZA, 0, 0.06)
	end)
	section("Roads", function(m)
		buildRoads(data, m)
	end)
	section("Boulevard", buildBoulevard)
	section("Blocks", function(m)
		for _, b in data.blocks do
			buildBlock(b, m)
			task.wait()
		end
	end)
	local placed = placeHeroes(data, root)

	local spawn = workspace:FindFirstChildOfClass("SpawnLocation")
	if spawn then
		-- on the boulevard paving, south of the central lawn, facing the TCMB tower
		spawn.CFrame = CFrame.lookAt(v3(20, 0.3, 30), v3(-12, 0.3, -103))
	end
	-- default.project.json declares Workspace.Baseplate, and `make studio-diff` needs it to exist.
	-- Keep it, tucked just under the campus ground slab so it never z-fights the grass.
	local base = workspace:FindFirstChild("Baseplate")
	if base and base:IsA("BasePart") then
		base.CFrame = CFrame.new(0, -1.6 * M - base.Size.Y / 2, 0)
	end
	local Lighting = game:GetService("Lighting")
	Lighting.ClockTime = 15.3
	Lighting.GeographicLatitude = 41
	if not Lighting:FindFirstChildOfClass("Atmosphere") then
		local a = Instance.new("Atmosphere")
		a.Density = 0.28
		a.Offset = 0.1
		a.Haze = 1.4
		a.Glare = 0.2
		a.Color = Color3.fromRGB(199, 210, 222)
		a.Decay = Color3.fromRGB(110, 128, 150)
		a.Parent = Lighting
	end
	workspace.CurrentCamera.FieldOfView = 70

	local parts = 0
	for _, d in root:GetDescendants() do
		if d:IsA("BasePart") then
			parts += 1
		end
	end
	return { parts = parts, heroes = placed }
end

return Campus
