--!strict
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local studioLog = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("StudioLog"))

studioLog("Server ready")
