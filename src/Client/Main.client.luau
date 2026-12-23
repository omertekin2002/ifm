--!strict
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local studioLog = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("StudioLog"))

require(script.Parent.Movement).start()
task.spawn(require(script.Parent.Driving).start)
require(script.Parent.Menu).start()
studioLog("Client ready")
