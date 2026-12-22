--!strict
-- Shared helpers of the campus builder. Lengths are metres in the campus frame
-- (X = south-east along the spine, Z = south-west toward the motorway, Y = 0 at the plaza deck).

local Kit = {}

Kit.M = 1 / 0.28 -- studs per metre
local M = Kit.M

function Kit.v3(x: number, y: number, z: number): Vector3
	return Vector3.new(x * M, y * M, z * M)
end

function Kit.model(parent: Instance?, name: string): Model
	local m = Instance.new("Model")
	m.Name = name
	m.Parent = parent
	return m
end

return Kit
