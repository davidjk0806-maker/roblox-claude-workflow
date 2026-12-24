# <Your game's name>

<One paragraph: what the game is, who it's for, and the one rule that decides arguments
(e.g. "smooth and fast beats realistic on big trade-offs").>

## Layout

- `src/Server`, `src/Client` and `src/Shared` are synced by Studio's Script Sync to
  ServerScriptService/Server, StarterPlayer/StarterPlayerScripts/Client and ReplicatedStorage/Shared.
- File names: `X.server.luau` is a Script, `X.local.luau` a LocalScript, `X.luau` a ModuleScript.
- `tools/`: lint and helpers. `tools/rigorous-check.md`: every known behaviour to check again.
- `research/`: notes behind design numbers. `docs/`: how the big systems work.
- <Main code: one line per important script and what it owns.>

## Script Sync rules

- The synced folders hold only Script, LocalScript, ModuleScript and Folder. Remotes, UI and parts go
  elsewhere (Main makes the remotes at run time).
- No attributes or tags on synced scripts. Script names unique in a folder (and across the synced folder).
- Script Sync can drop a folder's link alone. Check it at the start of every Studio test (probe comment,
  or compare `#Source` in Studio with `wc -c` on disk). A test on stale code proves nothing.
- Sync isn't instant: after writing a file, `script_grep` for a string only the new version has BEFORE
  starting the playtest. A running playtest keeps the old code: stop and start it.

## Script limits

- 200 locals in use at once in a function (a script's main body too): one more and the script doesn't
  compile, and Studio only says so when it starts. `sh tools/lint.sh` warns when fewer than 10 are left.

## Testing in Studio (MCP)

- **Studio is shared with the developer:**
  - Call `get_studio_state` first. Name the right window by `studio_id` on every call.
  - Never stop a playtest you didn't start. (Exception: one of theirs idle for 30 minutes after they gave
    you a task. Say so in the report.)
  - Leave Studio in Edit mode when done. Put back any setting you changed (simulated lag, graphics level).
  - **Never publish.** The developer publishes.
- **Before a test:** `sh tools/lint.sh`.
- **After each playtest start, read the server and client logs** (`LogService:GetLogHistory()` for
  MessageError in both datamodels): one module's syntax error stops the whole server.
- **Hooks (Studio only):** `ServerStorage.DebugHook`: `reset`, `run` (scenarios), `results`, `list`,
  `inspect`, <add yours>. Client: <LocalPlayer hooks, if any>.
- **Scenarios** live in `src/Server/Tests/Scenarios.luau`. Run the related ones after a change, all after a
  big one. Add one for each new behaviour, and a line in `tools/rigorous-check.md`.
- execute_luau: keep each call under ~25 s of waiting. Start long work in `task.spawn` and poll.
- `require` from execute_luau gives a fresh copy of a module: reach game state through the hooks.

## Verifying

- Check the visible outcome on the client, for what the developer described, under the player's
  conditions (moving, lag, phone). Test every branch that leads to the behaviour.
- Run the old code under the same test before calling something fixed. Repeat physics tests 4-8 times.
- Never weaken or delete a test to make it pass.
- Report each check as pass / fail / not checked, with numbers. Say plainly what's unverified.

## Conventions

- Comments: plain sentences that say what and why. Constants in CAPS with units, citing `research/...` or
  marked *(estimate)*.
- Commit messages: what changed, why, and how it was checked (with numbers).

## Working with the developer

- They have limited time to playtest: verify yourself, then hand over a short checklist.
- Long lists: save their text word for word in `gameplay/` first, read it back numbered, answer their
  questions first, then build the whole list. Ask only when a decision is theirs (design, uploads,
  publishing, anything hard to undo).
- Say the token cost before starting background runs or many helper agents.
