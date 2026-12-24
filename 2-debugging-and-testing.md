# 2. Debugging and testing

How Claude checks its own work before telling you something works. The short version: **cheap checks first, then
the game in Studio through debug hooks and scenarios, then what the player actually sees.**

```
 1. lint                 seconds   names that don't exist, unused locals, scripts that won't compile
 2. logic outside Studio seconds   pure game logic run in the luau CLI, thousands of cases
 3. debug hooks          seconds   poke the running game from execute_luau: reset, force an outcome, inspect state
 4. scenario suite       minutes   fixed, repeatable tests with numbers: pass / fail / why
 5. the player's view    minutes   client-side checks, screenshots, contact sheets, real mouse and keys
 6. your playtest        you       a SHORT checklist from Claude, not "go play and see"
```

---

## Why this much? The verification gap

Early on, the same thing kept happening: Claude said "fixed", and the developer found it still broken. The causes,
in order of how often:

- **Studio was running old code** (sync dropped, or the playtest started before sync delivered the file).
- **The test measured the server, but the bug was on the client.** The server's numbers were fine while the client
  drew something else.
- **A number stood in for the look.** A lean angle said "limping", but on screen it wasn't.
- **The wrong case was tested.** The dummy stood still, while the bug happened while walking. One branch of the code
  was tested, and the bug was in the other.
- **A loose pass threshold.** "Touching" counted within 0.8 studs while the hand visibly hovered short.
- **One run.** Physics varies from run to run. A fix that passes once can fail 3 in 4.
- **A "flaky" test that was really the bug.** A test failing 1 run in 4 for days turned out to be the exact bug the
  player later saw.

The rules that came out of it (put them in `CLAUDE.md`):

- Check the **visible** outcome, on the **client**, for what you actually complained about.
- **Test every branch** that leads to the behaviour, under the **player's conditions** (moving, lagging, on a phone).
- **Run the old code under the same test.** If the old code passes too, the test proves nothing.
- **Repeat physics tests 4-8 times** and report the rate (e.g. "6 of 8").
- A recurring flake is a bug until shown otherwise.
- **Never weaken or delete a test to make it pass.** If a check seems wrong, look at the failing case (screenshot) first.
- Report each check as **pass / fail / not checked**, with numbers. Say "improved" when it's partial.

---

## 1. Lint (before Studio)

`templates/tools/lint.sh` runs every script through:

- **`luau-analyze`**: names used but never defined (Studio only notices when that line *runs*, so a scenario can pass
  while a constant is silently `nil`), unused locals, a local that shadows another, a top-level local used above its own line.
- **`nameclash.py`**: a module field defined twice (`function M.x` and later `M.x = ...`). The later one silently wins.
- **`locals.py`**: compiles every script with `luau-compile` and warns when a script's main body is near **Luau's limit of
  200 locals in use at once**. One over and the script doesn't compile at all, and Studio only says so when the game
  starts (in this project, the whole HUD vanished). Fix: wrap single-use parts in `do ... end` or move them to a module.

```sh
sh tools/lint.sh      # run from the repo root; "lint: clean" when nothing's wrong
```

Also: very big scripts (200k+ characters) still run through Script Sync, but are slow to type-check, and can't be
written through `execute_luau`. Split them where it reads well.

---

## 2. Game logic outside Studio

Anything that's pure maths (damage, health, an economy, a physiology model) can run in the `luau` command line with
a small file of stubs standing in for the few Roblox APIs it touches. In this project, 20 simulated minutes of the
body take about 0.02 s, so a test can sweep **every injury x every timing** in seconds, while Studio is busy.

- One runner (`sim.py`) loads the modules the way the game does and runs a test file. An error fails it.
- Stubs **error on anything they don't have**, so a new Roblox dependency shows up at once.
- Good tests to have: "same result at a big time step as at a small one" (catches lag-dependent bugs),
  "same output before and after a refactor" (sum thousands of random cases into one checksum).

It can't test anything between the logic and the player (physics, UI, input). One Studio scenario confirms after.

---

## 3. Debug hooks: Claude's handle on the running game

**The problem:** `execute_luau` runs in its own VM. If it `require`s one of your game's ModuleScripts it gets a **fresh,
separate copy**, with empty state. `_G` isn't shared with the game's scripts either. So Claude can't reach the game's
state directly.

**The fix:** the game itself exposes a **BindableFunction** in Studio only, and Claude calls it from `execute_luau`:

```lua
-- from execute_luau, Server datamodel
local hook = game.ServerStorage.DebugHook
hook:Invoke("reset")                         -- back to a clean state
hook:Invoke("set", { health = 0.3 })         -- force numbers
hook:Invoke("hit", { part = "Head", variant = "cut through" })  -- force an exact outcome
return hook:Invoke("inspect")                -- plain numbers describing the state right now
```

See [`templates/src/Server/Tests/DebugHook.server.luau`](templates/src/Server/Tests/DebugHook.server.luau).

Patterns that paid off:

- **Studio only.** `if not RunService:IsStudio() then return end` at the top, so it never ships.
- **Server hooks in `ServerStorage`, client hooks on `LocalPlayer`** (a BindableFunction made by a LocalScript), called from
  the Client datamodel. Ours included:
  - a **Recorder** (the last 60 s of every dummy's parts, as the client drew them; lays out a contact sheet on screen);
  - a **Watchdog** (watches invariants every frame: parts gone, flung or NaN, UI text jittering more than 6x a second);
  - a **TestKit** that fires a *real* weapon as the player would.
- **Force outcomes.** Anything random gets a `variant` argument that forces one result, so every branch can be tested.
- **`inspect` returns numbers, not prose.** State, targets, timers, which branch the code is in. Use it before guessing.
- **Expose internals through the hook**, never by `require` from `execute_luau`.
- **Test switches as workspace attributes** (`TestStand`, `TestSeed`, `TestNoRetry`, `TestNoBlunt`, ...): one attribute
  turns a behaviour off in the same playtest, for A/B comparisons.
- **A hook that skips the real input path can hide bugs.** Ours had a "move" command that worked while the real
  keys did nothing. Where real input exists, drive it (next sections).

---

## 4. The scenario suite

A scenario is a fixed recipe: **reset → do something exact → watch for N seconds → judge it with numbers.**
See [`templates/src/Server/Tests/Scenarios.luau`](templates/src/Server/Tests/Scenarios.luau) for a minimal runner.

```lua
-- from execute_luau (Server datamodel)
game.ServerStorage.DebugHook:Invoke("run", { "partFallsAndRests" })  -- returns at once, runs in the background
-- then, every 20-25 s:
return game.ServerStorage.DebugHook:Invoke("results")                -- { done, current, results = {...} }
```

How it works in this project:

- **Every scenario samples ~10x a second** and checks general invariants (part missing, NaN, flung, joint pulled apart,
  moving impossibly fast) as well as its own expectations, and **records server errors** through `LogService.MessageOut`.
  A scenario with a script error fails, even if its numbers look fine.
- **Failure messages carry the numbers** ("hips 0.4-1.9, down at 2.1 s, hand gap 0.31"), so a failure can be diagnosed
  without running it again.
- **Seeded randomness.** The runner calls `math.randomseed(seed)` per scenario, so runs repeat. Cosmetic randomness uses
  its **own `Random.new()`**. Otherwise adding a random wound decal shifts every later draw and flips unrelated tests.
  A `TestSeed` attribute overrides the seed to check a borderline test on other draws.
- **Auto-retry is a trap.** A scenario that fails and then passes is a `pass` marked `flaky`. Read `flaky` and the first
  failure, not just the pass count. Use `TestNoRetry` after movement changes.
- **One scenario per new behaviour**, and a line in `tools/rigorous-check.md` (the list of every known behaviour to
  check again after big changes).
- **Run related scenarios after every change; run the full suite after a big one.** Ours grew to 600+ scenarios and about 2 h.

### Keep `execute_luau` calls short

- Calls over ~110 s get moved to the background or time out. Long waits (70-100 s) have **ended the playtest** or
  dropped the connection.
- So: **start work in `task.spawn`, return at once, then poll with ≤25 s waits.** For anything longer than ~2 minutes, have
  it write its result to a StringValue or attribute and read that later.

---

## 5. Seeing what the player sees

### Before every test

1. **Did sync deliver the change?** After writing a file, `script_grep` for a string **only the new version has**,
   *before* `start_stop_play`. (Writing a file and starting the playtest in the same batch has run the previous code.)
   For a LocalScript, read its `.Source` from the Client datamodel too.
2. **A running playtest keeps the old code.** Edits need a stop and start. Wait a second or two after saving.
3. **After every start, read BOTH logs.** A syntax error in one module stops the whole server: hooks go missing, and clients
   wait on remotes forever. `get_console_output` only shows the start, so in both the Server and Client datamodels:
   ```lua
   local errs = {}
   for _, m in game:GetService("LogService"):GetLogHistory() do
       if m.messageType == Enum.MessageType.MessageError then table.insert(errs, m.message) end
   end
   return errs
   ```
   For errors during a test, connect `LogService.MessageOut` at the start and store into a table.

### Screenshots and the camera

- The default camera script fights you. Pin the camera from the Client datamodel:
  `RunService:BindToRenderStep("TestCam", Enum.RenderPriority.Last.Value + 1, function() cam.CFrame = ... end)`,
  and **unbind it after** (make it nil-safe if it follows a part that can be destroyed).
- Move or hide your own avatar (accessories block the view): `LocalTransparencyModifier`.
- **One `screen_capture` at a time, alone in its message.** Two at once hang for 120 s.
- `screen_capture` leaves out `AlwaysOnTop` BillboardGuis and Roblox's own UI. Turn AlwaysOnTop off for the picture.
- Fresh playtests may show a tutorial or loading screen over everything. Disable it on the client first.
- Studio's graphics level may hide lighting/shadows. Raise `settings().Rendering.QualityLevel` for the picture, **then put it back**.

### Motion: don't judge it from one screenshot

- **Contact sheets.** Record parts every frame on the client, then lay out N moments x 3 angles (front, side, above) in one
  image: 24 views for the cost of one screenshot. This caught more motion bugs than any number.
- **Time series.** Log joint angles and heights every Heartbeat during the event and read the numbers.
- **Without Studio drawing** (its window hidden): dump part positions and rotations from the server to text and render boxes
  with `templates/tools/boxview.py` (Python + ffmpeg).
- **Compare client and server.** Animated or client-solved parts are only right on the client. Measure there.

### Real input

- `user_keyboard_input`: hold W with keyDown, wait, keyUp. `Humanoid:MoveTo` does **not** set `MoveDirection`, so
  code keyed on input never fires under it. (With Roblox's new input actions, `MoveAction:Fire(Vector2.new(0, 1))` walks like W.)
- **W moves relative to the camera.** Put the camera behind the player first.
- **Mouse y is offset by the top bar** (58 px here): to click a world point, take `WorldToViewportPoint(p)` and subtract
  `GuiService:GetGuiInset().Y`. And `user_mouse_input` sets the camera to **Scriptable** and leaves it there, so set it back to Custom.
- **GUI buttons: click by `instance_path`**, not x/y (x/y doesn't fire `Activated`). Give buttons and their parents unique
  names, or the path isn't found. Or set `GuiService.SelectedObject` and press Return.
- `Tool:Activate()` from the Client datamodel fires a tool where a synthetic click doesn't.
- **Never send Escape unless a game panel is surely open.** With none, it opens Roblox's menu (invisible in screenshots),
  which then eats every key. Only a restart fixes it.
- Mobile: Studio's **Device Simulator** for layout, plus a workspace attribute (ours: `TestTouch`) that makes the client
  behave as a touch screen. For a real phone, an Android emulator driven by `adb` (screencap, input tap/swipe).

### Lag and performance

- **Simulated lag:** `settings().Network.IncomingReplicationLag = 0.2` from execute_luau reproduces "only happens online"
  bugs. **It persists across playtests: set it back to 0.**
- **Frame counts in Studio lie.** In the background Studio draws a steady 15 fps, and RenderStepped stops entirely when
  the window is hidden (screenshots and mouse input then time out). Judge work, not fps:
  `Stats.HeartbeatTime`, `PhysicsStepTime`, `RenderCPUFrameTime`, and `ScriptProfilerService` from execute_luau
  (`ServerStart` / `ClientStart(player)` ... `RequestData`).
- **GPU cost:** draw calls and triangles (`Stats.SceneDrawcallCount`, `SceneTriangleCount`, shadow counts) with the
  camera pinned at the player's viewpoint, hiding candidates one by one. (This found Creator Store cars at 89% of a view's triangles.)
- Measure **before and after** a change, with the same load (ours: 12 dummies awake).

---

## Finding regressions

- **A/B in one playtest:** put the new behaviour behind a workspace `TestNo...` attribute and run 10 with, 10 without.
- **Bisect:** `git checkout <old-sha> -- src` (sync picks it up), restart, run the scenario 4-8 times, then
  `git checkout HEAD -- src`. Flaky scenarios need several runs per side.
- **Look at the failure before rewording a check.** A message like "wall in 1 piece" was read as "unbroken" for a morning;
  a screenshot showed the real bug.

---

## Your playtest videos

Drop screen recordings in a gitignored folder (ours: `gameplay/Unresolved/recent/`) and name them in your bug report
("see Blood1"). Claude can't watch video, but it can read **contact sheets**:

```sh
ffmpeg -i Blood1.mov -vf "fps=10,crop=1100:1000:300:600,scale=550:-1,tile=6x5" -frames:v 1 sheet.png
ffmpeg -ss 00:00:03.5 -i Blood1.mov -frames:v 1 frame.png     # one moment, zoomed
```
