--!strict
-- Simple solids for the campus builder, now only used for the invisible collision shapes. All lengths are metres in the campus frame
-- (X = south-east along the spine, Z = south-west toward the motorway, Y = 0 at the plaza deck).

local Kit = {}

Kit.M = 1 / 0.28 -- studs per metre
local M = Kit.M

export type Ring = { { number } }

local Mat = Enum.Material
local rgb = Color3.fromRGB
-- material, colour, reflectance, transparency
local PALETTE: { [string]: { any } } = {
	concrete = { Mat.Concrete, rgb(180, 178, 172) },
}

local count = 0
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
	-- thin pieces neither cast shadows nor collide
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

function Kit.model(parent: Instance?, name: string): Model
	local m = Instance.new("Model")
	m.Name = name
	m.Parent = parent
	return m
end

return Kit
