--!strict
-- Running and flying. The player's own computer moves the character, as Roblox does by default.
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local Controls = require(script.Parent.Controls)
local player = Players.LocalPlayer
local WALK, RUN, FLY, FAST = 16, 40, 75, 260 -- studs per second

local Movement = { flying = false, running = false, always = false, changed = Instance.new("BindableEvent") }
local rig: { hum: Humanoid, root: BasePart, move: LinearVelocity, turn: AlignOrientation }? = nil
local velocity = Vector3.zero

local function zoom(fov: number)
	local cam = workspace.CurrentCamera
	if cam then
		TweenService:Create(cam, TweenInfo.new(0.3), { FieldOfView = fov }):Play()
	end
end

function Movement.fly(on: boolean)
	local r = rig
	if not r or on == Movement.flying then
		return
	end
	if on and (r.hum.SeatPart or r.hum.Health <= 0) then
		return
	end
	Movement.flying = on
	velocity = Vector3.zero
	r.move.VectorVelocity = velocity
	r.move.Enabled, r.turn.Enabled = on, on
	r.hum.PlatformStand = on
	if on then
		-- off the ground, so that it's clear that something happened
		r.root.CFrame += Vector3.new(0, 2, 0)
	else
		local look = r.root.CFrame.LookVector
		r.root.CFrame = CFrame.lookAlong(r.root.Position, Vector3.new(look.X, 0, look.Z))
		r.hum:ChangeState(Enum.HumanoidStateType.Freefall)
	end
	Movement.changed:Fire()
end

local function setRun(on: boolean)
	Movement.running = on
	zoom(if on then 78 else 70)
	Movement.changed:Fire()
end

local function character(c: Model)
	local hum = c:WaitForChild("Humanoid") :: Humanoid
	local root = c:WaitForChild("HumanoidRootPart") :: BasePart
	Movement.flying = false
	local at = Instance.new("Attachment")
	at.Name = "FlyAttachment"
	at.Parent = root
	local move = Instance.new("LinearVelocity")
	move.Attachment0 = at
	move.ForceLimitsEnabled = false
	move.RelativeTo = Enum.ActuatorRelativeTo.World
	move.Enabled = false
	move.Parent = root
	local turn = Instance.new("AlignOrientation")
	turn.Attachment0 = at
	turn.Mode = Enum.OrientationAlignmentMode.OneAttachment
	turn.Responsiveness = 25
	turn.MaxTorque = 1e7
	turn.Enabled = false
	turn.Parent = root
	rig = { hum = hum, root = root, move = move, turn = turn }
	hum.Seated:Connect(function(on)
		if on then
			Movement.fly(false)
		end
	end)
	hum.Died:Connect(function()
		Movement.fly(false)
	end)
	Movement.changed:Fire()
end

function Movement.start()
	player.CharacterAdded:Connect(character)
	if player.Character then
		task.spawn(character, player.Character)
	end
	Controls.run.Pressed:Connect(function()
		setRun(true)
	end)
	Controls.run.Released:Connect(function()
		setRun(false)
	end)
	Controls.fly.Pressed:Connect(function()
		Movement.fly(not Movement.flying)
	end)
	RunService.PreSimulation:Connect(function(dt)
		local r = rig
		local cam = workspace.CurrentCamera
		if not r or not r.root.Parent or not cam then
			return
		end
		local fast = Movement.running or Movement.always
		if not Movement.flying then
			local want = if fast then RUN else WALK
			if r.hum.WalkSpeed ~= want then
				r.hum.WalkSpeed = want
			end
			return
		end
		-- where the camera looks is forward, also upward and downward
		local look, right = cam.CFrame.LookVector, cam.CFrame.RightVector
		local flat = Vector3.new(look.X, 0, look.Z)
		flat = if flat.Magnitude > 0.01 then flat.Unit else r.root.CFrame.LookVector
		local input = r.hum.MoveDirection
		local want = look * input:Dot(flat) + right * input:Dot(right)
		want += Vector3.yAxis * ((if Controls.up:GetState() then 1 else 0) - (if Controls.down:GetState() then 1 else 0))
		if want.Magnitude > 1 then
			want = want.Unit
		end
		velocity = velocity:Lerp(want * (if fast then FAST else FLY), 1 - math.exp(-dt * (if want.Magnitude > 0.1 then 5 else 9)))
		r.move.VectorVelocity = velocity
		local lean = math.clamp(velocity.Magnitude / FAST, 0, 1)
		local ahead = if velocity.Magnitude > 8 and math.abs(velocity.Unit.Y) < 0.98 then Vector3.new(velocity.X, 0, velocity.Z).Unit else flat
		r.turn.CFrame = CFrame.lookAlong(Vector3.zero, ahead) * CFrame.Angles(-math.rad(12 + 58 * lean) * (if velocity.Magnitude > 8 then 1 else 0), 0, 0)
	end)
end

return Movement
