-- DebugHook (Studio only): Claude's handle on the running game.
--
-- execute_luau runs in its own VM: a `require` there gets a fresh, empty copy of a module, and _G isn't
-- shared with the game's scripts. So the game exposes this BindableFunction, and Claude calls it from
-- execute_luau in the Server datamodel:
--
--     game.ServerStorage.DebugHook:Invoke("run", { "partFallsAndRests" })
--     return game.ServerStorage.DebugHook:Invoke("results")
--
-- Add a command for every thing you find yourself wanting to force or read while testing. Keep answers as
-- plain numbers and strings (tables are fine), so failures can be diagnosed without running them again.

local RunService = game:GetService("RunService")
local ServerStorage = game:GetService("ServerStorage")

if not RunService:IsStudio() then
	return -- never in a live server
end

local Scenarios = require(script.Parent.Scenarios)

local hook = Instance.new("BindableFunction")
hook.Name = "DebugHook"
hook.OnInvoke = function(command: string, value: any): any
	if command == "run" then
		-- Starts the scenarios named in `value` (all when nil) in the background; returns at once.
		return Scenarios.start(value)
	elseif command == "results" then
		return Scenarios.results()
	elseif command == "list" then
		return Scenarios.names()
	elseif command == "reset" then
		-- Put the test area back as new. Replace with your game's own reset.
		for _, child in workspace:GetChildren() do
			if child:GetAttribute("TestMade") then
				child:Destroy()
			end
		end
		return "reset"
	elseif command == "inspect" then
		-- Return the state you'd otherwise guess at, as numbers. Example: server frame timings.
		local Stats = game:GetService("Stats")
		return {
			heartbeatMs = Stats.HeartbeatTime * 1000,
			physicsMs = Stats.PhysicsStepTime * 1000,
			parts = #workspace:GetDescendants(),
		}
	end
	return "unknown command: " .. tostring(command)
end
hook.Parent = ServerStorage
