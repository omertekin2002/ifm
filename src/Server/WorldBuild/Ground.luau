--!strict
-- Smooth terrain under the whole world. Y = 0 is the plaza (+83.90 m above sea level); roads and paving are meshes on top.

local Kit = require(script.Parent.Kit)
local Cover = require(script.Parent.CoverData)
local M = Kit.M
local Ground = {}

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

-- Writes smooth terrain in 4-stud voxels, a few layers thick under the surface.
function Ground.terrain(T: any)
	local terrain = workspace.Terrain
	terrain:Clear()
	terrain:SetMaterialColor(Enum.Material.Grass, Color3.fromRGB(104, 134, 58))
	terrain:SetMaterialColor(Enum.Material.Ground, Color3.fromRGB(128, 112, 88))
	terrain:SetMaterialColor(Enum.Material.Concrete, Color3.fromRGB(150, 148, 142))
	local height = decode(T)
	local x0, x1 = math.floor(T.x0 * M / 4) + 1, math.floor((T.x0 + (T.nx - 1) * T.grid) * M / 4) - 1
	local z0, z1 = math.floor(T.z0 * M / 4) + 1, math.floor((T.z0 + (T.nz - 1) * T.grid) * M / 4) - 1
	local N = 32
	local air, grass, soil, paved = Enum.Material.Air, Enum.Material.Grass, Enum.Material.Ground, Enum.Material.Concrete
	-- what covers the ground of the wider city: grass, soil or paving, one letter per cell
	local function cover(x: number, z: number): Enum.Material
		local row = Cover.rows[math.floor((z - Cover.z0) / Cover.grid) + 1]
		local c = row and string.byte(row, math.floor((x - Cover.x0) / Cover.grid) + 1)
		return if c == 80 then paved elseif c == 83 then soil else grass
	end
	local chunks = 0
	for cx = x0, x1, N do
		for cz = z0, z1, N do
			local nx, nz = math.min(N, x1 - cx + 1), math.min(N, z1 - cz + 1)
			local h, top = table.create(nx * nz), table.create(nx * nz)
			local lo, hi = math.huge, -math.huge
			for i = 1, nx do
				for k = 1, nz do
					-- in voxels; the smooth surface is drawn half a voxel above the written occupancy
					local v = height((cx + i - 0.5) * 4 / M, (cz + k - 0.5) * 4 / M) * M / 4 - 0.5
					h[(i - 1) * nz + k] = v
					top[(i - 1) * nz + k] = cover((cx + i - 0.5) * 4 / M, (cz + k - 0.5) * 4 / M)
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
						mj[k] = if o <= 0 then air elseif h[(i - 1) * nz + k] - y > 2.2 then soil else top[(i - 1) * nz + k]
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

return Ground
