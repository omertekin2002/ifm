--!strict
-- Builds the whole world in Studio (Edit mode): ground, then every exported model of assets/models/.
--   local wb = game.ServerScriptService.Server.WorldBuild:Clone()
--   print(require(wb.Campus).build())                                   everything (a few minutes)
--   print(require(wb.Campus).build({ only = { BlockA = true } }))       single models, or Terrain, Floor, Vehicles = true
-- Campus frame v2, metres: X south-east along the spine, Z south-west toward the motorway, Y = 0 at the plaza.
local wb = script.Parent
local Kit = require(wb.Kit)
local Ground = require(wb.Ground)
local Models = require(wb.Models)
local M = Kit.M

local Campus = {}

-- Sun from the south-west at 38 degrees: lights every motorway-side façade, as in the official pictures.
local function light()
	local Lighting = game:GetService("Lighting")
	local want = Vector3.new(0, 0.62, 0.78).Unit
	local best, bestClock, bestLat = -2, 14, 41
	for lat = -85, 85, 2 do
		Lighting.GeographicLatitude = lat
		for clock = 6.5, 17.5, 0.1 do
			Lighting.ClockTime = clock
			local d = Lighting:GetSunDirection():Dot(want)
			if d > best then
				best, bestClock, bestLat = d, clock, lat
			end
		end
	end
	Lighting.GeographicLatitude = bestLat
	Lighting.ClockTime = bestClock
	-- Soft lighting, the default, draws no sun shadows at this scale
	Lighting.LightingStyle = Enum.LightingStyle.Realistic
	Lighting.PrioritizeLightingQuality = true
	Lighting.GlobalShadows = true
	Lighting.ShadowSoftness = 0.15
	Lighting.Brightness = 1.9
	Lighting.ExposureCompensation = -0.05
	Lighting.EnvironmentDiffuseScale = 0.25
	Lighting.EnvironmentSpecularScale = 0.5
	-- neutral ambient light: the sky's own blue made the stone façades look white-blue
	Lighting.Ambient = Color3.fromRGB(58, 57, 55)
	Lighting.OutdoorAmbient = Color3.fromRGB(164, 160, 154)
	local a = Lighting:FindFirstChildOfClass("Atmosphere") or Instance.new("Atmosphere")
	a.Density = 0.3
	a.Offset = 0.12
	a.Haze = 1.6
	a.Glare = 0.1
	a.Color = Color3.fromRGB(205, 208, 212)
	a.Decay = Color3.fromRGB(120, 134, 152)
	a.Parent = Lighting
end

function Campus.build(opts: { only: { [string]: boolean }? }?)
	local only = opts and opts.only
	local root = workspace:FindFirstChild("IFC")
	if not root then
		root = Kit.model(workspace, "IFC")
	end
	assert(root)
	local t = os.clock()
	if not only then
		-- sections of the earlier, part-built world
		for _, c in root:GetChildren() do
			c:Destroy()
		end
	end
	if not only or only.Terrain then
		Ground.terrain(require(wb.TerrainData))
	end
	local count = Models.build(root, only)
	if not only or only.Floor then
		count.floor = Models.floor(root)
		count.walls = Models.walls(root)
	end

	if not only or only.Vehicles then
		count.vehicles = require(wb.Vehicles).build()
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
	light()
	return { count = count, seconds = math.floor(os.clock() - t) }
end

return Campus
