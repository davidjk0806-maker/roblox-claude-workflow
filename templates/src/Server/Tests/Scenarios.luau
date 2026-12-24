-- Scenarios (Studio only): fixed, repeatable tests of the running game. Each one sets up a clean state,
-- does something exact, watches for a while, and judges what happened with numbers. Run the related
-- ones after a change, the whole list after a big one, and add one for every new behaviour.
--
-- Through DebugHook (execute_luau, Server datamodel):
--     DebugHook:Invoke("run")                       every scenario
--     DebugHook:Invoke("run", { "a", "a", "b" })    a name repeated runs that many times (physics varies: repeat!)
--     DebugHook:Invoke("results")                   { done, current, results = { { name, pass, fails, notes, seconds } } }
-- "run" returns at once; poll "results" with short waits (20-25 s a call: long execute_luau calls time out).
--
-- Rules learned the hard way:
-- - Failure messages carry the numbers, so a failure can be understood without running it again.
-- - Every scenario fails on any script error logged while it ran, whatever its own checks say.
-- - math.random is seeded per scenario so runs repeat; cosmetic randomness in the game should use its own
--   Random.new(), or a new random call anywhere shifts every later draw and flips unrelated scenarios.
--   The workspace attribute TestSeed overrides the seed, to try a borderline scenario on other draws.
-- - No automatic retry: a retry that turns a failure into a pass hides real bugs. Repeat names instead and
--   report the rate ("6 of 8").

local LogService = game:GetService("LogService")
local RunService = game:GetService("RunService")

export type Ctx = { fails: { string }, notes: { [string]: any }, seed: number, random: Random }
export type Scenario = { name: string, run: (ctx: Ctx) -> () }

local Scenarios = {}
local LIST: { Scenario } = {}
local status = { done = true, current = "", results = {} :: { any } }

-- A test area away from the map, so scenarios don't depend on it (or disturb it).
local AREA = Vector3.new(2000, 200, 0)

local function expect(ctx: Ctx, ok: boolean, message: string)
	if not ok then
		table.insert(ctx.fails, message)
	end
end

-- Anything a scenario makes is tagged, so the runner (and DebugHook "reset") can clear it.
local function make(className: string, props: { [string]: any }): Instance
	local thing = Instance.new(className)
	local writable: any = thing
	for key, value in props do
		writable[key] = value
	end
	thing:SetAttribute("TestMade", true)
	thing.Parent = workspace
	return thing
end

local function clearTestMade()
	for _, child in workspace:GetChildren() do
		if child:GetAttribute("TestMade") then
			child:Destroy()
		end
	end
end

local function waitSeconds(seconds: number, each: ((elapsed: number) -> ())?)
	local started = os.clock()
	while os.clock() - started < seconds do
		RunService.Heartbeat:Wait()
		if each then
			each(os.clock() - started)
		end
	end
end

----------------------------------------------------------------------------------------------------
-- The scenarios. Replace this example with your game's own.

table.insert(LIST, {
	name = "partFallsAndRests",
	run = function(ctx: Ctx)
		make("Part", { Anchored = true, Size = Vector3.new(40, 1, 40), Position = AREA })
		local box = make("Part", { Size = Vector3.new(2, 2, 2), Position = AREA + Vector3.new(0, 30, 0) }) :: Part
		local restedAt: number? = nil
		local fastest = 0
		waitSeconds(6, function(elapsed)
			local speed = box.AssemblyLinearVelocity.Magnitude
			fastest = math.max(fastest, speed)
			if not restedAt and speed < 0.5 and box.Position.Y < AREA.Y + 3 then
				restedAt = elapsed
			end
		end)
		ctx.notes.restedAt = restedAt
		ctx.notes.fastest = fastest
		expect(ctx, restedAt ~= nil, string.format("never came to rest (y %.1f above the floor, speed %.1f)",
			box.Position.Y - AREA.Y, box.AssemblyLinearVelocity.Magnitude))
		expect(ctx, box.Position.Y > AREA.Y, "fell through the floor")
		-- (Free fall from 28.5 studs, to where the box rests on the floor, at the place's gravity: anything well past it is a fling.)
		local expected = math.sqrt(2 * workspace.Gravity * 28.5)
		expect(ctx, fastest < expected * 1.15, string.format("too fast: %.1f studs/s, a free fall reaches %.1f", fastest, expected))
	end,
})

----------------------------------------------------------------------------------------------------
-- The runner.

local function runOne(scenario: Scenario, seed: number)
	local ctx: Ctx = { fails = {}, notes = {}, seed = seed, random = Random.new(seed) }
	math.randomseed(seed)
	clearTestMade()
	local errors = {}
	local logs = LogService.MessageOut:Connect(function(message, kind)
		if kind == Enum.MessageType.MessageError and #errors < 3 then
			table.insert(errors, string.sub(message, 1, 160))
		end
	end)
	local started = os.clock()
	local ok, err = pcall(scenario.run, ctx)
	logs:Disconnect()
	clearTestMade()
	if not ok then
		table.insert(ctx.fails, "the scenario errored: " .. tostring(err))
	end
	for _, message in errors do
		table.insert(ctx.fails, "script error while it ran: " .. message)
	end
	return {
		name = scenario.name,
		pass = #ctx.fails == 0,
		fails = ctx.fails,
		notes = ctx.notes,
		seconds = math.round((os.clock() - started) * 10) / 10,
	}
end

function Scenarios.names(): { string }
	local names = {}
	for _, scenario in LIST do
		table.insert(names, scenario.name)
	end
	return names
end

function Scenarios.start(names: { string }?): string
	if not status.done then
		return "already running: " .. status.current
	end
	local byName = {}
	for _, scenario in LIST do
		byName[scenario.name] = scenario
	end
	local queue = names or Scenarios.names()
	status = { done = false, current = "", results = {} }
	task.spawn(function()
		for _, name in queue do
			local scenario = byName[name]
			status.current = name
			if scenario then
				local seed = workspace:GetAttribute("TestSeed") or 1
				table.insert(status.results, runOne(scenario, seed))
			else
				table.insert(status.results, { name = name, pass = false, fails = { "no scenario by that name" } })
			end
		end
		status.current = ""
		status.done = true
	end)
	return "started " .. #queue
end

function Scenarios.results()
	local passed = 0
	for _, result in status.results do
		if result.pass then
			passed += 1
		end
	end
	return {
		done = status.done,
		current = status.current,
		passed = passed,
		ran = #status.results,
		results = status.results,
	}
end

return Scenarios
