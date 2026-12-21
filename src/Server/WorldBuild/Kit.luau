--!strict
-- Shared building primitives for the campus builder. All lengths are metres in the campus frame
-- (X = south-east along the spine, Z = south-west toward the motorway, Y = 0 at the plaza deck).

local Kit = {}

Kit.M = 1 / 0.28 -- studs per metre
local M = Kit.M

export type Ring = { { number } }
export type Edge = { x: number, z: number, ux: number, uz: number, nx: number, nz: number, L: number, a: number, b: number }

local Mat = Enum.Material
local rgb = Color3.fromRGB
-- material, colour, reflectance, transparency
local PALETTE: { [string]: { any } } = {
	-- ground
	slab = { Mat.CeramicTiles, rgb(176, 168, 148) },
	sett = { Mat.CeramicTiles, rgb(78, 82, 86) },
	whiteSett = { Mat.SmoothPlastic, rgb(196, 192, 180) },
	burgundy = { Mat.Marble, rgb(112, 84, 90) },
	kerb = { Mat.Concrete, rgb(108, 114, 118) },
	deckWood = { Mat.WoodPlanks, rgb(134, 130, 124) },
	lawn = { Mat.Grass, rgb(96, 126, 62) },
	mulch = { Mat.Ground, rgb(84, 60, 48) },
	pool = { Mat.Glass, rgb(38, 48, 54), 0.25 },
	drain = { Mat.Metal, rgb(34, 36, 38) },
	tactile = { Mat.DiamondPlate, rgb(186, 190, 192) },
	lower = { Mat.Concrete, rgb(146, 144, 138) },
	deckWall = { Mat.Concrete, rgb(190, 187, 178) },
	asphalt = { Mat.Asphalt, rgb(66, 67, 70) },
	roadLine = { Mat.SmoothPlastic, rgb(222, 222, 216) },
	barrier = { Mat.Concrete, rgb(186, 184, 178) },
	context = { Mat.Concrete, rgb(196, 188, 176) },
	contextRoof = { Mat.Concrete, rgb(164, 142, 128) },
	-- façades
	glass = { Mat.Glass, rgb(58, 74, 84), 0.12 },
	glassDark = { Mat.Glass, rgb(34, 44, 50), 0.12 },
	glassBlue = { Mat.Glass, rgb(48, 86, 120), 0.18 },
	glassGreen = { Mat.Glass, rgb(74, 104, 96), 0.12 },
	glassWaist = { Mat.Glass, rgb(74, 126, 142), 0.2 },
	shop = { Mat.Glass, rgb(74, 68, 58), 0.06 },
	lit = { Mat.Neon, rgb(255, 226, 170) },
	led = { Mat.Neon, rgb(255, 206, 148) },
	white = { Mat.SmoothPlastic, rgb(202, 198, 187) },
	cream = { Mat.SmoothPlastic, rgb(196, 185, 163) },
	stone = { Mat.Concrete, rgb(190, 176, 150) },
	greige = { Mat.SmoothPlastic, rgb(176, 167, 152) },
	taupe = { Mat.SmoothPlastic, rgb(150, 140, 132) },
	mauve = { Mat.SmoothPlastic, rgb(158, 138, 132) },
	spandrel = { Mat.SmoothPlastic, rgb(168, 148, 140) },
	canopy = { Mat.Metal, rgb(62, 62, 64) },
	fascia = { Mat.Metal, rgb(122, 128, 120) },
	charcoal = { Mat.Metal, rgb(48, 54, 58) },
	mullion = { Mat.Metal, rgb(36, 42, 48) },
	grille = { Mat.Metal, rgb(176, 170, 156) },
	marbleGrey = { Mat.Marble, rgb(138, 139, 140) },
	marbleDark = { Mat.Marble, rgb(92, 90, 88) },
	finBrown = { Mat.Concrete, rgb(98, 92, 88) },
	roof = { Mat.Concrete, rgb(158, 154, 146) },
	roofPlant = { Mat.CorrodedMetal, rgb(150, 150, 148) },
	lattice = { Mat.SmoothPlastic, rgb(176, 164, 140) },
	latticeGold = { Mat.SmoothPlastic, rgb(168, 134, 92) },
	balustrade = { Mat.Glass, rgb(176, 196, 200), 0.1, 0.45 },
	dome = { Mat.SmoothPlastic, rgb(212, 212, 206) },
	-- street
	pavWall = { Mat.SmoothPlastic, rgb(168, 162, 152) },
	pavDark = { Mat.Metal, rgb(84, 90, 94) },
	pavBand = { Mat.Metal, rgb(198, 200, 198) },
	timber = { Mat.Wood, rgb(142, 80, 50) },
	terracotta = { Mat.SmoothPlastic, rgb(176, 98, 58) },
	skylight = { Mat.Glass, rgb(84, 112, 114), 0.22, 0.1 },
	kerbWhite = { Mat.SmoothPlastic, rgb(196, 196, 187) },
	planter = { Mat.SmoothPlastic, rgb(188, 181, 164) },
	hedge = { Mat.LeafyGrass, rgb(96, 118, 74) },
	leaves = { Mat.LeafyGrass, rgb(98, 122, 66) },
	leavesDark = { Mat.LeafyGrass, rgb(80, 102, 54) },
	trunk = { Mat.Wood, rgb(112, 94, 76) },
	lamp = { Mat.Metal, rgb(34, 42, 48) },
	screen = { Mat.Neon, rgb(70, 150, 176) },
	bench = { Mat.WoodPlanks, rgb(96, 74, 58) },
	ventStone = { Mat.Slate, rgb(82, 82, 78) },
	hydrant = { Mat.SmoothPlastic, rgb(176, 40, 34) },
}
Kit.PALETTE = PALETTE

local count = 0
function Kit.count(): number
	return count
end

local function style(p: BasePart, key: string)
	local s = PALETTE[key]
	assert(s, "no palette key " .. key)
	p.Material = s[1]
	p.Color = s[2]
	p.Reflectance = s[3] or 0
	p.Transparency = s[4] or 0
	p.Anchored = true
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	-- thin trim neither casts shadows nor collides, which keeps ~45k parts cheap
	local z = p.Size
	local small = z.X * z.Y * z.Z < 14 or math.min(z.X + z.Y, z.Y + z.Z, z.X + z.Z) < 1.6
	if small then
		p.CastShadow = false
		p.CanTouch = false
		p.CanQuery = false
		p.CanCollide = math.min(z.X, z.Y, z.Z) > 0.5
	end
	count += 1
	if count % 1500 == 0 then
		task.wait()
	end
end
Kit.style = style

function Kit.v3(x: number, y: number, z: number): Vector3
	return Vector3.new(x * M, y * M, z * M)
end
local v3 = Kit.v3

-- Block of size (sx, sy, sz) metres centred at x, y, z and turned `yaw` degrees (positive turns +X toward +Z).
function Kit.block(parent: Instance, key: string, sx: number, sy: number, sz: number, x: number, y: number, z: number, yaw: number?): Part
	local p = Instance.new("Part")
	p.Size = v3(sx, sy, sz)
	p.CFrame = CFrame.new(v3(x, y, z)) * CFrame.Angles(0, -math.rad(yaw or 0), 0)
	style(p, key)
	p.Parent = parent
	return p
end

function Kit.shape(parent: Instance, key: string, shape: Enum.PartType, size: Vector3, cf: CFrame): Part
	local p = Instance.new("Part")
	p.Shape = shape
	p.Size = size * M
	p.CFrame = cf
	style(p, key)
	p.Parent = parent
	return p
end

-- Straight bar between two points (metres).
function Kit.bar(parent: Instance, key: string, a: Vector3, b: Vector3, w: number, d: number?): Part?
	local d1 = b - a
	if d1.Magnitude < 0.02 then
		return nil
	end
	local p = Instance.new("Part")
	p.Size = Vector3.new(w * M, (d or w) * M, d1.Magnitude * M)
	p.CFrame = CFrame.lookAt((a + b) / 2 * M, b * M, if math.abs(d1.Unit.Y) > 0.98 then Vector3.xAxis else Vector3.yAxis)
	style(p, key)
	p.Parent = parent
	return p
end

-- Triangle in space with the given thickness (metres), made of two wedges.
function Kit.tri(parent: Instance, key: string, a: Vector3, b: Vector3, c: Vector3, thickness: number)
	local ab, ac, bc = b - a, c - a, c - b
	local abd, acd, bcd = ab:Dot(ab), ac:Dot(ac), bc:Dot(bc)
	if abd > acd and abd > bcd then
		c, a = a, c
	elseif acd > bcd and acd > abd then
		a, b = b, a
	end
	ab, ac, bc = b - a, c - a, c - b
	local right = ac:Cross(ab)
	if right.Magnitude < 1e-4 then
		return
	end
	right = right.Unit
	local up = bc:Cross(right).Unit
	local back = bc.Unit
	local h = math.abs(ab:Dot(up))
	for i, q in { b, c } do
		local len = math.abs((if i == 1 then ab else ac):Dot(back))
		if len > 0.005 and h > 0.005 then
			local w = Instance.new("WedgePart")
			w.Size = Vector3.new(thickness, h, len) * M
			local s = if i == 1 then 1 else -1
			w.CFrame = CFrame.fromMatrix((a + q) / 2 * M, right * s, up, back * s)
			style(w, key)
			w.Parent = parent
		end
	end
end

-- Flat triangle prism between heights y0 and y1.
local function triPrism(parent: Instance, key: string, a: { number }, b: { number }, c: { number }, y0: number, y1: number)
	local y = (y0 + y1) / 2
	Kit.tri(parent, key, Vector3.new(a[1], y, a[2]), Vector3.new(b[1], y, b[2]), Vector3.new(c[1], y, c[2]), y1 - y0)
end

-- Pre-triangulated surface from SiteData: { tris = {{x,z,x,z,x,z}}, rects = {{cx,cz,w,l,angle}} }
function Kit.surface(parent: Instance, key: string, s: any, y0: number, y1: number)
	for _, t in s.tris do
		triPrism(parent, key, { t[1], t[2] }, { t[3], t[4] }, { t[5], t[6] }, y0, y1)
	end
	for _, r in s.rects do
		Kit.block(parent, key, r[3], y1 - y0, r[4], r[1], (y0 + y1) / 2, r[2], r[5])
	end
end

local function area(ring: Ring): number
	local s = 0
	for i, p in ring do
		local q = ring[i % #ring + 1]
		s += p[1] * q[2] - q[1] * p[2]
	end
	return s / 2
end

function Kit.oriented(ring: Ring): Ring
	if area(ring) > 0 then
		return ring
	end
	local r = {}
	for i = #ring, 1, -1 do
		table.insert(r, ring[i])
	end
	return r
end

-- Ear clipping for a simple polygon.
function Kit.triangulate(ring0: Ring): { { { number } } }
	local pts = Kit.oriented(ring0)
	local idx = {}
	for i = 1, #pts do
		idx[i] = i
	end
	local function cross(o, a, b)
		return (a[1] - o[1]) * (b[2] - o[2]) - (a[2] - o[2]) * (b[1] - o[1])
	end
	local tris = {}
	while #idx > 3 do
		local found = false
		for k = 1, #idx do
			local a, b, c = pts[idx[(k - 2) % #idx + 1]], pts[idx[k]], pts[idx[k % #idx + 1]]
			if cross(a, b, c) > 1e-6 then
				local clear = true
				for _, j in idx do
					local p = pts[j]
					if p ~= a and p ~= b and p ~= c and cross(a, b, p) >= 0 and cross(b, c, p) >= 0 and cross(c, a, p) >= 0 then
						clear = false
						break
					end
				end
				if clear then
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
	table.insert(tris, { pts[idx[1]], pts[idx[2]], pts[idx[3]] })
	return tris
end

function Kit.obb(cx: number, cz: number, w: number, l: number, yaw: number): Ring
	local c, s = math.cos(math.rad(yaw)), math.sin(math.rad(yaw))
	local r = {}
	for _, q in { { -1, -1 }, { 1, -1 }, { 1, 1 }, { -1, 1 } } do
		local a, b = q[1] * w / 2, q[2] * l / 2
		table.insert(r, { cx + a * c - b * s, cz + a * s + b * c })
	end
	return r
end

-- Solid volume over a footprint.
function Kit.volume(parent: Instance, key: string, ring: Ring, y0: number, y1: number)
	if #ring == 4 then
		local a, b, c, d = ring[1], ring[2], ring[3], ring[4]
		local e1, e2 = Vector2.new(b[1] - a[1], b[2] - a[2]), Vector2.new(c[1] - b[1], c[2] - b[2])
		local off = math.abs(a[1] + c[1] - b[1] - d[1]) + math.abs(a[2] + c[2] - b[2] - d[2])
		if off < 0.6 and math.abs(e1.Unit:Dot(e2.Unit)) < 0.02 then
			Kit.block(parent, key, e1.Magnitude, y1 - y0, e2.Magnitude, (a[1] + c[1]) / 2, (y0 + y1) / 2, (a[2] + c[2]) / 2, math.deg(math.atan2(e1.Y, e1.X)))
			return
		end
	end
	for _, t in Kit.triangulate(ring) do
		triPrism(parent, key, t[1], t[2], t[3], y0, y1)
	end
end

-- Footprint moved outward (d > 0) or inward (d < 0) by d metres.
function Kit.offset(ring0: Ring, d: number): Ring
	local ring = Kit.oriented(ring0)
	local n = #ring
	local out = {}
	for i = 1, n do
		local a, b, c = ring[(i - 2) % n + 1], ring[i], ring[i % n + 1]
		local u, v = Vector2.new(b[1] - a[1], b[2] - a[2]).Unit, Vector2.new(c[1] - b[1], c[2] - b[2]).Unit
		local n1, n2 = Vector2.new(u.Y, -u.X), Vector2.new(v.Y, -v.X)
		local m = n1 + n2
		local k = d * 2 / math.max(m:Dot(m), 0.6)
		table.insert(out, { b[1] + m.X * k, b[2] + m.Y * k })
	end
	return out
end

-- Edges with outward normals. a and b are tan(half the turn) at each end: positive for outside corners.
function Kit.edges(ring0: Ring): { Edge }
	local ring = Kit.oriented(ring0)
	local n = #ring
	local out: { Edge } = {}
	local turn = {}
	for i = 1, n do
		local a, b, c = ring[(i - 2) % n + 1], ring[i], ring[i % n + 1]
		local t = math.atan2((b[1] - a[1]) * (c[2] - b[2]) - (b[2] - a[2]) * (c[1] - b[1]), (b[1] - a[1]) * (c[1] - b[1]) + (b[2] - a[2]) * (c[2] - b[2]))
		turn[i] = math.tan(math.clamp(t, -2, 2) / 2)
	end
	for i = 1, n do
		local p, q = ring[i], ring[i % n + 1]
		local dx, dz = q[1] - p[1], q[2] - p[2]
		local L = math.sqrt(dx * dx + dz * dz)
		if L > 0.3 then
			table.insert(out, { x = p[1], z = p[2], ux = dx / L, uz = dz / L, nx = dz / L, nz = -dx / L, L = L, a = turn[i], b = turn[i % n + 1] })
		end
	end
	return out
end

function Kit.at(e: Edge, t: number, y: number, d: number): Vector3
	return Vector3.new(e.x + e.ux * t + e.nx * d, y, e.z + e.uz * t + e.nz * d)
end

-- Box on a façade: from t0 to t1 along the edge, y0 to y1 up, d0 to d1 outward.
function Kit.on(parent: Instance, key: string, e: Edge, t0: number, t1: number, y0: number, y1: number, d0: number, d1: number): Part?
	if t1 - t0 < 0.02 or y1 - y0 < 0.02 then
		return nil
	end
	local p = Instance.new("Part")
	p.Size = v3(t1 - t0, y1 - y0, d1 - d0)
	p.CFrame = CFrame.fromMatrix(Kit.at(e, (t0 + t1) / 2, (y0 + y1) / 2, (d0 + d1) / 2) * M, Vector3.new(e.ux, 0, e.uz), Vector3.yAxis)
	style(p, key)
	p.Parent = parent
	return p
end

-- Horizontal band or ledge that meets its neighbours at the corners.
function Kit.band(parent: Instance, key: string, e: Edge, y0: number, y1: number, d0: number, d1: number)
	Kit.on(parent, key, e, -math.max(e.a * d1, 0), e.L + math.max(e.b * d1, 0), y0, y1, d0, d1)
end

-- Evenly spaced uprights. Returns the spacing used.
function Kit.uprights(parent: Instance, key: string, e: Edge, spacing: number, w: number, y0: number, y1: number, d0: number, d1: number, skipEnds: boolean?): number
	local n = math.max(1, math.floor(e.L / spacing + 0.5))
	local s = e.L / n
	for i = (if skipEnds then 1 else 0), (if skipEnds then n - 1 else n) do
		local t = math.clamp(i * s, w / 2, e.L - w / 2)
		Kit.on(parent, key, e, t - w / 2, t + w / 2, y0, y1, d0, d1)
	end
	return s
end

function Kit.model(parent: Instance?, name: string): Model
	local m = Instance.new("Model")
	m.Name = name
	m.Parent = parent
	return m
end

-- Raised lettering on a façade: text on a transparent plate.
function Kit.sign(parent: Instance, e: Edge, t: number, y: number, d: number, w: number, h: number, text: string, color: Color3)
	local p = Kit.on(parent, "white", e, t - w / 2, t + w / 2, y - h / 2, y + h / 2, d, d + 0.05)
	if not p then
		return
	end
	p.Name = "Sign"
	p.Transparency = 1
	p.CanCollide = false
	-- the outward side is the part's -Z or +Z face, depending on the handedness of the frame
	local out = Vector3.new(e.nx, 0, e.nz)
	local face = if p.CFrame.LookVector:Dot(out) > 0 then Enum.NormalId.Front else Enum.NormalId.Back
	local g = Instance.new("SurfaceGui")
	g.Face = face
	g.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
	g.PixelsPerStud = 12
	g.LightInfluence = 0.4
	local l = Instance.new("TextLabel")
	l.BackgroundTransparency = 1
	l.Size = UDim2.fromScale(1, 1)
	l.Font = Enum.Font.GothamMedium
	l.TextScaled = true
	l.TextColor3 = color
	l.Text = text
	l.Parent = g
	g.Parent = p
end

return Kit
