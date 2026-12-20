--!strict
local RunService = game:GetService("RunService")

return function(message: string)
	if RunService:IsStudio() then
		print(`[IFM] {message}`)
	end
end
