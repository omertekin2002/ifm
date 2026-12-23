--!strict
-- Keys, gamepad and touch buttons in one place (Input Action System).
local player = game:GetService("Players").LocalPlayer
local Controls = {}

local function context(name: string): InputContext
	local c = Instance.new("InputContext")
	c.Name = name
	c.Priority = 1500
	c.Sink = false
	c.Parent = player:WaitForChild("PlayerGui")
	return c
end

local function action(parent: InputContext, name: string, keys: { Enum.KeyCode }): InputAction
	local a = Instance.new("InputAction")
	a.Name = name
	a.Type = Enum.InputActionType.Bool
	for _, k in keys do
		local b = Instance.new("InputBinding")
		b.KeyCode = k
		b.Parent = a
	end
	a.Parent = parent
	return a
end

local K = Enum.KeyCode
Controls.foot = context("FootControls")
Controls.run = action(Controls.foot, "Run", { K.LeftShift, K.ButtonL3 })
Controls.up = action(Controls.foot, "Up", { K.Space, K.ButtonA })
Controls.down = action(Controls.foot, "Down", { K.C, K.LeftControl, K.ButtonB })
Controls.fly = action(Controls.foot, "Fly", { K.F, K.DPadUp })
Controls.general = context("GeneralControls")
Controls.menu = action(Controls.general, "Cars", { K.V, K.DPadDown })
Controls.car = context("CarControls")
Controls.car.Enabled = false
Controls.handbrake = action(Controls.car, "Handbrake", { K.LeftShift, K.ButtonB })
Controls.lights = action(Controls.car, "Lights", { K.L, K.DPadLeft })
Controls.horn = action(Controls.car, "Horn", { K.H, K.ButtonL3 })
Controls.reset = action(Controls.car, "Upright", { K.R, K.DPadRight })

-- A screen button does the same as the key
function Controls.button(a: InputAction, b: GuiButton)
	local binding = Instance.new("InputBinding")
	binding.UIButton = b
	binding.Parent = a
end

return Controls
