--!strict
-- Landscape: real terrain, roads at their estimated levels, the raised plaza deck and the surrounding city.
-- Y = 0 is the plaza (+83.90 m above sea level). The ring road and lower entrances are 6.9 m below (+77.00 m).

local Kit = require(script.Parent.Kit)
local M = Kit.M
local Ground = {}

Ground.LOWER = -6.9

local function decode(T: any): (number, number) -> number
	local AL = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz+-"
	local val = {}
	for i = 1, 64 do
		val[string.byte(AL, i)] = i - 1
	end
	local H = table.create(T.nz)
	for r, row in T.rows do
		local h = table.create(T.nx)
		for i = 1, T.nx do
			local a, b = string.byte(row, i * 2 - 1, i * 2)
			h[i] = T.base + (val[a] * 64 + val[b]) * T.step
		end
		H[r] = h
	end
	return function(x: number, z: number): number
		local u = math.clamp((x - T.x0) / T.grid, 0, T.nx - 1.001)
		local v = math.clamp((z - T.z0) / T.grid, 0, T.nz - 1.001)
		local i, k = math.floor(u), math.floor(v)
		local f, g = u - i, v - k
		local a, b = H[k + 1], H[k + 2]
		return (a[i + 1] * (1 - f) + a[i + 2] * f) * (1 - g) + (b[i + 1] * (1 - f) + b[i + 2] * f) * g
	end
end

function Ground.heights(T: any)
	return decode(T)
end

-- Writes smooth terrain in 4-stud voxels, a few layers thick under the surface.
function Ground.terrain(T: any)
	local terrain = workspace.Terrain
	terrain:Clear()
	terrain:SetMaterialColor(Enum.Material.Grass, Color3.fromRGB(104, 118, 70))
	terrain:SetMaterialColor(Enum.Material.Ground, Color3.fromRGB(128, 112, 88))
	local height = decode(T)
	local x0, x1 = math.floor(T.x0 * M / 4) + 1, math.floor((T.x0 + (T.nx - 1) * T.grid) * M / 4) - 1
	local z0, z1 = math.floor(T.z0 * M / 4) + 1, math.floor((T.z0 + (T.nz - 1) * T.grid) * M / 4) - 1
	local N = 32
	local air, grass, soil = Enum.Material.Air, Enum.Material.Grass, Enum.Material.Ground
	local chunks = 0
	for cx = x0, x1, N do
		for cz = z0, z1, N do
			local nx, nz = math.min(N, x1 - cx + 1), math.min(N, z1 - cz + 1)
			local h = table.create(nx * nz)
			local lo, hi = math.huge, -math.huge
			for i = 1, nx do
				for k = 1, nz do
					-- in voxels; the smooth surface is drawn half a voxel above the written occupancy
					local v = height((cx + i - 0.5) * 4 / M, (cz + k - 0.5) * 4 / M) * M / 4 - 0.5
					h[(i - 1) * nz + k] = v
					lo = math.min(lo, v)
					hi = math.max(hi, v)
				end
			end
			local y0, y1 = math.floor(lo) - 3, math.floor(hi) + 2
			local ny = y1 - y0
			local mat, occ = table.create(nx), table.create(nx)
			for i = 1, nx do
				local mi, oi = table.create(ny), table.create(ny)
				for j = 1, ny do
					local mj, oj = table.create(nz), table.create(nz)
					local y = y0 + j - 1
					for k = 1, nz do
						local o = math.clamp(h[(i - 1) * nz + k] - y, 0, 1)
						oj[k] = o
						mj[k] = if o <= 0 then air elseif h[(i - 1) * nz + k] - y > 2.2 then soil else grass
					end
					mi[j], oi[j] = mj, oj
				end
				mat[i], occ[i] = mi, oi
			end
			terrain:WriteVoxels(
				Region3.new(Vector3.new(cx * 4, y0 * 4, cz * 4), Vector3.new((cx + nx) * 4, y1 * 4, (cz + nz) * 4)), 4, mat, occ)
			chunks += 1
			if chunks % 24 == 0 then
				task.wait()
			end
		end
	end
	return chunks
end

local function strip(parent: Instance, key: string, a: Vector3, b: Vector3, w: number, thick: number, ext: number, side: number?)
	local d = b - a
	local flat = Vector3.new(d.X, 0, d.Z)
	if flat.Magnitude < 0.3 then
		return
	end
	local right = Vector3.yAxis:Cross(d.Unit).Unit
	local off = right * (side or 0)
	local p = Instance.new("Part")
	p.Size = Vector3.new(w, thick, d.Magnitude + ext) * M
	local up = d.Unit:Cross(right).Unit
	p.CFrame = CFrame.fromMatrix(((a + b) / 2 + off - up * thick / 2) * M, right, up)
	Kit.style(p, key)
	p.Parent = parent
end

function Ground.roads(parent: Instance, S: any, site: any, T: any)
	local height = decode(T)
	for _, r in S.roads do
		local w, big = r.width, r.width >= 13
		local lift = if big then 0.06 elseif r.width >= 9 then 0.03 else 0
		for i = 1, #r.pts - 1 do
			local p, q = r.pts[i], r.pts[i + 1]
			local a, b = Vector3.new(p[1], p[2] + lift, p[3]), Vector3.new(q[1], q[2] + lift, q[3])
			strip(parent, "asphalt", a, b, w, if r.layer > 0 then 1.4 else 1.8, w * 0.12)
			if r.layer > 0 then
				strip(parent, "barrier", a + Vector3.yAxis * 0.9, b + Vector3.yAxis * 0.9, 0.35, 2.3, 0.2, w / 2)
				strip(parent, "barrier", a + Vector3.yAxis * 0.9, b + Vector3.yAxis * 0.9, 0.35, 2.3, 0.2, -w / 2)
				local mid = (a + b) / 2
				local g = height(mid.X, mid.Z)
				if i % 2 == 0 and mid.Y - g > 4 then
					Kit.block(parent, "barrier", 1.5, mid.Y - 1.4 - g + 1, w * 0.45, mid.X, (mid.Y - 1.4 + g - 1) / 2, mid.Z, math.deg(math.atan2(b.Z - a.Z, b.X - a.X)))
				end
			elseif r.width >= 10 and i % 2 == 0 then
				local m = (a + b) / 2
				strip(parent, "roadLine", m:Lerp(a, 0.35) + Vector3.yAxis * 0.03, m:Lerp(b, 0.35) + Vector3.yAxis * 0.03, 0.18, 0.05, 0)
			end
		end
	end
	-- the ring road, from the architects' kerb line
	local ring = site.ring
	local W, Y = 17, Ground.LOWER
	for i, p in ring do
		local q = ring[i % #ring + 1]
		local a, b = Vector3.new(p[1], Y, p[2]), Vector3.new(q[1], Y, q[2])
		strip(parent, "asphalt", a, b, W, 1.2, 0)
		Kit.shape(parent, "asphalt", Enum.PartType.Cylinder, Vector3.new(1.2, W, W), CFrame.new(Kit.v3(p[1], Y - 0.6, p[2])) * CFrame.Angles(0, 0, math.pi / 2))
		local L = (b - a).Magnitude
		local n = math.floor(L / 9)
		for k = 0, n - 1 do
			for _, s in { -2.8, 2.8 } do
				strip(parent, "roadLine", a:Lerp(b, (k + 0.25) / n) + Vector3.yAxis * 0.03, a:Lerp(b, (k + 0.6) / n) + Vector3.yAxis * 0.03, 0.15, 0.05, 0, s)
			end
		end
		-- viaduct section over the north-east valley
		local steps = math.max(1, math.floor(L / 22))
		for k = 1, steps do
			local m = a:Lerp(b, (k - 0.5) / steps)
			local out = Vector3.new(m.X, 0, m.Z)
			local d = (b - a).Unit
			local nrm = Vector3.new(d.Z, 0, -d.X)
			if nrm:Dot(out) < 0 then
				nrm = -nrm
			end
			local g = height(m.X + nrm.X * 12, m.Z + nrm.Z * 12)
			if Y - g > 3.5 then
				local yaw = math.deg(math.atan2(d.Z, d.X))
				Kit.block(parent, "barrier", L / steps + 0.2, 2.6, 0.4, m.X + nrm.X * W / 2, Y - 0.4, m.Z + nrm.Z * W / 2, yaw)
				Kit.block(parent, "barrier", 2, Y - g, 2, m.X + nrm.X * 6, (Y - 1.2 + g - 1) / 2, m.Z + nrm.Z * 6, yaw)
			end
		end
	end
end

function Ground.context(parent: Instance, S: any)
	for _, c in S.context do
		Kit.block(parent, "context", c[3], c[7] - c[6], c[4], c[1], (c[6] + c[7]) / 2, c[2], c[5])
		Kit.block(parent, "contextRoof", c[3] + 0.6, 0.6, c[4] + 0.6, c[1], c[7] + 0.3, c[2], c[5])
	end
end

local function pathStrip(parent, key, x0, x1, z0, z1, y)
	Kit.block(parent, key, x1 - x0, 0.2, z1 - z0, (x0 + x1) / 2, y - 0.1, (z0 + z1) / 2)
end

function Ground.deck(parent: Instance, site: any)
	local low = Kit.model(parent, "LowerLevel")
	Kit.surface(low, "lower", site.lower, Ground.LOWER - 0.6, Ground.LOWER)
	Kit.surface(low, "lawn", site.lowlawn, Ground.LOWER - 0.2, Ground.LOWER + 0.1)
	-- the two streets that pass under the spine
	for _, x in { -157.5, 204.5 } do
		pathStrip(low, "asphalt", x - 11, x + 11, -160, 160, Ground.LOWER + 0.05)
	end
	local top = Kit.model(parent, "Deck")
	Kit.surface(top, "slab", site.deck, -1, 0)
	local walls = Kit.model(parent, "DeckWalls")
	for _, w in site.deckEdges do
		local L = math.sqrt((w[3] - w[1]) ^ 2 + (w[4] - w[2]) ^ 2)
		local e = { x = w[1], z = w[2], ux = (w[3] - w[1]) / L, uz = (w[4] - w[2]) / L, nx = (w[4] - w[2]) / L, nz = -(w[3] - w[1]) / L, L = L, a = 0, b = 0 }
		-- parapet and white fascia
		Kit.on(walls, "deckWall", e, -0.2, L + 0.2, -1.8, 1.05, -0.35, 0.05)
		local road = math.abs(w[4] - w[2]) < 3 and L > 14
			and ((math.min(w[1], w[3]) < -157 and math.max(w[1], w[3]) > -158) or (math.min(w[1], w[3]) < 204 and math.max(w[1], w[3]) > 205))
		if road then
			-- open portal where a cross street dives under the plaza
			Kit.on(walls, "glassDark", e, 1, L - 1, Ground.LOWER, -1.8, -1.4, -1.2)
			for _, t in { 0.6, L / 2, L - 0.6 } do
				Kit.on(walls, "deckWall", e, t - 0.6, t + 0.6, Ground.LOWER, -1.8, -1.6, 0)
			end
		else
			-- lower-level frontage: piers with glazing or plain wall
			Kit.on(walls, if L > 12 then "shop" else "deckWall", e, 0, L, Ground.LOWER, -1.8, -1, -0.7)
			if L > 12 then
				Kit.uprights(walls, "deckWall", e, 7, 0.9, Ground.LOWER, -1.8, -0.8, 0)
			end
		end
	end
	local fin = Kit.model(parent, "Paving")
	Kit.surface(fin, "sett", site.sett, -0.2, 0.03)
	Kit.surface(fin, "deckWood", site.wood, -0.2, 0.05)
	Kit.surface(fin, "lawn", site.lawn, -0.2, 0.1)
	Kit.surface(fin, "pool", site.pool, -0.2, 0.06)
	-- white setts scattered in the dark paving, turned with the street they lie in
	for _, p in site.whiteSetts do
		local yaw = if p[1] < -300 or p[1] > 262 then 45 else 0
		Kit.block(fin, "whiteSett", 0.108, 0.06, 0.108, p[1], 0.03, p[2], yaw)
	end
	-- spine: limestone and burgundy bands through the central garden (cross-section from the site video)
	local ax = Kit.model(parent, "GardenAxis")
	local x0, x1 = -88, 98
	pathStrip(ax, "burgundy", x0, x1, -0.75, 0.75, 0.05)
	for _, s in { -1, 1 } do
		local function b(key, d0, d1, y)
			pathStrip(ax, key, x0, x1, math.min(s * d0, s * d1), math.max(s * d0, s * d1), y)
		end
		b("kerb", 0.75, 0.95, 0.06)
		b("slab", 0.95, 2.95, 0.06)
		b("burgundy", 2.95, 3.7, 0.05)
	end
	-- burgundy lines and slot drains along the spine street
	for _, r in { { -296, -88 }, { 98, 258 } } do
		for _, z in { -3.4, 3.4 } do
			pathStrip(ax, "burgundy", r[1], r[2], z - 0.35, z + 0.35, 0.045)
		end
		for _, z in { -7, 7 } do
			pathStrip(ax, "drain", r[1], r[2], z - 0.02, z + 0.02, 0.04)
		end
	end
	pathStrip(ax, "tactile", 98, 258, 8.6, 9.15, 0.045)
end

return Ground
