--!strict
-- The cars of the menu: names, how they drive, and the headroom above the front and rear seats in metres. Speeds in km/h, accelerations in m/s² (a little livelier than the real ones).
export type Car = { id: string, name: string, note: string, top: number, pull: number, brake: number, grip: number, steer: number, rear: boolean, room: { number } }

local list: { Car } = {
	{ id = "Bmw420i", name = "Melih Abi'nin 420i", note = "Coupé · green", top = 235, pull = 7.2, brake = 15, grip = 14, steer = 33, rear = true, room = { 0.88, 0.74 } },
	{ id = "Auris", name = "Karacan'ın Auris", note = "Hatchback · grey-brown", top = 195, pull = 5.4, brake = 14, grip = 12, steer = 35, rear = false, room = { 0.95, 0.88 } },
}
local byId: { [string]: Car } = {}
for _, c in list do
	byId[c.id] = c
end

return { list = list, byId = byId }
