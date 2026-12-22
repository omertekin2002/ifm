--!strict
-- Trees: twelve meshes (wood plus leaf cards), cloned with a turn and a slight size change at every place the models list.
local wb = script.Parent
local Kit = require(wb.Kit)
local Meshes = require(wb.TreeMeshes)
local M = Kit.M

local Trees = {}

local function hash(a: number, b: number): number
	local v = math.sin(a * 12.9898 + b * 78.233) * 43758.5453
	return v - math.floor(v)
end

local templates: { [string]: Model } = {}

local looks: { [number]: SurfaceAppearance } = {}

-- ID of the texture pack Studio baked for a SurfaceAppearance, or nil. The property itself is not readable.
function Trees.pack(s: SurfaceAppearance): string?
	local raw = buffer.tostring(game:GetService("SerializationService"):SerializeInstancesAsync({ s }))
	return string.match(raw, 'TexturePackContent".-(rbxassetid://%d+)')
end

-- Bakes each leaf texture once. Studio uploads a texture pack for every SurfaceAppearance it finds without one, so
-- hundreds of separate copies hit the upload rate limit and may lose their texture in the live game. Clones keep the pack.
local function bake()
	local holder = Instance.new("Model")
	holder.Name = "TreeTextureBake"
	holder.Parent = workspace
	local waiting = {}
	for _, spec in Meshes.trees do
		for _, o in spec do
			if o.map and not looks[o.map] and not waiting[o.map] then
				local p = game:GetService("AssetService"):CreateMeshPartAsync(Content.fromAssetId(o.mesh))
				p.Anchored = true
				p.Position = Vector3.new(0, 1000, 0)
				local s = Instance.new("SurfaceAppearance")
				s.AlphaMode = Enum.AlphaMode.Transparency
				s.ColorMapContent = Content.fromAssetId(o.map)
				-- matte: without this the leaves mirror the sky and turn blue
				s.RoughnessMapContent = Content.fromAssetId(Meshes.roughness)
				s.Parent = p
				p.Parent = holder
				waiting[o.map] = s
			end
		end
	end
	local t = os.clock()
	while next(waiting) and os.clock() - t < 90 do
		for map, s in waiting do
			if Trees.pack(s) then
				looks[map] = s
				waiting[map] = nil
			end
		end
		task.wait(0.5)
	end
	for _, s in looks do
		s.Parent = nil
	end
	holder:Destroy()
	assert(not next(waiting), "Studio did not bake every leaf texture; check the output for upload errors and rebuild in a minute")
end

-- Needs Studio: only plugin-level code may set SurfaceAppearance maps. The result is saved with the place.
local function template(id: string): Model
	local spec = Meshes.trees[id]
	local model = Instance.new("Model")
	model.Name = id
	for _, o in spec do
		local leaves = o.map ~= nil
		local p = game:GetService("AssetService"):CreateMeshPartAsync(Content.fromAssetId(o.mesh), {
			-- players bump into the stem and can walk under the crown
			CollisionFidelity = if leaves then Enum.CollisionFidelity.Box else Enum.CollisionFidelity.PreciseConvexDecomposition,
			-- automatic detail levels drop loose leaf cards and leave holes
			RenderFidelity = if leaves then Enum.RenderFidelity.Precise else Enum.RenderFidelity.Automatic,
		})
		local lo, hi = Vector3.new(o.min[1], o.min[2], o.min[3]), Vector3.new(o.max[1], o.max[2], o.max[3])
		p.Name = if leaves then "Leaves" else "Wood"
		p.Size = (hi - lo) * M
		-- Roblox stores GLB meshes turned 180 degrees about Y
		p.CFrame = CFrame.new((lo + hi) / 2 * M) * CFrame.Angles(0, math.pi, 0)
		p.Color = Color3.fromRGB(o.color[1], o.color[2], o.color[3])
		p.Material = if leaves then Enum.Material.SmoothPlastic else Enum.Material.Wood
		p.Anchored = true
		p.CanTouch = false
		p.CanCollide = not leaves
		p.CanQuery = not leaves
		if leaves then
			-- the meshes carry their own back faces: DoubleSided would light those from the wrong side
			local s = looks[o.map]:Clone()
			s.Color = p.Color
			s.Parent = p
		end
		p.Parent = model
	end
	model.WorldPivot = CFrame.identity
	return model
end

-- Fetches all meshes at once; collision shapes are computed on first use.
function Trees.load()
	bake()
	local left, failed = 0, {}
	for id in Meshes.trees do
		if not templates[id] then
			left += 1
			task.spawn(function()
				local ok, r = pcall(template, id)
				if ok then
					templates[id] = r
				else
					table.insert(failed, id .. ": " .. tostring(r))
				end
				left -= 1
			end)
		end
	end
	while left > 0 do
		task.wait()
	end
	assert(#failed == 0, "could not create trees: " .. table.concat(failed, "; "))
end

-- One tree at an exact foot point and scale, as the exported models list them.
function Trees.place(parent: Instance, kind: string, x: number, y: number, z: number, scale: number)
	local variants = Meshes.kinds[kind]
	assert(variants, "no tree kind " .. kind)
	local t = templates[variants[1 + math.floor(hash(x, z) * #variants)]]:Clone()
	t:ScaleTo(scale * (0.94 + 0.12 * hash(z, x)))
	t:PivotTo(CFrame.new(Kit.v3(x, y, z)) * CFrame.Angles(0, hash(x + 3, z) * 2 * math.pi, 0))
	t.Parent = parent
end

return Trees
