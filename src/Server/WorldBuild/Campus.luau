--!strict
-- Edit-time builder for the Istanbul Finance Center campus.
--
-- Run it from Studio (command bar or MCP execute_luau) in Edit mode:
--   local wb = game.ServerScriptService.Server.WorldBuild:Clone()
--   print(require(wb.Campus).build())
-- Cloning the whole folder sidesteps the require cache after Rojo syncs new source.
--   build({ only = { Street = true } }) rebuilds single sections: Terrain, Roads, City, Deck, Blocks, Towers, Street.
--
-- The builder replaces Workspace.IFC and rewrites Terrain.
-- Frame: metres, X = south-east along the spine, Z = south-west toward the motorway, Y = 0 at the plaza deck
-- (+83.90 m above sea level; the ring road is at +77.00 m). One stud is 0.28 m.

local wb = script.Parent
local Kit = require(wb.Kit)
local Ground = require(wb.Ground)
local Blocks = require(wb.Blocks)
local Street = require(wb.Street)
local M = Kit.M

local Campus = {}

-- Tower meshes. Every object of every tower is created from its uploaded mesh ID and set to the exact bounds
-- recorded in assets/tower-manifest.json, so nothing has to be imported by hand. Kuveyt Türk is built from parts.
local PRECISE = { CBRT = true, ZiraatPodium = true, Mosque = true } -- players walk around and into these outlines

local function placeTowers(data: any, parent: Instance)
	local AssetService = game:GetService("AssetService")
	local missing, failed = {}, {}
	local queue, running = {}, 0
	for id, hero in data.heroes do
		local model = Kit.model(parent, id)
		for _, o in hero.objects do
			local mat = hero.materials[string.match(o.name, "^%w+_(%w+)")]
			if o.mesh and mat then
				table.insert(queue, { id = id, hero = hero, o = o, mat = mat, model = model })
			else
				table.insert(missing, o.name)
			end
		end
	end
	local function create(q)
		local p = AssetService:CreateMeshPartAsync(Content.fromAssetId(q.o.mesh), {
			CollisionFidelity = if PRECISE[q.id] then Enum.CollisionFidelity.PreciseConvexDecomposition else Enum.CollisionFidelity.Hull,
			RenderFidelity = Enum.RenderFidelity.Automatic,
		})
		local lo, hi = Vector3.new(q.o.min[1], q.o.min[2], q.o.min[3]), Vector3.new(q.o.max[1], q.o.max[2], q.o.max[3])
		p.Name = q.o.name
		p.Size = (hi - lo) * M
		-- Roblox stores GLB meshes turned 180 degrees about Y (glTF +X/+Z become -X/-Z)
		p.CFrame = CFrame.new((Vector3.new(q.hero.origin[1], 0, q.hero.origin[2]) + (lo + hi) / 2) * M) * CFrame.Angles(0, math.pi, 0)
		p.Material = (Enum.Material :: any)[q.mat.material]
		p.Color = Color3.fromRGB(q.mat.color[1], q.mat.color[2], q.mat.color[3])
		p.Reflectance = q.mat.reflectance
		p.Transparency = q.mat.transparency
		p.Anchored = true
		p.Parent = q.model
	end
	-- collision shapes are computed on first use, so fetch several at a time
	for _, q in queue do
		while running >= 6 do
			task.wait()
		end
		running += 1
		task.spawn(function()
			local ok, err = pcall(create, q)
			if not ok then
				table.insert(failed, q.o.name .. ": " .. tostring(err))
			end
			running -= 1
		end)
	end
	while running > 0 do
		task.wait()
	end
	assert(#failed == 0, "could not create tower objects: " .. table.concat(failed, "; "))
	assert(#missing == 0, "tower objects without a mesh ID or material: " .. table.concat(missing, ", "))
end

-- Bank lettering on the mesh towers.
local function signs(parent: Instance)
	local m = Kit.model(parent, "Signs")
	local pale, dark = Color3.fromRGB(240, 238, 230), Color3.fromRGB(52, 56, 58)
	local function face(x: number, z: number, nx: number, nz: number): Kit.Edge
		return { x = x, z = z, ux = -nz, uz = nx, nx = nx, nz = nz, L = 10, a = 0, b = 0 }
	end
	-- atrium wall between the Ziraat wings, and the branch door on the spine
	Kit.sign(m, face(-83.2, 72.5, 0, -1), 0, 34.7, 0.12, 13, 1.7, "Ziraat Bankası", dark)
	Kit.sign(m, face(-107, 16.5, 0, -1), 0, 5.6, 1.2, 8, 1.2, "Ziraat Bankası", pale)
	-- stone cap of Halk A, facing Ziraat and the motorway
	Kit.sign(m, face(51.6, 118, -1, 0), 0, 193.6, 0.5, 12, 3, "HALKBANK", dark)
	Kit.sign(m, face(70, 126.6, 0, 1), 0, 193.6, 0.5, 20, 3.4, "HALKBANK", dark)
end

function Campus.build(opts: { only: { [string]: boolean }? }?)
	local only = opts and opts.only
	local data = require(wb.CampusData)
	local site, surround, terrain = require(wb.SiteData), require(wb.SurroundData), require(wb.TerrainData)
	local root = workspace:FindFirstChild("IFC") :: Model?
	if not root then
		local r = Instance.new("Model")
		r.Name = "IFC"
		r.Parent = workspace
		root = r
	end
	assert(root)
	local known = {}
	local timing = {}
	local function section(name: string, fn: (Model) -> ())
		known[name] = true
		if only and not only[name] then
			return
		end
		local old = root:FindFirstChild(name)
		if old then
			old:Destroy()
		end
		local t = os.clock()
		local m = Instance.new("Model")
		m.Name = name
		fn(m)
		m.Parent = root
		timing[name] = math.floor((os.clock() - t) * 10) / 10
		task.wait()
	end
	if not only or only.Terrain then
		Ground.terrain(terrain)
	end
	section("Roads", function(m)
		Ground.roads(m, surround, site, terrain)
	end)
	section("City", function(m)
		Ground.context(m, surround)
	end)
	section("Deck", function(m)
		Ground.deck(m, site)
	end)
	section("Blocks", function(m)
		Blocks.build(m)
		signs(m)
	end)
	section("Towers", function(m)
		placeTowers(data, m)
	end)
	section("Street", function(m)
		Street.build(m, site)
	end)
	if not only then
		for _, c in root:GetChildren() do
			if not known[c.Name] then
				c:Destroy()
			end
		end
	end

	local spawn = workspace:FindFirstChildOfClass("SpawnLocation")
	if spawn then
		-- on the garden axis, looking along the boxed trees toward Kuveyt Türk and the Central Bank
		spawn.CFrame = CFrame.lookAt(Kit.v3(88, 0.15, 9.5), Kit.v3(-20, 0.15, -40))
		spawn.Transparency = 1
		spawn.CanCollide = false
	end
	-- default.project.json declares Workspace.Baseplate, and `make studio-diff` needs it to exist.
	local base = workspace:FindFirstChild("Baseplate")
	if base and base:IsA("BasePart") then
		base.CFrame = CFrame.new(0, -75 * M, 0)
		base.Transparency = 1
	end
	local Lighting = game:GetService("Lighting")
	Lighting.ClockTime = 14.2
	Lighting.GeographicLatitude = 41
	Lighting.Brightness = 2.1
	Lighting.ExposureCompensation = -0.05
	Lighting.EnvironmentDiffuseScale = 0.7
	Lighting.EnvironmentSpecularScale = 1
	local a = Lighting:FindFirstChildOfClass("Atmosphere") or Instance.new("Atmosphere")
	a.Density = 0.24
	a.Offset = 0.1
	a.Haze = 1.1
	a.Glare = 0.2
	a.Color = Color3.fromRGB(199, 210, 222)
	a.Decay = Color3.fromRGB(110, 128, 150)
	a.Parent = Lighting

	local parts = 0
	for _, d in root:GetDescendants() do
		if d:IsA("BasePart") then
			parts += 1
		end
	end
	return { parts = parts, seconds = timing }
end

return Campus
