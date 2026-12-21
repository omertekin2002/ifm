--!strict
-- Buildings made from parts: office blocks A-N, Kuveyt Türk, and the podiums of the Halk and Vakıf towers.
-- Footprints come from the architects' landscape plan, tower positions from the satellite image corrected for lean,
-- levels from the parcel 3328/2 section and the façade elevations, façade rhythm from the site videos.
-- Heights are metres above the plaza (+83.90). Buildings continue down to the lower level at -6.9.

local Kit = require(script.Parent.Kit)
local on, band, uprights, edges, volume, obb, offset = Kit.on, Kit.band, Kit.uprights, Kit.edges, Kit.volume, Kit.obb, Kit.offset
local Blocks = {}
local LOW = -7

type Ring = Kit.Ring
type Edge = Kit.Edge

-- Storey below the plaza, visible from the ring road and the sunken gardens.
local function basement(m: Instance, ring: Ring, pier: string, bay: number)
	volume(m, "shop", offset(ring, -0.6), LOW, 0)
	for _, e in edges(ring) do
		if e.L > 4 then
			uprights(m, pier, e, bay, 1.1, LOW, 0, -0.6, 0.3)
			band(m, pier, e, -1.1, 0, -0.6, 0.35)
		end
	end
end

local function rosette(m: Instance, e: Edge, t: number, y: number, d: number, r: number, key: string)
	for i = 0, 4 do
		local a = i * math.pi / 5
		local p = Kit.at(e, t, y, d)
		local u = Vector3.new(e.ux, 0, e.uz) * math.cos(a) * r + Vector3.yAxis * math.sin(a) * r
		Kit.bar(m, key, p - u, p + u, 0.16, 0.16)
	end
end

-- Flat-topped hexagon strapwork over dark marble (entrance jambs of D/E/F, passage of block A).
local function hexPanel(m: Instance, e: Edge, t0: number, t1: number, y0: number, y1: number, d: number, strap: string, back: string)
	on(m, back, e, t0, t1, y0, y1, d - 0.12, d)
	local s = 1.6
	local cols = math.max(1, math.floor((t1 - t0) / s + 0.3))
	local w = (t1 - t0) / cols
	local rows = math.floor((y1 - y0) / w)
	local h = (y1 - y0) / rows
	for r = 0, rows - 1 do
		for c = 0, cols - 1 do
			local cx, cy = t0 + (c + 0.5) * w, y0 + (r + 0.5) * h
			local v = {}
			for i = 0, 5 do
				local a = i * math.pi / 3
				v[i + 1] = Kit.at(e, cx + math.cos(a) * w * 0.44, cy + math.sin(a) * h * 0.44, d + 0.05)
			end
			for i = 1, 6 do
				Kit.bar(m, strap, v[i], v[i % 6 + 1], 0.2, 0.12)
			end
			on(m, strap, e, cx - 0.13, cx + 0.13, cy - h * 0.38, cy + h * 0.38, d, d + 0.08)
			on(m, strap, e, cx - w * 0.38, cx + w * 0.38, cy - 0.13, cy + 0.13, d, d + 0.08)
		end
	end
end

-- Clears an opening in façade trim that was already built: uprights are cut back to start above it, bands are split.
local function cut(m: Instance, e: Edge, t0: number, t1: number, h: number)
	local M = Kit.M
	for _, p in m:GetChildren() do
		if p:IsA("Part") and math.abs(p.CFrame.RightVector:Dot(Vector3.new(e.ux, 0, e.uz))) > 0.999 and p.CFrame.UpVector.Y > 0.999 then
			local rel = p.Position / M - Vector3.new(e.x, 0, e.z)
			local t, d = rel.X * e.ux + rel.Z * e.uz, rel.X * e.nx + rel.Z * e.nz
			local w, tall, deep = p.Size.X / M, p.Size.Y / M, p.Size.Z / M
			local a, b, y0, y1 = t - w / 2, t + w / 2, rel.Y - tall / 2, rel.Y + tall / 2
			if d + deep / 2 > 0.05 and d + deep / 2 < 4 and d - deep / 2 > -1.6 and b > t0 and a < t1 and y0 >= -0.05 and y0 < h then
				local function piece(q0: number, q1: number, r0: number, r1: number)
					if q1 - q0 > 0.05 and r1 - r0 > 0.05 then
						local c = p:Clone()
						c.Size = Vector3.new((q1 - q0) * M, (r1 - r0) * M, p.Size.Z)
						c.CFrame = p.CFrame.Rotation + Kit.at(e, (q0 + q1) / 2, (r0 + r1) / 2, d) * M
						c.Parent = m
					end
				end
				piece(a, math.min(b, t0), y0, y1)
				piece(math.max(a, t1), b, y0, y1)
				piece(math.max(a, t0), math.min(b, t1), math.max(y0, h), y1)
				p:Destroy()
			end
		end
	end
end

-- Stone-framed entrance: frame, dark curtain wall, glass canopy on brackets, two doors.
local function portal(m: Instance, e: Edge, t: number, w: number, h: number, key: string, o: any?)
	local opt = o or {}
	local fw = opt.frame or 1.6
	local y0 = opt.y0 or 0
	cut(m, e, t - w / 2, t + w / 2, h)
	on(m, key, e, t - w / 2, t - w / 2 + fw, y0, h, 0, 1.2)
	on(m, key, e, t + w / 2 - fw, t + w / 2, y0, h, 0, 1.2)
	on(m, key, e, t - w / 2 + fw, t + w / 2 - fw, h - fw, h, 0, 1.2)
	on(m, "glassDark", e, t - w / 2 + fw, t + w / 2 - fw, y0, h - fw, 0, 0.25)
	local iw = w - 2 * fw
	for i = 1, math.max(1, math.floor(iw / 1.6)) do
		local x = t - iw / 2 + i * iw / (math.max(1, math.floor(iw / 1.6)) + 1)
		on(m, "mullion", e, x - 0.04, x + 0.04, y0, h - fw, 0.25, 0.33)
	end
	if opt.hex then
		hexPanel(m, e, t - w / 2 + fw + 0.1, t - w / 2 + fw + 2.4, y0, h - fw, 0.5, "greige", "marbleDark")
		hexPanel(m, e, t + w / 2 - fw - 2.4, t + w / 2 - fw - 0.1, y0, h - fw, 0.5, "greige", "marbleDark")
	end
	if opt.canopy ~= false then
		on(m, "balustrade", e, t - iw / 2, t + iw / 2, y0 + 5.9, y0 + 6.05, 0.3, 3.2)
		uprights(m, "charcoal", { x = e.x + e.ux * (t - iw / 2), z = e.z + e.uz * (t - iw / 2), ux = e.ux, uz = e.uz, nx = e.nx, nz = e.nz, L = iw, a = 0, b = 0 }, 1.8, 0.1, y0 + 5.65, y0 + 5.9, 0.3, 3.1)
	end
	for _, s in { -1, 1 } do
		local x = t + s * math.min(2.2, iw / 4)
		on(m, "shop", e, x - 1.3, x + 1.3, y0, y0 + 3.6, 0.25, 0.7)
		on(m, "latticeGold", e, x - 1.4, x + 1.4, y0 + 3.6, y0 + 3.85, 0.25, 0.75)
		on(m, "latticeGold", e, x - 0.06, x + 0.06, y0, y0 + 3.6, 0.7, 0.76)
	end
	if opt.rosettes then
		for _, s in { -1, 1 } do
			rosette(m, e, t + s * (w / 2 - fw / 2), h - fw / 2, 1.28, fw * 0.36, "marbleDark")
		end
	end
end

-- Flat oversailing roof slab above a dark recessed storey.
local function crown(m: Instance, ring: Ring, y: number, o: any)
	volume(m, "charcoal", offset(ring, -1.8), y, y + o.gap)
	for _, e in edges(offset(ring, -1.8)) do
		uprights(m, o.key, e, 4.5, 0.4, y, y + o.gap, 0, 0.3)
	end
	volume(m, o.key, offset(ring, o.over), y + o.gap, y + o.gap + 0.9)
	-- plant boxes behind the parapet
	local cx, cz = 0, 0
	for _, p in ring do
		cx += p[1] / #ring
		cz += p[2] / #ring
	end
	local a, b = ring[1], ring[2]
	Kit.block(m, "roofPlant", 9, 2.4, 7, cx, y + o.gap + 2.1, cz, math.deg(math.atan2(b[2] - a[2], b[1] - a[1])))
end

-- Stone picture-frame grid with storeys grouped in twos (blocks G, H, I, J).
local function gridTower(m: Instance, ring: Ring, y0: number, y1: number, o: any)
	local g = offset(ring, -0.7)
	volume(m, o.glass or "glass", g, y0, y1)
	local n = o.storeys
	local fh = (y1 - y0 - 1.4) / n
	for i, e in edges(ring) do
		if o.slot and o.slot[i] then
			-- one full-height glass strip instead of the grid
			local s = o.slot[i]
			on(m, o.slotGlass or "glassBlue", e, s[1], s[2], y0, y1, -0.7, -0.35)
		end
		uprights(m, o.key, e, o.bay, o.pier or 0.7, y0, y1, -0.7, 0.1)
		uprights(m, o.thin or o.key, e, o.bay / 3, 0.28, y0, y1, -0.7, -0.15)
		on(m, o.key, e, 0, 1.2, y0, y1, -0.7, 0.14)
		on(m, o.key, e, e.L - 1.2, e.L, y0, y1, -0.7, 0.14)
		band(m, o.key, e, y0, y0 + 0.9, -0.7, 0.16)
		band(m, o.key, e, y1 - 1.2, y1, -0.7, 0.16)
		for k = 1, n - 1 do
			local y = y0 + 0.9 + k * fh
			local strong = if o.group then o.group(n - k) else k % 2 == 0
			if strong then
				band(m, o.key, e, y - 0.55, y + 0.55, -0.7, 0.12)
			else
				band(m, "spandrel", e, y - 0.3, y + 0.3, -0.7, -0.3)
			end
		end
	end
	crown(m, ring, y1, { gap = o.gap or 3, over = o.over or 1.6, key = o.key })
end

-- Dark curtain wall with close mullions and pale spandrel strips (towers D, E, F).
local function darkTower(m: Instance, ring: Ring, y0: number, y1: number, storeys: number)
	volume(m, "glassBlue", offset(ring, -1.2), y0, y0 + 3.6)
	volume(m, "glassDark", ring, y0 + 3.6, y1)
	local fh = (y1 - y0 - 3.6) / storeys
	for _, e in edges(ring) do
		uprights(m, "mullion", e, 1.5, 0.12, y0 + 3.6, y1, 0, 0.32)
		band(m, "white", e, y0 + 3.4, y0 + 4.1, -0.4, 0.5)
		for k = 1, storeys - 1 do
			local y = y0 + 3.6 + k * fh
			band(m, "greige", e, y - 0.14, y + 0.14, 0, 0.2)
		end
		band(m, "white", e, y1 - 0.9, y1, -0.4, 0.7)
	end
	volume(m, "glassDark", offset(ring, -3), y1, y1 + 3.4)
	volume(m, "white", offset(ring, -1.6), y1 + 3.4, y1 + 4.3)
end

-- Two-storey shops, dark canopy at 10 m, white fins above, oversailing eave (podiums of H, I/J, K/L, B/C).
local function finPodium(m: Instance, ring: Ring, H: number, o: any)
	basement(m, ring, o.pier, 9)
	volume(m, "glass", offset(ring, -0.3), 0, H - 0.5)
	volume(m, "roof", offset(ring, 0.2), H - 0.5, H + 0.05)
	for _, e in edges(ring) do
		if e.L > 2 then
			local n = math.max(1, math.floor(e.L / 9 + 0.5))
			local s = e.L / n
			for i = 0, n do
				local t = i * s
				for _, d in { -0.75, 0.75 } do -- paired pilasters
					local c = math.clamp(t + d, 0.3, e.L - 0.3)
					on(m, o.pier, e, c - 0.3, c + 0.3, 0, 10, -0.3, 0.75)
				end
				on(m, "mauve", e, math.max(0, t - 0.5), math.min(e.L, t + 0.5), 0, 10, -0.3, 0.4)
				if i < n and e.L > 5 then
					local a, b = t + 1.1, t + s - 1.1
					on(m, "shop", e, a, b, 0.1, 3.7, -0.3, 0)
					for q = 1, 2 do
						on(m, "charcoal", e, a + (b - a) * q / 3 - 0.05, a + (b - a) * q / 3 + 0.05, 0, 3.7, 0, 0.08)
					end
					on(m, "fascia", e, a, b, 3.7, 4.8, -0.3, 0.3)
					on(m, "grille", e, a, b, 4.9, 5.6, -0.3, 0.12)
					on(m, "grille", e, a, b, 9, 9.7, -0.3, 0.12)
					for q = 0, math.floor((b - a) / 0.9) do
						local x = a + 0.45 + q * 0.9
						if x < b then
							on(m, "charcoal", e, x - 0.12, x + 0.12, 5, 5.5, 0.12, 0.15)
						end
					end
					on(m, "mullion", e, (a + b) / 2 - 0.06, (a + b) / 2 + 0.06, 5.6, 9, -0.3, 0.05)
				end
			end
			band(m, "canopy", e, 10, 10.7, -0.3, 3)
			on(m, "led", e, 0.4, e.L - 0.4, 9.94, 10, 1.6, 1.7)
			local top = H - 0.9
			uprights(m, o.fin, e, o.spacing or 1.7, 0.42, 10.7, top, -0.3, 0.85)
			local midY = 10.7 + (top - 10.7) * 0.36
			band(m, o.fin, e, midY - 0.35, midY + 0.35, -0.3, 0.35)
			band(m, "spandrel", e, midY + (top - midY) * 0.5 - 0.2, midY + (top - midY) * 0.5 + 0.2, -0.3, 0)
			band(m, "canopy", e, top, H, -0.3, 2.8)
		end
	end
end

local function longest(ring: Ring, nx: number, nz: number): Edge
	-- the longest edge facing roughly the given direction
	local best, score = nil, -math.huge
	for _, e in edges(ring) do
		local f = e.nx * nx + e.nz * nz
		if f > 0.8 and e.L > score then
			best, score = e, e.L
		end
	end
	assert(best)
	return best
end

local D45 = math.sqrt(0.5)

local function blockG(parent: Instance)
	local m = Kit.model(parent, "Block_G")
	local ring = { { -383, -10.5 }, { -408, -36.8 }, { -464.3, 20.5 }, { -452, 32.7 }, { -425.7, 32.7 } }
	basement(m, ring, "white", 9)
	volume(m, "glass", offset(ring, -0.7), 0, 31)
	volume(m, "lawn", offset(ring, -1.5), 31, 31.4)
	for _, e in edges(ring) do
		local n = math.max(1, math.floor(e.L / 8.6 + 0.5))
		local s = e.L / n
		for i = 0, n do
			local t = math.clamp(i * s, 0.8, e.L - 0.8)
			on(m, "white", e, t - 0.8, t + 0.8, 0, 32, -0.7, 0.25)
		end
		for i = 0, n - 1 do
			local a, b = i * s + 0.8, (i + 1) * s - 0.8
			on(m, "shop", e, a, b, 0, 4.2, -0.7, -0.4)
			for _, y in { 4.2, 8.1 } do -- interlaced ornament bands
				on(m, "grille", e, a, b, y, y + 1, -0.7, -0.1)
				for q = 0, math.floor((b - a) / 1.1) - 1 do
					on(m, "charcoal", e, a + 0.3 + q * 1.1, a + 0.75 + q * 1.1, y + 0.25, y + 0.75, -0.1, -0.06)
				end
			end
			for q = 1, 2 do -- two thin piers split each bay into three windows
				local x = a + (b - a) * q / 3
				on(m, "white", e, x - 0.35, x + 0.35, 10.7, 31, -0.7, 0)
				on(m, "charcoal", e, x - 0.05, x + 0.05, 0, 8, -0.4, -0.3)
			end
		end
		band(m, "taupe", e, 9.6, 10.6, -0.7, 3.2)
		on(m, "led", e, 0.4, e.L - 0.4, 9.54, 9.6, 1.8, 1.9)
		for _, y in { 14.9, 19.2 } do
			band(m, "white", e, y - 0.45, y + 0.45, -0.7, -0.15)
		end
		band(m, "white", e, 23.2, 24.4, -0.7, 0.7)
		band(m, "white", e, 30.8, 32, -0.7, 0.4)
		band(m, "balustrade", e, 32, 32.9, -0.3, -0.2)
	end
	local face = longest(ring, D45, D45)
	portal(m, face, face.L * 0.36, 13, 14.5, "marbleGrey", { frame = 2.4, rosettes = true })
	local tower = obb(-409.9, -7.9, 34.6, 53.5, 44.5)
	volume(m, "glassWaist", offset(tower, -1), 31.4, 35.8)
	gridTower(m, tower, 35.8, 75.4, { storeys = 9, bay = 4.8, key = "cream", pier = 0.9, group = function(k)
		return k % 3 ~= 1
	end, gap = 3.6, over = 0.4 })
end

local function blockH(parent: Instance)
	local m = Kit.model(parent, "Block_H")
	local ring = { { -304, -95.5 }, { -330, -119.5 }, { -389.8, -59.3 }, { -364, -33.6 } }
	finPodium(m, ring, 23, { pier = "white", fin = "white", spacing = 1.9 })
	-- two offset slabs, white in front and taupe behind, split by green glass balconies
	local white = obb(-364.5, -58.5, 34, 23, 45)
	local grey = obb(-339, -84, 36, 27, 45)
	local link = obb(-352.5, -70.5, 31, 12, 45)
	for _, r in { white, grey } do
		volume(m, "glassWaist", offset(r, -1), 23, 27.2)
	end
	volume(m, "glassGreen", link, 23, 110)
	volume(m, "white", offset(link, 0.8), 110, 111)
	for _, e in edges(link) do
		for k = 0, 18 do
			band(m, "balustrade", e, 28 + k * 4.35, 29.1 + k * 4.35, 0, 0.6)
			band(m, "white", e, 27.6 + k * 4.35, 28 + k * 4.35, 0, 0.7)
		end
	end
	gridTower(m, white, 27.2, 111, { storeys = 19, bay = 3.6, key = "white", pier = 0.6 })
	gridTower(m, grey, 27.2, 106, { storeys = 18, bay = 4.5, key = "taupe", pier = 0.9 })
	local face = longest(ring, D45, D45)
	portal(m, face, face.L * 0.5, 12, 15, "marbleGrey", { frame = 2 })
end

local function blocksIJ(parent: Instance)
	local m = Kit.model(parent, "Blocks_I_J")
	local ring = { { -324.3, -41 }, { -296.1, -13 }, { -189, -13 }, { -189, -76.5 }, { -223.6, -76.5 }, { -223.6, -34 }, { -255.3, -34 }, { -269.3, -47.8 }, { -262.3, -56.7 }, { -286, -79.5 } }
	finPodium(m, ring, 23, { pier = "white", fin = "white", spacing = 1.5 })
	local I = obb(-290.5, -51, 36.6, 58, 44)
	local J = obb(-205.3, -50.5, 36.8, 59, 0)
	for _, r in { I, J } do
		volume(m, "glassWaist", offset(r, -1), 23, 27.3)
	end
	local pairsFromTop = function(k) -- three storeys at the top, then pairs
		return k >= 3 and (k - 3) % 2 == 0
	end
	gridTower(m, I, 27.3, 84.5, { storeys = 13, bay = 2.65, key = "greige", pier = 0.6, group = pairsFromTop, over = 2 })
	gridTower(m, J, 27.3, 106.5, { storeys = 18, bay = 3, key = "greige", pier = 0.55, over = 2, slot = { [4] = { 4, 9 } } })
	-- triple portal of block I on the fountain court
	local face = longest(ring, -D45, D45)
	portal(m, face, face.L / 2, 13, 20, "greige", { frame = 2.5, canopy = true })
	for _, s in { -1, 1 } do
		portal(m, face, face.L / 2 + s * 10, 6.2, 15.5, "greige", { frame = 1.5, canopy = false })
	end
	-- stone portal on the shopping street
	local street = longest(ring, 0, 1)
	portal(m, street, 36, 9, 13, "stone", { frame = 1.8, rosettes = true })
end

-- D, E and F: one podium 33.2 m above the plaza carrying three dark towers.
local function blocksDEF(parent: Instance)
	local m = Kit.model(parent, "Blocks_D_E_F")
	local ring = { { -189.8, 10.4 }, { -295.5, 10.8 }, { -383.2, 101.5 }, { -357.4, 129.2 }, { -342.7, 129.2 }, { -270.5, 56.3 }, { -236.4, 56.3 }, { -236.4, 110.7 }, { -189.8, 110.7 } }
	basement(m, ring, "greige", 9.5)
	volume(m, "glass", offset(ring, -1.3), 0, 32)
	volume(m, "roof", offset(ring, 0.2), 32, 32.4)
	for _, e in edges(ring) do
		local n = math.max(1, math.floor(e.L / 9.5 + 0.5))
		local s = e.L / n
		local street = e.nz < -0.5 -- the two walked façades
		for i = 0, n do
			local t = math.clamp(i * s, 0.9, e.L - 0.9)
			on(m, "greige", e, t - 0.95, t + 0.95, 0, 15, -1.3, 0.2)
			on(m, "greige", e, t - 0.55, t + 0.55, 0, 15, 0.2, 0.75)
			if i < n then
				local a, b = i * s + 0.95, (i + 1) * s - 0.95
				on(m, "shop", e, a, b, 0.1, 3.7, -1.3, -1.05)
				for q = 1, 2 do
					on(m, "charcoal", e, a + (b - a) * q / 3 - 0.05, a + (b - a) * q / 3 + 0.05, 0, 3.7, -1.05, -0.95)
				end
				on(m, "fascia", e, a, b, 3.7, 4.9, -1.3, -0.5)
				on(m, "charcoal", e, a, b, 4.9, 5.7, -1.3, -0.8)
				if street then
					-- irregular metal lattice over the shopfront
					local r = Random.new(math.floor(e.x * 7 + i * 131))
					for _ = 1, 9 do
						local x0, x1 = a + r:NextNumber() * (b - a), a + r:NextNumber() * (b - a)
						local flip = r:NextNumber() > 0.5
						Kit.bar(m, "fascia", Kit.at(e, x0, if flip then 5.8 else 6 + r:NextNumber() * 2, -0.8), Kit.at(e, x1, if flip then 9.9 else 7.5 + r:NextNumber() * 2.3, -0.8), 0.1, 0.1)
					end
					on(m, "fascia", e, a, b, 9.9, 10.1, -1.3, -0.7)
				end
				on(m, "greige", e, (a + b) / 2 - 0.2, (a + b) / 2 + 0.2, 10.1, 15, -1.3, -0.5)
			end
		end
		band(m, "greige", e, 15, 15.9, -1.3, 1.5)
		-- upper order: deep tapered fins with a thinner one between
		uprights(m, "greige", e, s / 2, 0.75, 15.9, 31, -1.3, 0.8)
		uprights(m, "greige", e, s / 4, 0.3, 15.9, 31, -1.3, -0.2)
		band(m, "spandrel", e, 23.1, 23.6, -1.3, -0.7)
		band(m, "greige", e, 31, 33.2, -1.3, 2)
	end
	darkTower(m, { { -247.3 + 19.2, 17.1 }, { -207.6 + 19, 17.1 }, { -207.6 + 19, 75.8 }, { -247.3 + 19, 75.8 }, { -247.3 + 19, 36.3 } }, 33.2, 119.2, 19) -- D
	darkTower(m, { { -287, 14.7 }, { -256.9, 44.1 }, { -291.9, 79.6 }, { -321.8, 50 } }, 33.2, 71.9, 8) -- E
	darkTower(m, { { -338.4, 66.8 }, { -308.2, 96.2 }, { -335.5, 124 }, { -363.6, 124 }, { -379.2, 108.4 } }, 33.2, 71.9, 8) -- F
	volume(m, "glassBlue", { { -314.9, 57.1 }, { -292.4, 79.6 }, { -308.2, 96 }, { -331.3, 73.2 } }, 38, 64)
	-- entrances: spine entrance, E's north corner, F's west end
	local spine = longest(ring, 0, -1)
	portal(m, spine, 11, 12, 13.5, "marbleGrey", { frame = 1.3, hex = true })
	local diag = longest(ring, -D45, -D45)
	portal(m, diag, if diag.x > -330 then 13 else diag.L - 13, 17, 14, "marbleGrey", { frame = 1.3, hex = true })
	portal(m, diag, if diag.x > -330 then diag.L - 24 else 24, 13, 14, "marbleGrey", { frame = 1.3, hex = true })
end

local function blocksKL(parent: Instance)
	local m = Kit.model(parent, "Blocks_K_L")
	local ring = { { 236.2, -99.7 }, { 235.9, -9.4 }, { 255.8, -9.4 }, { 255.8, -53.8 }, { 317.9, -53.8 }, { 355, -91.4 }, { 348.7, -110.1 }, { 340, -105.3 }, { 328.7, -105.3 }, { 304.8, -81.8 }, { 256.6, -81.8 }, { 256.6, -99.7 } }
	finPodium(m, ring, 16, { pier = "taupe", fin = "white", spacing = 1.7 })
	-- K: white grid tower over a green glass storey
	local K = obb(245.9, -66, 18.5, 62, 0)
	volume(m, "glassGreen", offset(K, -0.8), 16, 20)
	gridTower(m, K, 20, 97, { storeys = 17, bay = 3.4, key = "white", pier = 0.7, glass = "glassGreen", over = 0.8 })
	-- L: stepped bands of fins and green glass
	local L = { { 257, -81.2 }, { 304.4, -81.2 }, { 328.2, -104.7 }, { 339, -104.6 }, { 353.6, -91 }, { 317.5, -54.4 }, { 257, -54.4 } }
	volume(m, "glassGreen", offset(L, -1.6), 16, 20)
	volume(m, "glassGreen", offset(L, -0.4), 20, 66)
	for _, e in edges(L) do
		if e.L > 4 then
			band(m, "mauve", e, 19.6, 20.6, -0.6, 1.4)
			band(m, "balustrade", e, 20.6, 21.7, 1.2, 1.3)
			uprights(m, "white", e, 1.75, 0.45, 20.6, 29.6, -0.4, 0.6)
			band(m, "white", e, 24.9, 25.3, -0.4, 0.2)
			band(m, "mauve", e, 29.6, 30.6, -0.6, 1)
			uprights(m, "mullion", e, 1.2, 0.08, 30.6, 56, -0.4, 0.1)
			for k = 1, 5 do -- staggered horizontal bars
				local y = 30.6 + k * 4.3
				local r = Random.new(k * 17 + math.floor(e.L))
				local a = r:NextNumber() * e.L * 0.5
				on(m, "greige", e, a, math.min(e.L, a + e.L * (0.35 + 0.3 * r:NextNumber())), y - 0.15, y + 0.15, -0.4, 0.4)
				band(m, "mullion", e, y - 0.05, y + 0.05, -0.4, 0.12)
			end
			band(m, "mauve", e, 56, 57, -0.6, 1)
			uprights(m, "white", e, 1.75, 0.45, 57, 65, -0.4, 0.5)
			band(m, "mauve", e, 65, 66.4, -0.6, 1.2)
		end
	end
	volume(m, "roof", L, 66, 66.3)
end

local function blockM(parent: Instance)
	local m = Kit.model(parent, "Block_M")
	local ring = { { 437.9, -142.8 }, { 379.2, -122 }, { 385.5, -103.6 }, { 444, -124.7 } }
	basement(m, ring, "white", 6)
	volume(m, "glassGreen", offset(ring, -0.5), 0, 49)
	for _, e in edges(ring) do
		if e.L < 30 then
			on(m, "mauve", e, 0, e.L, 10, 54, -0.5, 0.2) -- blank panelled end walls
			for k = 1, 9 do
				on(m, "taupe", e, 0, e.L, 10 + k * 4.4, 10.08 + k * 4.4, 0.2, 0.22)
			end
		else
			on(m, "mauve", e, 0, 1.6, 10, 54, -0.5, 0.7)
			on(m, "mauve", e, e.L - 1.6, e.L, 10, 54, -0.5, 0.7)
			band(m, "mauve", e, 53, 54, -0.5, 0.7)
			uprights(m, "greige", e, 1.3, 0.12, 11, 29, -0.5, 0.4)
			uprights(m, "white", e, 4.4, 0.9, 29.6, 33.6, -0.5, 0.3)
			uprights(m, "greige", e, 1.3, 0.12, 34.2, 49, -0.5, 0.4)
			uprights(m, "cream", e, 4.4, 0.8, 49, 53, -0.5, 0.3)
			for _, y in { 29, 33.6, 49 } do
				band(m, "mauve", e, y, y + 0.6, -0.5, 0.5)
			end
		end
		uprights(m, "white", e, 4.4, 1, 0, 9, -0.5, 0.4)
		band(m, "white", e, 9, 10.2, -0.5, 1.6)
		band(m, "balustrade", e, 10.2, 11.2, 1.4, 1.5)
	end
	volume(m, "charcoal", offset(ring, -3), 49, 53)
	volume(m, "mauve", offset(ring, 0.6), 53.6, 54.3)
end

local function blockN(parent: Instance)
	local m = Kit.model(parent, "Block_N")
	local ring = { { 459.6, -141.8 }, { 441.3, -135.4 }, { 455.1, -95.5 }, { 427.4, -49.5 }, { 443.5, -40.5 }, { 476.9, -93.9 } }
	basement(m, ring, "white", 6)
	volume(m, "glass", offset(ring, -0.7), 0, 35.6)
	for _, e in edges(ring) do
		local star = e.L < 20 and e.nz > 0.5
		if star then
			on(m, "mauve", e, 0, e.L, 0, 39, -0.7, 0.3)
			-- raised fragment of a Seljuk star high on the south-west end wall
			for i = 0, 5 do
				local a = i * math.pi / 3
				local t, y = e.L * 0.6 + math.cos(a) * 2.5, 32.5 + math.sin(a) * 2.5
				local v = {}
				for q = 0, 5 do
					local b = q * math.pi / 3
					v[q + 1] = Kit.at(e, t + math.cos(b) * 1.25, y + math.sin(b) * 1.25, 0.45)
				end
				for q = 1, 6 do
					Kit.bar(m, "white", v[q], v[q % 6 + 1], 0.34, 0.3)
				end
			end
		else
			uprights(m, "white", e, 3.4, 0.9, 0, 35.6, -0.7, 0.2)
			for _, y in { 4.8, 13.6, 18, 26.8 } do
				band(m, "white", e, y - 0.5, y + 0.5, -0.7, 0.2)
			end
			for _, y in { 9.2, 22.4, 31.2 } do
				band(m, "spandrel", e, y - 0.3, y + 0.3, -0.7, -0.4)
			end
			band(m, "white", e, 34.6, 35.6, -0.7, 0.25)
		end
	end
	volume(m, "glassDark", offset(ring, -2.4), 35.6, 38.8)
	volume(m, "white", offset(ring, 1.4), 38.8, 39.5)
end

local function blocksBC(parent: Instance)
	local m = Kit.model(parent, "Blocks_B_C")
	local ring = { { 266.5, 10.8 }, { 235.1, 10.8 }, { 235.1, 30.5 }, { 257.5, 30.5 }, { 270.1, 42.7 }, { 235.6, 77.8 }, { 235.6, 92.5 }, { 242.3, 99.2 }, { 298, 42.7 } }
	finPodium(m, ring, 16, { pier = "mauve", fin = "white", spacing = 1.7 })
	local function wing(r: Ring, top: number)
		volume(m, "glassGreen", offset(r, -1.2), 16, 20)
		volume(m, "glassGreen", offset(r, -0.5), 20, top)
		local rows = math.floor((top - 30) / 4.4)
		for _, e in edges(r) do
			band(m, "mauve", e, 19.6, 20.6, -0.5, 1.2)
			uprights(m, "white", e, 1.75, 0.45, 20.6, 29.4, -0.5, 0.6)
			band(m, "white", e, 24.8, 25.2, -0.5, 0.2)
			band(m, "mauve", e, 29.4, 30.4, -0.5, 0.9)
			uprights(m, "mauve", e, 3.3, 0.6, 30.4, top, -0.5, 0.15)
			uprights(m, "mullion", e, 1.1, 0.07, 30.4, top, -0.5, -0.3)
			for k = 1, rows - 1 do
				band(m, "mauve", e, 30.4 + k * 4.4 - 0.3, 30.4 + k * 4.4 + 0.3, -0.5, 0.05)
			end
			band(m, "mauve", e, top - 1.2, top, -0.5, 0.5)
		end
		crown(m, r, top, { gap = 3, over = 0.8, key = "mauve" })
	end
	wing({ { 266, 11.4 }, { 235.7, 11.4 }, { 235.7, 29.9 }, { 257.8, 29.9 }, { 268.5, 40.6 }, { 281.5, 27.5 } }, 60)
	wing(obb(268.2, 63.5, 79, 18.5, -45.5), 78)
end

-- A: balconies on every floor and a six-storey lattice-lined gate right through the block.
local function blockA(parent: Instance)
	local m = Kit.model(parent, "Block_A")
	local yaw = -45.6
	local ux, uz = math.cos(math.rad(yaw)), math.sin(math.rad(yaw))
	local gx, gz = 344.5, 70 -- centre of the gate
	local W, half = 17.6, 8.6
	local function part(t0: number, t1: number): Ring
		local c = (t0 + t1) / 2
		return obb(gx + ux * c, gz + uz * c, t1 - t0, W, yaw)
	end
	local fh, base, gate = 3.75, 5, 21
	local L0, L1 = -58, 56
	local top = base + 13 * fh
	local function body(r: Ring, y0: number, y1: number)
		volume(m, "taupe", r, y0, y1)
	end
	for _, s in { { L0, -half }, { half, L1 } } do
		local r = part(s[1], s[2])
		basement(m, r, "taupe", 6)
		volume(m, "shop", offset(r, -0.4), 0, base)
		for _, e in edges(r) do
			uprights(m, "taupe", e, 6, 1.2, 0, base, -0.4, 0.3)
		end
		body(r, base, gate)
	end
	local all = part(L0, L1)
	body(all, gate, top)
	-- balconies: pale slab edge and glass balustrade on both long sides and wrapped round the ends
	for i, e in edges(all) do
		local long = e.L > 40
		for k = 0, 13 do
			local y = base + k * fh
			local spans = { { 0, e.L } }
			if long and y < gate + 0.5 then
				local mid = if e.nx * uz - e.nz * ux > 0 then -L0 else L1
				mid = (Vector3.new(gx - e.x, 0, gz - e.z)):Dot(Vector3.new(e.ux, 0, e.uz))
				spans = { { 0, mid - half - 1.4 }, { mid + half + 1.4, e.L } }
			end
			for _, q in spans do
				local d = if long then 1.7 else 2.2
				local a, b = q[1], q[2]
				if a == 0 then
					a = -d
				end
				if b == e.L then
					b = e.L + d
				end
				on(m, "white", e, a, b, y - 0.28, y + 0.12, 0, d)
				if k < 13 then
					on(m, "balustrade", e, a, b, y + 0.12, y + 1.15, d - 0.1, d - 0.04)
					if long then
						local r = Random.new(k * 31 + i)
						local t = q[1] + 1.5
						while t < q[2] - 3 do
							local w = 1.2 + r:NextNumber() * 1.8
							on(m, "glassDark", e, t, t + w, y + 0.2, y + 2.9, 0, 0.08)
							t += w + 1.4 + r:NextNumber() * 2.2
						end
					end
				end
			end
		end
		if long then
			local mid = (Vector3.new(gx - e.x, 0, gz - e.z)):Dot(Vector3.new(e.ux, 0, e.uz))
			for _, s in { -1, 1 } do
				local t = mid + s * (half + 2.6)
				on(m, "mauve", e, t - 0.65, t + 0.65, 0, top + 1, 0, 2)
				-- dark stone frame of the gate, then the pale lattice ring
				local f = mid + s * (half + 0.4)
				on(m, "marbleDark", e, f - 0.9, f + 0.9, 0, gate + 1.2, -0.2, 2.1)
				hexPanel(m, e, if s < 0 then mid - half + 0.1 else mid + half - 1.7, if s < 0 then mid - half + 1.7 else mid + half - 0.1, 0, gate - 1.6, 1.4, "lattice", "marbleDark")
			end
			on(m, "marbleDark", e, mid - half - 1.3, mid + half + 1.3, gate - 0.3, gate + 1.4, -0.2, 2.1)
			on(m, "lattice", e, mid - half, mid + half, gate - 1.6, gate - 0.3, 0.6, 1.5)
		end
	end
	-- warm lattice lining of the passage
	for _, s in { -1, 1 } do
		local c = s * (half - 0.25)
		Kit.block(m, "lattice", 0.3, gate - 1, W, gx + ux * c, (gate - 1) / 2, gz + uz * c, yaw)
	end
	Kit.block(m, "latticeGold", half * 2, 0.4, W, gx, gate - 0.6, gz, yaw)
	volume(m, "charcoal", part(L0 + 9, L1 - 9), top, top + 3.6)
	volume(m, "white", offset(all, 2.6), top, top + 0.5)
	volume(m, "white", part(L0 + 6, L1 - 6), top + 3.6, top + 4.4)
end

-- Kuveyt Türk: a glass slab with paired fins that fork at the base, and a mauve stone slab, over a stone-framed podium.
local function kuveytTurk(parent: Instance)
	local m = Kit.model(parent, "KuveytTurk")
	local ring = { { -92.2, -72 }, { -134.9, -72 }, { -134.9, -10.2 }, { -92.2, -10.2 } }
	basement(m, ring, "mauve", 8)
	volume(m, "glassDark", offset(ring, -0.9), 0, 16.4)
	volume(m, "roof", offset(ring, -0.2), 16.2, 16.6)
	local function fork(e: Edge, t: number, half: number, y0: number, y1: number, y2: number, d: number)
		-- a pair of fins that splits in an S-curve and re-pairs half a bay along
		for _, s in { -1, 1 } do
			local g = 0.28
			local pts = { { t + s * g, y1 }, { t + s * (g + (half - 2 * g) * 0.25), y1 - (y1 - y0) * 0.3 }, { t + s * (half - g - (half - 2 * g) * 0.25), y0 + (y1 - y0) * 0.3 }, { t + s * (half - g), y0 } }
			for i = 1, 3 do
				local a, b = pts[i], pts[i + 1]
				if math.min(a[1], b[1]) > 0 and math.max(a[1], b[1]) < e.L then
					Kit.bar(m, "charcoal", Kit.at(e, a[1], a[2], d), Kit.at(e, b[1], b[2], d), 0.3, 0.34)
				end
			end
			if t + s * g > 0 and t + s * g < e.L then
				on(m, "charcoal", e, t + s * g - 0.15, t + s * g + 0.15, y1, y2, d - 0.35, d + 0.17)
			end
		end
	end
	for _, e in edges(ring) do
		on(m, "mauve", e, 0, 5, 0, 17, -0.9, 0.2)
		on(m, "mauve", e, e.L - 5, e.L, 0, 17, -0.9, 0.2)
		band(m, "mauve", e, 13.8, 17, -0.9, 0.22)
		on(m, "charcoal", e, 5, e.L - 5, 4.6, 5.8, -0.9, -0.1)
		for i = 0, 40 do
			local t = 7 + i * 4
			if t > e.L - 6 then
				break
			end
			on(m, "charcoal", e, t - 0.25, t + 0.25, 0, 4.6, -0.9, -0.2)
			fork(e, t, 2, 8.6, 10.6, 13.8, -0.3)
			on(m, "charcoal", e, t + 1.7, t + 2.3, 5.8, 8.6, -0.65, -0.13)
		end
		band(m, "balustrade", e, 17, 17.9, -0.4, -0.3)
	end
	local y0, y1 = 17, 71.5
	local nw, slot, se = obb(-123.4, -41, 13.4, 55, 0), obb(-112.4, -41, 9, 50, 0), obb(-102.9, -41, 10.4, 55, 0)
	volume(m, "glassBlue", nw, y0, y1)
	volume(m, "glass", slot, y0, y1 - 3)
	volume(m, "glassDark", offset(se, -0.6), y0, y1 - 4)
	for _, e in edges(nw) do
		if e.nx < 0.5 then
			local n = math.floor(e.L / 4 + 0.5)
			for i = 0, n - 1 do
				local t = (i + 0.5) * e.L / n
				fork(e, t, e.L / n / 2, 20.4, 23.6, y1, 0.36)
			end
			for i = 0, n do
				local t = math.clamp(i * e.L / n, 0.3, e.L - 0.3)
				on(m, "charcoal", e, t - 0.28, t + 0.28, y0, 20.4, 0, 0.5)
			end
		end
		for k = 1, 12 do
			band(m, "mullion", e, y0 + 3 + k * 4.05, y0 + 3.12 + k * 4.05, 0, 0.06)
		end
		band(m, "charcoal", e, y1 - 0.8, y1, 0, 0.6)
	end
	for _, e in edges(se) do
		if e.nx > -0.5 then
			uprights(m, "mauve", e, 1.9, 0.95, y0 + 3.2, y1 - 4, -0.6, 0)
			local y, k = y0 + 3.2, 0
			while y < y1 - 5 do -- one- and two-storey window rows alternate
				band(m, "mauve", e, y - 0.55, y + 0.55, -0.6, 0.02)
				y += if k % 2 == 0 then 4.05 else 8.1
				k += 1
			end
			band(m, "mauve", e, y1 - 4.9, y1 - 4, -0.6, 0.02)
			-- open frame at the roof
			uprights(m, "mauve", e, 9.2, 1, y1 - 4, y1, -0.9, 0)
			band(m, "mauve", e, y1 - 1, y1, -0.9, 0.02)
		end
	end
	volume(m, "roof", se, y1 - 4.2, y1 - 4)
	local street = longest(ring, 0, 1)
	Kit.sign(m, street, street.L * 0.28, 5.2, 0, 7, 1.1, "KuveytTürk", Color3.fromRGB(240, 238, 230))
end

-- Halk podiums: tall stone arcade with a glazed base, projecting soffit, then a giant order of splayed piers.
local function halkPodium(parent: Instance, name: string, ring: Ring, dir: number)
	local m = Kit.model(parent, name)
	basement(m, ring, "stone", 6.5)
	volume(m, "shop", offset(ring, -3.4), 0, 11)
	volume(m, "glass", offset(ring, -0.8), 12.4, 31.5)
	volume(m, "charcoal", offset(ring, -0.1), 11, 11.4)
	volume(m, "lawn", offset(ring, -1), 31.5, 31.9)
	for _, e in edges(ring) do
		if e.L > 4 then
			uprights(m, "stone", e, 6.6, 1.5, 0, 11, -1.7, -0.2)
			on(m, "charcoal", e, 3.4, e.L - 3.4, 4.6, 5.8, -3.4, -3)
			band(m, "fascia", e, 11, 11.6, -0.8, 1.6)
			band(m, "cream", e, 11.6, 12.5, -0.8, 1.9)
			uprights(m, "cream", e, 3.3, 1, 12.5, 30.5, -0.8, 0.35)
			uprights(m, "mullion", e, 1.1, 0.08, 12.5, 30.5, -0.8, -0.6)
			for k = 1, 3 do
				band(m, "charcoal", e, 12.5 + k * 4.4, 12.95 + k * 4.4, -0.8, -0.5)
			end
			band(m, "cream", e, 30.3, 32.4, -0.8, 0.5)
		end
	end
	-- the wing toward the garden ends in a glazed wall that leans out over the street
	local z0 = dir * 18.7
	local a, b = 102.6, 122.2
	for i = 0, 6 do
		local x = a + (b - a) * i / 6
		Kit.bar(m, "white", Vector3.new(x, 12.5, z0), Vector3.new(math.clamp(x + 3.3, a, b), 31, z0 - dir * 3), 0.35, 0.5)
		Kit.bar(m, "white", Vector3.new(x, 12.5, z0), Vector3.new(math.clamp(x - 3.3, a, b), 31, z0 - dir * 3), 0.35, 0.5)
	end
	Kit.tri(m, "glassGreen", Vector3.new(a, 12.5, z0), Vector3.new(b, 12.5, z0), Vector3.new(b, 31, z0 - dir * 2.8), 0.15)
	Kit.tri(m, "glassGreen", Vector3.new(a, 12.5, z0), Vector3.new(b, 31, z0 - dir * 2.8), Vector3.new(a, 31, z0 - dir * 2.8), 0.15)
	Kit.block(m, "cream", b - a + 1.4, 1.6, 3.6, (a + b) / 2, 31.6, z0 - dir * 1.5)
	return m
end

-- Vakıf podiums: full-height brown fins that bend outward halfway up, under a thin flat eave.
local function vakifPodium(parent: Instance, name: string, x0: number, x1: number, zs: number, ze: number)
	local m = Kit.model(parent, name)
	local ring = { { x0, zs }, { x1, zs }, { x1, ze }, { x0, ze } }
	volume(m, "glassDark", ring, LOW, 16)
	for _, e in edges(ring) do
		local n = math.floor(e.L / 3 + 0.5)
		local s = e.L / n
		for i = 0, n do
			local t = i * s
			local w = if i == 0 or i == n then 0.9 else 0.36
			local c = math.clamp(t, w / 2, e.L - w / 2)
			on(m, "finBrown", e, c - w / 2, c + w / 2, LOW, 7.6, 0, 1.4)
			-- flared upper half
			local a, b = Kit.at(e, c, 7.4, 0.75), Kit.at(e, c, 16.2, 2.5)
			local mid, d = (a + b) / 2, (b - a)
			local p = Instance.new("Part")
			p.Size = Vector3.new(w, d.Magnitude, 1.5) * Kit.M
			p.CFrame = CFrame.fromMatrix(mid * Kit.M, Vector3.new(e.ux, 0, e.uz), d.Unit)
			Kit.style(p, "finBrown")
			p.Parent = m
			if i < n then
				on(m, "mullion", e, t + s / 2 - 0.05, t + s / 2 + 0.05, LOW, 16, 0, 0.1)
			end
		end
		for y = 0, 14, 2.3 do
			on(m, "mullion", e, 0, e.L, y - 0.05, y + 0.05, 0, 0.08)
		end
		band(m, "finBrown", e, 16.2, 17, -1, 4)
	end
	volume(m, "roof", offset(ring, 0.5), 16, 17.02)
	-- low glass hall with a pyramid rooflight on the outer end of the roof
	local out = if math.abs(zs) > math.abs(ze) then zs else ze
	local sgn = if out > 0 then 1 else -1
	local hall = obb((x0 + x1) / 2, out - sgn * 22, 34, 32, 0)
	volume(m, "glassDark", hall, 17, 21.5)
	for _, e in edges(hall) do
		uprights(m, "mullion", e, 2.2, 0.1, 17, 21.5, 0, 0.1)
		band(m, "pavBand", e, 21.5, 22, -0.5, 0.4)
	end
	volume(m, "roof", hall, 21.5, 21.8)
	local c = Vector3.new((x0 + x1) / 2, 25.5, out - sgn * 22)
	local q = {}
	for i, k in { { -5, -5 }, { 5, -5 }, { 5, 5 }, { -5, 5 } } do
		q[i] = Vector3.new(c.X + k[1], 21.9, c.Z + k[2])
	end
	for i = 1, 4 do
		Kit.tri(m, "skylight", q[i], q[i % 4 + 1], c, 0.12)
	end
	return ring, m
end

-- Low glazed retail pavilions between the podiums, drawn white on the plan.
local function lowBlock(parent: Instance, ring: Ring)
	local m = Kit.model(parent, "RetailBlock")
	volume(m, "glassDark", offset(ring, -0.6), 0, 5)
	for _, e in edges(ring) do
		if e.L > 2 then
			uprights(m, "pavWall", e, 5, 0.9, 0, 5, -0.6, 0)
			uprights(m, "timber", e, 2.5, 0.1, 0, 5, -0.4, -0.1)
			on(m, "led", e, 0, e.L, 4.95, 5, 0.7, 0.76)
		end
		band(m, "pavDark", e, 5, 5.3, -0.6, 1.5)
		band(m, "pavBand", e, 5.3, 5.6, -0.6, 1.4)
		band(m, "pavDark", e, 5.6, 6, -0.6, 1.5)
	end
	volume(m, "roof", ring, 5, 6.02)
end

function Blocks.build(parent: Instance)
	blockG(parent)
	blockH(parent)
	blocksIJ(parent)
	blocksDEF(parent)
	task.wait()
	blocksKL(parent)
	blockM(parent)
	blockN(parent)
	blocksBC(parent)
	blockA(parent)
	task.wait()
	kuveytTurk(parent)
	local pale, blue = Color3.fromRGB(238, 238, 232), Color3.fromRGB(40, 88, 160)
	local ringA = { { 122.6, 18.9 }, { 102.2, 18.9 }, { 102.2, 66.5 }, { 27.1, 66.5 }, { 27.1, 107.6 }, { 122.6, 107.6 } }
	local ringB = { { 44.4, -107 }, { 44.4, -65 }, { 102.2, -65 }, { 102.2, -18.4 }, { 122.6, -18.4 }, { 122.6, -107 } }
	local mA = halkPodium(parent, "HalkPodium_A", ringA, 1)
	halkPodium(parent, "HalkPodium_B", ringB, -1)
	Kit.sign(mA, longest(ringA, 0, -1), 12, 12.1, 1.95, 13, 1.3, "HALKBANK", blue)
	local rB, vB = vakifPodium(parent, "VakifPodium_B", 142.4, 184.6, -109, -11.5)
	local rA, vA = vakifPodium(parent, "VakifPodium_A", 141.4, 185.4, 12.5, 110.6)
	for _, q in { { rB, vB, 1 }, { rA, vA, -1 } } do
		local e = longest(q[1], 0, q[3])
		Kit.sign(q[2], e, e.L * 0.25, 5, 1.7, 11, 2, "VakıfBank", pale)
		-- recessed street entrance with a bronze revolving door
		on(q[2], "stone", e, e.L / 2 - 4, e.L / 2 + 4, 0, 5, 1.1, 1.5)
		on(q[2], "shop", e, e.L / 2 - 3, e.L / 2 + 3, 0, 4, 1.45, 1.6)
		on(q[2], "latticeGold", e, e.L / 2 - 1.6, e.L / 2 + 1.6, 0, 3.4, 1.55, 1.9)
	end
	-- recreation pavilions on the north-west edge and the low retail blocks on the spine
	for _, r in { { -416.5, -129 }, { -438.5, -105 }, { -462.5, -81.3 } } do
		local ring = obb(r[1], r[2], 27, 14.5, 43)
		lowBlock(parent, ring)
	end
	lowBlock(parent, { { -173, -36 }, { -173.4, -17.5 }, { -144.6, -16 }, { -143.4, -34.4 } })
	lowBlock(parent, { { 212, -26.3 }, { 207.2, -14.7 }, { 207.2, -8.8 }, { 225.2, -8.8 }, { 225.2, -26.3 } })
	lowBlock(parent, { { 193.1, 9.4 }, { 193.1, 35.3 }, { 221.6, 35.3 }, { 224.7, 9.4 } })
end

return Blocks
