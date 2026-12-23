--!strict
-- Buttons at the left edge, the car menu, the speedometer and a line of hints. Same on computer, phone and gamepad.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Players = game:GetService("Players")
local ProximityPromptService = game:GetService("ProximityPromptService")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")
local GuiService = game:GetService("GuiService")
local Cars = require(ReplicatedStorage:WaitForChild("Shared").Cars)
local Controls = require(script.Parent.Controls)
local Driving = require(script.Parent.Driving)
local Movement = require(script.Parent.Movement)
local player = Players.LocalPlayer

local DARK, SOFT, INK, DIM, GREEN = Color3.fromRGB(20, 27, 34), Color3.fromRGB(38, 48, 57), Color3.fromRGB(244, 246, 247), Color3.fromRGB(172, 184, 192), Color3.fromRGB(38, 128, 104)
local BOLD, PLAIN = Font.fromEnum(Enum.Font.GothamBold), Font.fromEnum(Enum.Font.GothamMedium)
local Menu = {}

local function make(class: string, parent: Instance?, props: { [string]: any }): any
	local i = Instance.new(class) :: any
	for k, v in props do
		i[k] = v
	end
	if parent then
		i.Parent = parent
	end
	return i
end
local function round(parent: Instance, px: number)
	make("UICorner", parent, { CornerRadius = UDim.new(0, px) })
end
local function text(parent: Instance, props: { [string]: any }): TextLabel
	local t = make("TextLabel", nil, { BackgroundTransparency = 1, FontFace = PLAIN, TextColor3 = INK, TextSize = 15, TextXAlignment = Enum.TextXAlignment.Left })
	for k, v in props do
		t[k] = v
	end
	t.Parent = parent
	return t
end

function Menu.start()
	local gui = make("ScreenGui", nil, { Name = "IFM", ResetOnSpawn = false, ZIndexBehavior = Enum.ZIndexBehavior.Sibling, DisplayOrder = 5, ScreenInsets = Enum.ScreenInsets.DeviceSafeInsets })
	local scale = make("UIScale", gui, {})
	local function fit()
		local s = workspace.CurrentCamera.ViewportSize
		scale.Scale = math.clamp(math.min(s.X / 1000, s.Y / 560), 0.68, 1.25)
	end
	workspace.CurrentCamera:GetPropertyChangedSignal("ViewportSize"):Connect(fit)
	fit()

	-- left edge
	local bar = make("Frame", gui, { Name = "Buttons", AnchorPoint = Vector2.new(0, 0.5), Position = UDim2.new(0, 12, 0.42, 0), Size = UDim2.fromOffset(118, 140), BackgroundTransparency = 1 })
	make("UIListLayout", bar, { Padding = UDim.new(0, 8), SortOrder = Enum.SortOrder.LayoutOrder })
	local function tool(name: string, order: number): (TextButton, TextLabel)
		local b = make("TextButton", bar, { Name = name, LayoutOrder = order, Size = UDim2.fromOffset(118, 40), BackgroundColor3 = DARK, BackgroundTransparency = 0.12, AutoButtonColor = true, Text = "" })
		round(b, 10)
		text(b, { Name = "Label", Text = name, FontFace = BOLD, Position = UDim2.fromOffset(13, 0), Size = UDim2.new(1, -44, 1, 0) })
		local key = text(b, { Name = "Key", TextColor3 = DIM, TextSize = 12, AnchorPoint = Vector2.new(1, 0), Position = UDim2.new(1, -11, 0, 0), Size = UDim2.fromOffset(44, 40), TextXAlignment = Enum.TextXAlignment.Right })
		return b, key
	end
	local carsButton, carsKey = tool("Cars", 1)
	local flyButton, flyKey = tool("Fly", 2)
	local runButton, runKey = tool("Run", 3)
	Controls.button(Controls.menu, carsButton)
	Controls.button(Controls.fly, flyButton)
	runButton.Activated:Connect(function()
		Movement.always = not Movement.always
		Movement.changed:Fire()
	end)

	-- up and down while flying, handbrake and horn while driving: only on touch screens
	local pad = make("Frame", gui, { AnchorPoint = Vector2.new(1, 1), Position = UDim2.new(1, -150, 1, -26), Size = UDim2.fromOffset(74, 156), BackgroundTransparency = 1, Visible = false })
	local pads = {}
	for i, p in { { "▲", Controls.up, "fly" }, { "▼", Controls.down, "fly" }, { "Horn", Controls.horn, "car" }, { "Brake", Controls.handbrake, "car" } } do
		local b = make("TextButton", pad, { Position = UDim2.fromOffset(0, if i % 2 == 1 then 0 else 82), Size = UDim2.fromOffset(74, 74), BackgroundColor3 = DARK, BackgroundTransparency = 0.35, FontFace = BOLD, Text = p[1], TextSize = if i < 3 then 26 else 15, TextColor3 = INK })
		round(b, 37)
		Controls.button(p[2] :: InputAction, b)
		pads[b] = p[3]
	end

	-- menu
	local shade = make("TextButton", gui, { Name = "Shade", Text = "", AutoButtonColor = false, Size = UDim2.fromScale(3, 3), Position = UDim2.fromScale(-1, -1), BackgroundColor3 = Color3.new(), BackgroundTransparency = 0.55, Visible = false, ZIndex = 9 })
	local menu = make("CanvasGroup", gui, { Name = "Menu", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromOffset(640, 376), BackgroundColor3 = DARK, GroupTransparency = 1, Visible = false, ZIndex = 10 })
	round(menu, 16)
	text(menu, { Text = "Choose a car", FontFace = BOLD, TextSize = 22, Position = UDim2.fromOffset(24, 16), Size = UDim2.fromOffset(400, 30) })
	local close = make("TextButton", menu, { AnchorPoint = Vector2.new(1, 0), Position = UDim2.new(1, -14, 0, 12), Size = UDim2.fromOffset(38, 38), BackgroundColor3 = SOFT, Text = "×", FontFace = BOLD, TextSize = 26, TextColor3 = INK })
	round(close, 10)
	local status = text(menu, { TextColor3 = DIM, TextSize = 14, Position = UDim2.fromOffset(24, 321), Size = UDim2.fromOffset(440, 28) })
	local away = make("TextButton", menu, { AnchorPoint = Vector2.new(1, 0), Position = UDim2.new(1, -24, 0, 320), Size = UDim2.fromOffset(142, 30), BackgroundColor3 = SOFT, Text = "Remove my car", FontFace = PLAIN, TextSize = 14, TextColor3 = INK, Visible = false })
	round(away, 8)
	text(menu, { Text = "420i after a model by Ddiaz Design (sketchfab.com/ddiaz-design), CC BY-NC-SA 4.0, changed", TextColor3 = DIM, TextSize = 11, Position = UDim2.fromOffset(24, 351), Size = UDim2.fromOffset(590, 14) })
	local previews: { { model: Model, eye: number } } = {}
	local open, busy = false, false
	local remote = ReplicatedStorage:WaitForChild("VehicleRemotes"):WaitForChild("Spawn") :: RemoteFunction
	local function mine(): Model?
		for _, m in workspace:WaitForChild("Cars"):GetChildren() do
			if m:GetAttribute("Owner") == player.UserId then
				return m :: Model
			end
		end
		return nil
	end
	local buttons: { GuiButton } = {}
	local function show(on: boolean)
		if on == open then
			return
		end
		open = on
		if on then
			status.Text = "It appears on free ground in front of you, with you at the wheel."
			away.Visible = mine() ~= nil
			menu.Visible, shade.Visible = true, true
		end
		shade.Visible = on
		local t = TweenService:Create(menu, TweenInfo.new(0.16), { GroupTransparency = if on then 0 else 1 })
		t.Completed:Once(function()
			if not open then
				menu.Visible = false
			end
		end)
		t:Play()
		GuiService.SelectedObject = if on and UserInputService.PreferredInput == Enum.PreferredInput.Gamepad then buttons[1] else nil
	end
	Controls.menu.Pressed:Connect(function()
		show(not open)
	end)
	close.Activated:Connect(function()
		show(false)
	end)
	shade.Activated:Connect(function()
		show(false)
	end)
	local function ask(id: string)
		if busy then
			return
		end
		busy = true
		status.Text = if id == "" then "Removing…" else "Bringing the car…"
		local ok, done, why = pcall(function()
			return remote:InvokeServer(id, workspace.CurrentCamera.CFrame.LookVector)
		end)
		busy = false
		if ok and done then
			show(false)
		else
			status.Text = (ok and why) or "That didn't work. Try again."
		end
	end
	away.Activated:Connect(function()
		ask("")
	end)
	-- only cars whose model is in the game; one alone sits in the middle
	local garage = ReplicatedStorage:WaitForChild("Vehicles")
	local ready = {}
	for _, car in Cars.list do
		if garage:FindFirstChild(car.id) then
			table.insert(ready, car)
		end
	end
	for i, car in ready do
		local card = make("TextButton", menu, { Name = car.id, Text = "", AutoButtonColor = true, Position = UDim2.fromOffset((if #ready == 1 then 176 else 24) + (i - 1) * 304, 62), Size = UDim2.fromOffset(288, 252), BackgroundColor3 = SOFT })
		round(card, 12)
		table.insert(buttons, card)
		local port = make("ViewportFrame", card, { Size = UDim2.new(1, 0, 0, 168), BackgroundTransparency = 1, Ambient = Color3.fromRGB(150, 156, 162), LightColor = Color3.fromRGB(255, 250, 240), LightDirection = Vector3.new(-0.5, -1, -0.35) })
		local cam = make("Camera", port, { FieldOfView = 26 })
		port.CurrentCamera = cam
		text(card, { Text = car.name, FontFace = BOLD, TextSize = 19, Position = UDim2.fromOffset(16, 172), Size = UDim2.new(1, -32, 0, 26) })
		text(card, { Text = car.note, TextColor3 = DIM, TextSize = 14, Position = UDim2.fromOffset(16, 198), Size = UDim2.new(1, -32, 0, 20) })
		text(card, { Text = `Top speed {car.top} km/h`, TextColor3 = DIM, TextSize = 14, Position = UDim2.fromOffset(16, 218), Size = UDim2.new(1, -32, 0, 20) })
		card.Activated:Connect(function()
			ask(car.id)
		end)
		task.spawn(function()
			local template = garage:WaitForChild(car.id) :: Model
			local copy = template:Clone()
			copy:PivotTo(CFrame.identity)
			copy.Parent = port
			local size = template:GetAttribute("Size") :: Vector3
			table.insert(previews, { model = copy, eye = 0 })
			cam.CFrame = CFrame.lookAt(Vector3.new(0, 1.55, 10.6) / 0.28, Vector3.new(0, size.Y * 0.46, 0) / 0.28)
		end)
	end

	-- speed and hints
	local dash = make("Frame", gui, { AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, -44), Size = UDim2.fromOffset(150, 66), BackgroundColor3 = DARK, BackgroundTransparency = 0.2, Visible = false })
	round(dash, 14)
	local speed = text(dash, { FontFace = BOLD, TextSize = 36, Text = "0", TextXAlignment = Enum.TextXAlignment.Right, Position = UDim2.fromOffset(0, 0), Size = UDim2.new(0, 86, 1, 0) })
	text(dash, { TextSize = 14, TextColor3 = DIM, Text = "km/h", Position = UDim2.fromOffset(94, 8), Size = UDim2.new(0, 50, 1, 0) })
	local hint = text(gui, { AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, -14), Size = UDim2.fromOffset(700, 22), TextXAlignment = Enum.TextXAlignment.Center, TextSize = 14, TextStrokeTransparency = 0.55, Text = "" })

	local function refresh()
		local device = UserInputService.PreferredInput
		local keys, touch, gamepad = device == Enum.PreferredInput.KeyboardAndMouse, device == Enum.PreferredInput.Touch, device == Enum.PreferredInput.Gamepad
		local driving = Driving.car ~= nil
		carsKey.Text = if keys then "V" elseif gamepad then "D-pad ↓" else ""
		flyKey.Text = if keys then "F" elseif gamepad then "D-pad ↑" else ""
		runKey.Text = if keys then "Shift" elseif gamepad then "L3" else ""
		flyButton.Visible, runButton.Visible = not driving, not driving
		flyButton.BackgroundColor3 = if Movement.flying then GREEN else DARK
		runButton.BackgroundColor3 = if Movement.always or Movement.running then GREEN else DARK
		dash.Visible = driving
		pad.Visible = touch and (driving or Movement.flying)
		for b, kind in pads do
			(b :: any).Visible = kind == (if driving then "car" else "fly")
		end
		hint.Text = if driving
			then (if keys then "W A S D drive   ·   Shift handbrake   ·   H horn   ·   L lights   ·   R upright   ·   Space get out" else "")
			elseif Movement.flying then (if keys then "W A S D fly where you look   ·   Space up   ·   C down   ·   Shift fast   ·   F land" else "")
			else ""
		ProximityPromptService.Enabled = not driving and not Movement.flying
	end
	UserInputService:GetPropertyChangedSignal("PreferredInput"):Connect(refresh)
	Movement.changed.Event:Connect(refresh)
	Driving.changed.Event:Connect(refresh)
	refresh()
	local spin = 0
	RunService.RenderStepped:Connect(function(dt)
		if dash.Visible then
			speed.Text = tostring(math.floor(Driving.kmh + 0.5))
		end
		if menu.Visible then
			spin += dt * 0.35
			for _, p in previews do
				p.model:PivotTo(CFrame.Angles(0, spin + 0.55, 0))
			end
		end
	end)
	gui.Parent = player:WaitForChild("PlayerGui")
end

return Menu
