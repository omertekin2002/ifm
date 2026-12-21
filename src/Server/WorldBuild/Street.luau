--!strict
-- Street level: retail pavilions, faceted mall skylights, planting, lighting and furniture.
-- Sizes come from the 21 December 2026 site videos (seasonal decorations are left out on purpose).

local Kit = require(script.Parent.Kit)
local M = Kit.M
local Street = {}

local function hash(x: number, z: number): number
	local v = math.sin(x * 12.9898 + z * 78.233) * 43758.5453
	return v - math.floor(v)
end

-- Pavilion: panelled walls, glazing, timber slats, deep dark roof with two pale stripes and a warm LED line.
local function pavilion(parent: Instance, x: number, z: number, w: number, l: number, yaw: number, soffit: number, tall: boolean?)
	if w < l then
		w, l, yaw = l, w, yaw + 90
	end
	local m = Kit.model(parent, "Pavilion")
	local over = math.min(1.6, l * 0.16)
	local body = Kit.obb(x, z, w - 2 * over, l - 2 * over, yaw)
	Kit.volume(m, "glassDark", Kit.offset(body, -0.25), 0, soffit)
	Kit.volume(m, "pavDark", Kit.obb(x, z, w, l, yaw), soffit, soffit + 0.3)
	Kit.volume(m, "pavBand", Kit.obb(x, z, w - 0.12, l - 0.12, yaw), soffit + 0.3, soffit + 0.52)
	Kit.volume(m, "pavDark", Kit.obb(x, z, w, l, yaw), soffit + 0.52, soffit + 0.74)
	Kit.volume(m, "pavBand", Kit.obb(x, z, w - 0.12, l - 0.12, yaw), soffit + 0.74, soffit + 0.96)
	Kit.volume(m, "pavDark", Kit.obb(x, z, w, l, yaw), soffit + 0.96, soffit + 1.25)
	if tall then
		-- set-back clerestory with the terracotta lattice and a second roof
		local up = Kit.obb(x, z, w - 4.4, l - 4.4, yaw)
		Kit.volume(m, "pavDark", up, soffit + 1.25, soffit + 2.5)
		for _, e in Kit.edges(up) do
			Kit.uprights(m, "terracotta", e, 0.8, 0.1, soffit + 1.3, soffit + 2.45, 0, 0.1)
			Kit.on(m, "terracotta", e, 0, e.L, soffit + 1.85, soffit + 1.95, 0, 0.09)
		end
		Kit.volume(m, "pavBand", Kit.obb(x, z, w - 3, l - 3, yaw), soffit + 2.5, soffit + 2.7)
		Kit.volume(m, "pavDark", Kit.obb(x, z, w - 2.8, l - 2.8, yaw), soffit + 2.7, soffit + 3)
	end
	for i, e in Kit.edges(body) do
		Kit.on(m, "led", e, -over * 0.5, e.L + over * 0.5, soffit - 0.05, soffit, over * 0.55, over * 0.55 + 0.06)
		local n = math.max(2, math.floor(e.L / 3.2 + 0.5))
		local s = e.L / n
		for k = 0, n - 1 do
			local t = k * s
			local r = (k + i) % 4
			if r == 0 or n <= 2 and k == 0 then
				Kit.on(m, "pavWall", e, t, t + s, 0, soffit, -0.25, 0)
				if s > 2.4 then
					for q = 0, 2 do
						Kit.on(m, "mullion", e, t + s * 0.3 + q * 0.45, t + s * 0.3 + q * 0.45 + 0.16, 0.3, soffit - 0.2, 0, 0.03)
					end
				end
			elseif r == 1 then
				for q = 0, 4 do
					Kit.on(m, "timber", e, t + 0.2 + q * 0.32, t + 0.3 + q * 0.32, 0.05, soffit, 0, 0.28)
				end
			else
				Kit.on(m, "charcoal", e, t - 0.05, t + 0.05, 0, soffit, -0.25, 0.02)
				Kit.on(m, "charcoal", e, t, t + s, 2.5, 2.6, -0.25, 0)
			end
		end
		for _, t in { 0, e.L } do
			Kit.on(m, "pavWall", e, math.max(0, t - 0.6), math.min(e.L, t + 0.6), 0, soffit, -0.4, 0.02)
		end
	end
end

local function openCanopy(parent: Instance, x: number, z: number, w: number, l: number)
	local m = Kit.model(parent, "EscalatorCanopy")
	local H = 5.6
	for _, sx in { -0.42, -0.14, 0.14, 0.42 } do
		for _, sz in { -0.38, 0.38 } do
			Kit.block(m, "pavWall", 0.9, H, 0.9, x + sx * w, H / 2, z + sz * l)
		end
	end
	Kit.block(m, "pavDark", w, 0.3, l, x, H + 0.15, z)
	Kit.block(m, "pavBand", w - 0.1, 0.25, l - 0.1, x, H + 0.42, z)
	Kit.block(m, "pavDark", w, 0.4, l, x, H + 0.75, z)
	for _, s in { -1, 1 } do
		for i = -1.5, 1.5 do
			for k = -1.5, 1.5 do
				Kit.block(m, "skylight", 2.1, 0.12, 2.6, x + s * w * 0.25 + i * 2.7, H + 1, z + k * 3.4)
			end
		end
		-- escalator well going down to the covered mall level
		Kit.block(m, "glassDark", w * 0.32, 0.1, 6, x + s * w * 0.21, 0.08, z)
		Kit.block(m, "balustrade", w * 0.32, 1.1, 0.08, x + s * w * 0.21, 0.55, z - 3)
		Kit.block(m, "balustrade", w * 0.32, 1.1, 0.08, x + s * w * 0.21, 0.55, z + 3)
		for _, o in { -1.4, 1.4 } do
			Kit.block(m, "charcoal", w * 0.32, 0.9, 0.35, x + s * w * 0.21, 0.4, z + o)
		end
	end
end

-- Low triangulated glass dome on a white stone kerb.
local function skylight(parent: Instance, ring0: Kit.Ring)
	local m = Kit.model(parent, "Skylight")
	local ring = Kit.oriented(ring0)
	local cx, cz = 0, 0
	for _, p in ring do
		cx += p[1] / #ring
		cz += p[2] / #ring
	end
	local kerb, outer = 0.5, {}
	for _, e in Kit.edges(ring) do
		Kit.on(m, "kerbWhite", e, -0.3, e.L + 0.3, 0, kerb, -0.55, 0)
		local n = math.max(1, math.floor(e.L / 3.4 + 0.5))
		Kit.uprights(m, "charcoal", e, 1.6, 0.03, 0, kerb + 0.01, -0.5, 0.01)
		for k = 0, n - 1 do
			table.insert(outer, Kit.at(e, k * e.L / n, kerb, -0.5))
		end
	end
	Kit.volume(m, "glassDark", Kit.offset(ring, -0.5), 0.05, 0.2)
	local c = Vector3.new(cx, 0, cz)
	local function pull(p: Vector3, f: number, y: number): Vector3
		return Vector3.new(c.X + (p.X - c.X) * f, y, c.Z + (p.Z - c.Z) * f)
	end
	local n = #outer
	local inner = {}
	for i = 1, n do
		local mid = (outer[i] + outer[i % n + 1]) / 2
		inner[i] = pull(mid, 0.52, 1.05 + 0.3 * hash(mid.X, mid.Z))
	end
	local top = Vector3.new(cx, 1.55, cz)
	for i = 1, n do
		local j = i % n + 1
		Kit.tri(m, "skylight", outer[i], outer[j], inner[i], 0.06)
		Kit.tri(m, "skylight", outer[j], inner[j], inner[i], 0.06)
		Kit.tri(m, "skylight", inner[i], inner[j], top, 0.06)
		Kit.bar(m, "mullion", outer[i], inner[i], 0.08)
		Kit.bar(m, "mullion", outer[j], inner[i], 0.08)
		Kit.bar(m, "mullion", inner[i], inner[j], 0.08)
		Kit.bar(m, "mullion", inner[i], top, 0.08)
	end
end

local function tree(parent: Instance, x: number, z: number, boxed: boolean, s: number)
	local y = if boxed then 0.6 else 0
	if boxed then
		Kit.block(parent, "planter", 1.45, 0.7, 1.45, x, 0.35, z)
		Kit.block(parent, "mulch", 1.25, 0.04, 1.25, x, 0.71, z)
	end
	local h = 2.1 * s
	Kit.block(parent, "trunk", 0.16, h + 1.2, 0.16, x, y + (h + 1.2) / 2, z, hash(x, z) * 90)
	-- dense oval crown, wider at the bottom, built from overlapping tufts
	local top = 3.6 * s
	for i = 0, 6 do
		local f = i / 6
		local r = (1.55 - 0.85 * f * f) * s * (0.85 + 0.3 * hash(x + i, z))
		local a = i * 2.4 + hash(x, z) * 6
		local o = (0.62 - 0.45 * f) * s
		local d = r * 1.15
		Kit.shape(parent, if i % 2 == 0 then "leaves" else "leavesDark", Enum.PartType.Ball, Vector3.new(d, d, d),
			CFrame.new(Kit.v3(x + math.cos(a) * o, y + h + 0.35 * s + f * top * 0.8, z + math.sin(a) * o)) * CFrame.Angles(a, a * 2, 0))
	end
end

-- 4.8 m light column: thick lower shaft, slim upper shaft with four tiers of spotlights.
local function lamp(parent: Instance, x: number, z: number, yaw: number?)
	local m = Kit.model(parent, "Lamp")
	Kit.block(m, "lamp", 0.42, 0.08, 0.42, x, 0.07, z, yaw)
	Kit.block(m, "lamp", 0.22, 2.55, 0.22, x, 1.35, z, yaw)
	Kit.block(m, "lamp", 0.15, 1.7, 0.15, x, 3.4, z, yaw)
	Kit.block(m, "lamp", 0.2, 0.6, 0.2, x, 4.5, z, yaw)
	for i = 0, 3 do
		Kit.block(m, "lamp", 0.5, 0.13, 0.13, x, 2.87 + i * 0.31, z, yaw)
		Kit.block(m, "lit", 0.4, 0.03, 0.09, x, 2.795 + i * 0.31, z, yaw)
	end
end

local function lampLine(parent: Instance, x0: number, z0: number, x1: number, z1: number, spacing: number)
	local L = math.sqrt((x1 - x0) ^ 2 + (z1 - z0) ^ 2)
	local n = math.floor(L / spacing)
	local yaw = math.deg(math.atan2(z1 - z0, x1 - x0))
	for i = 0, n do
		lamp(parent, x0 + (x1 - x0) * i / n, z0 + (z1 - z0) * i / n, yaw)
	end
end

local function bollard(parent: Instance, x: number, z: number, yaw: number?)
	local a = math.rad(yaw or 0)
	for _, s in { -0.13, 0.13 } do
		Kit.block(parent, "lamp", 0.06, 1.15, 0.17, x + math.cos(a) * s, 0.575, z + math.sin(a) * s, yaw)
	end
	Kit.block(parent, "lamp", 0.32, 0.07, 0.17, x, 1.12, z, yaw)
	Kit.block(parent, "lit", 0.18, 0.02, 0.1, x, 1.075, z, yaw)
end

local function bench(parent: Instance, x: number, z: number, yaw: number)
	Kit.block(parent, "charcoal", 1.7, 0.36, 0.6, x, 0.2, z, yaw)
	Kit.block(parent, "bench", 2, 0.08, 0.8, x, 0.42, z, yaw)
end

local function bin(parent: Instance, x: number, z: number, yaw: number)
	Kit.block(parent, "lamp", 0.7, 1.05, 0.5, x, 0.525, z, yaw)
	Kit.block(parent, "fascia", 0.6, 0.6, 0.52, x, 0.4, z, yaw)
end

local function totem(parent: Instance, x: number, z: number, yaw: number)
	Kit.block(parent, "lamp", 0.9, 0.1, 0.35, x, 0.05, z, yaw)
	Kit.block(parent, "lamp", 0.8, 2.6, 0.16, x, 1.4, z, yaw)
	Kit.block(parent, "screen", 0.68, 1.4, 0.18, x, 1.85, z, yaw)
end

-- Mechanical kiosk: dark ashlar base, louvred top, overhanging cap.
local function vent(parent: Instance, x: number, z: number, w: number, l: number, h: number, yaw: number?)
	Kit.block(parent, "ventStone", w, h * 0.5, l, x, h * 0.25, z, yaw)
	Kit.block(parent, "charcoal", w - 0.15, h * 0.5, l - 0.15, x, h * 0.75, z, yaw)
	local n = math.floor(h * 0.5 / 0.28)
	for i = 1, n do
		Kit.block(parent, "fascia", w, 0.07, l, x, h * 0.5 + i * 0.28 - 0.1, z, yaw)
	end
	Kit.block(parent, "pavBand", w + 0.3, 0.14, l + 0.3, x, h + 0.07, z, yaw)
end

function Street.build(parent: Instance, site: any)
	local pav = Kit.model(parent, "Pavilions")
	-- central garden: two mirrored rows of four; the second in each row is an open escalator canopy
	for _, s in { -1, 1 } do
		pavilion(pav, -57, s * 26.5, 32, 17.5, 0, 5.2)
		openCanopy(pav, -21, s * 26.5, 28, 17)
		pavilion(pav, 9.4, s * 26.5, 23, 17.5, 0, 5.2)
		pavilion(pav, 57.1, s * 26.5, 31, 17.5, 0, 5.2)
	end
	for _, p in site.pavilions do
		local central = p[1] > -80 and p[1] < 80 and math.abs(p[2]) > 15 and math.abs(p[2]) < 40
		if not central then
			local big = math.max(p[3], p[4]) > 20 and p[1] < -300
			pavilion(pav, p[1], p[2], p[3], p[4], p[5], if big then 4.2 else 3.4, big)
		end
	end

	local sky = Kit.model(parent, "Skylights")
	for _, r in site.skylights do
		skylight(sky, r)
	end

	local trees = Kit.model(parent, "Planting")
	-- the boxed magnolia row on the garden axis
	local xs = {}
	for i = 0, 10 do
		table.insert(xs, -76 + i * 4.5)
	end
	for _, x in { -21, -13.5 } do
		table.insert(xs, x)
	end
	for i = 0, 5 do
		table.insert(xs, -3 + i * 4.3)
	end
	for i = 0, 11 do
		table.insert(xs, 27.5 + i * 4.25)
	end
	for i, x in xs do
		tree(trees, x, 0, true, 0.95 + 0.12 * hash(x, 1))
		local nx = xs[i + 1]
		if nx and nx - x < 5 then
			for _, o in { 0.36, 0.64 } do
				Kit.block(trees, "hedge", 1.1, 0.5, 1, x + (nx - x) * o, 0.27, 0)
			end
		end
	end
	for _, t in site.trees do
		local axis = math.abs(t[2]) < 4 and t[1] > -90 and t[1] < 100
		if not axis then
			local spine = math.abs(t[2]) < 4
			tree(trees, t[1], t[2], not spine and hash(t[1], t[2]) > 0.45, 1 + 0.25 * hash(t[2], t[1]))
			if spine then
				Kit.block(trees, "hedge", 2.4, 0.8, 1, t[1], 0.42, t[2] + 2.2)
				Kit.block(trees, "hedge", 2.4, 0.8, 1, t[1], 0.42, t[2] - 2.2)
			end
		end
	end

	for _, t in site.lowTrees do
		local low = Kit.model(trees, "LowerTree")
		tree(low, t[1], t[2], false, 1.1 + 0.3 * hash(t[1], t[2]))
		low:PivotTo(low:GetPivot() - Vector3.yAxis * 6.9 * M)
	end

	local lamps = Kit.model(parent, "Lighting")
	for _, z in { -4.7, 4.7 } do
		lampLine(lamps, -290, z, -94, z, 11)
		lampLine(lamps, 104, z, 258, z, 10.5)
	end
	for _, z in { -37.5, 37.5 } do
		lampLine(lamps, -92, z, 92, z, 12)
	end
	lampLine(lamps, -308, 14, -390, 96, 12) -- along E and F
	lampLine(lamps, -418, 42, -341, -36, 12) -- along G and H
	lampLine(lamps, 268, -22, 345, -98, 12) -- along L
	lampLine(lamps, 284, -5, 352, -72, 12)
	lampLine(lamps, 268, 8, 336, 66, 12) -- toward block A
	for i = 0, 26 do
		local x = -72 + i * 5.6
		for _, z in { -4.5, 4.5 } do
			bollard(lamps, x, z, 90)
		end
	end
	for i = 0, 9 do
		bollard(lamps, -396 + i * 4.6, 70 - i * 4.6, 45)
	end

	local f = Kit.model(parent, "Furniture")
	for _, b in {
		{ -318, 12, 45 }, { -322, 16, 45 }, { -328, 2.5, -43 }, { -331.5, 5.8, -43 },
		{ 275, 1.5, 0 }, { 279, 1.5, 0 }, { 283, 1.5, 0 }, { 300, 14, 0 }, { 306, 14, 0 },
		{ -60, 44, 0 }, { -20, 44, 0 }, { 30, 44, 0 }, { -60, -44, 0 }, { -20, -44, 0 }, { 30, -44, 0 },
	} do
		bench(f, b[1], b[2], b[3])
	end
	for _, b in { { -300, 5, 0 }, { -262, -4, 0 }, { -152, 4.4, 0 }, { -2, 4.4, 0 }, { 99, 5, 0 }, { 152, 4.4, 0 }, { 262, 4, 0 }, { -404, 88, 45 } } do
		bin(f, b[1], b[2], b[3])
	end
	for _, b in { { -300, 22, 45 }, { -213, 4.4, 90 }, { 97, 5.6, 90 }, { 154, 5, 90 }, { 190, 8, 90 }, { 262, -10, 90 } } do
		totem(f, b[1], b[2], b[3])
	end
	vent(f, -285, 0, 4, 6, 4.6)
	vent(f, 147, 0, 4.5, 6, 3.8)
	for i = 0, 2 do
		vent(f, 134, 17 + i * 6, 2.8, 2.8, 3.7)
	end
	for _, h in { { 112, 5.6 }, { 160, 5.6 }, { 226, 5 }, { -430, 96 } } do
		Kit.shape(f, "hydrant", Enum.PartType.Cylinder, Vector3.new(1.2, 0.32, 0.32), CFrame.new(Kit.v3(h[1], 0.6, h[2])) * CFrame.Angles(0, 0, math.pi / 2))
	end
	-- fountain court: rim and two rows of jets on the traced pool in front of block I
	for i = 0, 7 do
		local t = (i - 3.5) * 1.5
		for _, s in { -1.6, 1.6 } do
			local x, z = -336.3 + t * 0.735 + s * 0.678, -1.5 - t * 0.678 + s * 0.735
			Kit.shape(f, "balustrade", Enum.PartType.Cylinder, Vector3.new(0.7, 0.07, 0.07), CFrame.new(Kit.v3(x, 0.4, z)) * CFrame.Angles(0, 0, math.pi / 2))
		end
	end
	-- white perforated dome over the eastern mall entrance: 16 m across, 9.5 m high
	local dome = Kit.model(parent, "LatticeDome")
	local cx, cz, R = 356, -54.5, 8.3
	Kit.shape(dome, "glassDark", Enum.PartType.Ball, Vector3.new(R * 1.9, R * 1.9, R * 1.9), CFrame.new(Kit.v3(cx, 1.2, cz)))
	local function P(a: number, h: number): Vector3
		return Vector3.new(cx + math.cos(a) * math.cos(h) * R, 1.2 + math.sin(h) * R, cz + math.sin(a) * math.cos(h) * R)
	end
	local rows, cols = 6, 16
	for r = 0, rows - 1 do
		local h0, h1 = -0.12 + (r / rows) * 1.62, -0.12 + ((r + 1) / rows) * 1.62
		for c = 0, cols - 1 do
			local a = (c + (r % 2) * 0.5) * 2 * math.pi / cols
			local da = math.pi / cols
			Kit.bar(dome, "dome", P(a, h0), P(a + da, h1), 0.34, 0.2)
			Kit.bar(dome, "dome", P(a, h0), P(a - da, h1), 0.34, 0.2)
			Kit.bar(dome, "dome", P(a - da, h1), P(a + da, h1), 0.3, 0.2)
		end
	end
end

return Street
