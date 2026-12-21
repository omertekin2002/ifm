--!strict
-- Edit-time builder for the Istanbul Finance Center campus.
--
-- Run it from Studio (command bar or MCP execute_luau) in Edit mode:
--   local wb = game.ServerScriptService.Server.WorldBuild:Clone()
--   print(require(wb.Campus).build())
-- Cloning the whole folder sidesteps the require cache after Rojo syncs new source.
--   build({ only = { Street = true } }) rebuilds single sections: Terrain, Roads, City, Deck, Blocks, Street.
--
-- The builder replaces Workspace.IFC except Workspace.IFC.Towers (the imported tower meshes) and rewrites Terrain.
-- Frame: metres, X = south-east along the spine, Z = south-west toward the motorway, Y = 0 at the plaza deck
-- (+83.90 m above sea level; the ring road is at +77.00 m). One stud is 0.28 m.

local wb = script.Parent
local Kit = require(wb.Kit)
local Ground = require(wb.Ground)
local Blocks = require(wb.Blocks)
local Street = require(wb.Street)
local M = Kit.M

local Campus = {}

-- Mesh towers: position of the model origin, vertical stretch, and how far the base is sunk below the plaza.
-- Vakıf: the mesh still has its old low glass hall, so it is sunk under the deck and stretched back to full height;
-- the finned podium is built from parts. Mosque: squashed from 55 m / 30 m to the 37 m / 21 m measured on site.
-- KuveytTurk is replaced by parts and kept in ServerStorage.
local HEROES: { [string]: { x: number, z: number, sy: number?, sink: number?, retired: boolean? } } = {
	CBRT = { x = -22.5, z = -104.5 },
	ZiraatA = { x = -53, z = 98 },
	ZiraatB = { x = -116, z = 47 },
	ZiraatPodium = { x = -83.5, z = 67 },
	VakifA = { x = 163.4, z = 47, sy = (221.3 + 12.9) / 221.3, sink = 12.9 },
	VakifB = { x = 163.4, z = -47, sy = (151.6 + 13.2) / 151.6, sink = 13.2 },
	HalkA = { x = 70.4, z = 97.5 },
	HalkB = { x = 68.6, z = -92 },
	KuveytTurk = { x = -113.6, z = -41, retired = true },
	Mosque = { x = 397.3, z = -5.7, sy = 0.68 },
}

local function placeHeroes(data: any, root: Model)
	local towers = root:FindFirstChild("Towers") :: Model?
	if not towers then
		local t = Instance.new("Model")
		t.Name = "Towers"
		t.Parent = root
		towers = t
	end
	assert(towers)
	local store = game:GetService("ServerStorage")
	local retired = store:FindFirstChild("IFC_RetiredMeshes")
	if not retired then
		local f = Instance.new("Folder")
		f.Name = "IFC_RetiredMeshes"
		f.Parent = store
		retired = f
	end
	assert(retired)
	-- freshly imported models arrive in Workspace as "Scene" or under their id; adopt them by mesh-part prefix
	local candidates = {}
	for _, src in { workspace :: Instance, towers :: Instance, retired :: Instance } do
		for _, c in src:GetChildren() do
			if c:IsA("Model") and c ~= root then
				table.insert(candidates, c)
			end
		end
	end
	local placed = {}
	for _, model in candidates do
		local id: string? = nil
		for _, d in model:GetDescendants() do
			if d:IsA("MeshPart") then
				id = string.match(d.Name, "^(%w+)_")
				break
			end
		end
		local hero, at = id and data.heroes[id], id and HEROES[id]
		if id and hero and at then
			model.Name = id
			if math.abs(model:GetScale() - M) > 1e-3 then
				model:ScaleTo(M)
			end
			-- The importer turns the GLB scene 180 degrees about Y (glTF +X/+Z arrive as Roblox -X/-Z). Turn it back once.
			local turn = if model:GetAttribute("IFCImportYawFixed") then 0 else math.pi
			model:SetAttribute("IFCImportYawFixed", true)
			local yaw = select(2, model:GetPivot():ToEulerAnglesYXZ()) + turn
			local pivot = CFrame.new(at.x * M, 0, at.z * M) * CFrame.Angles(0, yaw, 0)
			model:PivotTo(pivot)
			local sy, sink = at.sy or 1, (at.sink or 0) * M
			for _, d in model:GetDescendants() do
				if d:IsA("MeshPart") then
					-- remember the imported size and height once, so repeated builds never stack the stretch
					local size, y = d:GetAttribute("IFCSize"), d:GetAttribute("IFCHeight")
					if typeof(size) ~= "Vector3" or typeof(y) ~= "number" then
						size, y = d.Size, d.Position.Y
						d:SetAttribute("IFCSize", size)
						d:SetAttribute("IFCHeight", y)
					end
					d.Size = Vector3.new(size.X, size.Y * sy, size.Z)
					d.CFrame = d.CFrame.Rotation + Vector3.new(d.Position.X, y * sy - sink, d.Position.Z)
					local key = string.match(d.Name, "^%w+_(%w+)")
					local mat = key and hero.materials[key]
					if mat then
						d.Material = (Enum.Material :: any)[mat.material]
						d.Color = Color3.fromRGB(mat.color[1], mat.color[2], mat.color[3])
						d.Reflectance = mat.reflectance
						d.Transparency = mat.transparency
					end
					d.Anchored = true
				end
			end
			model.Parent = if at.retired then retired else towers
			placed[id] = true
		end
	end
	return placed
end

-- Bank lettering on the mesh towers.
local function signs(parent: Instance)
	local m = Kit.model(parent, "Signs")
	local pale, dark = Color3.fromRGB(240, 238, 230), Color3.fromRGB(52, 56, 58)
	local function face(x: number, z: number, nx: number, nz: number): Kit.Edge
		return { x = x, z = z, ux = -nz, uz = nx, nx = nx, nz = nz, L = 10, a = 0, b = 0 }
	end
	-- atrium wall between the Ziraat wings, and the branch door on the spine
	Kit.sign(m, face(-80, 72.4, 0, -1), 0, 13, 0.4, 14, 1.8, "Ziraat Bankası", dark)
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
	local known = { Towers = true }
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
	local placed = placeHeroes(data, root)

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
	return { parts = parts, heroes = placed, seconds = timing }
end

return Campus
