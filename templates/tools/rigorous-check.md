# Rigorous check

Run after every long or unattended session, and after any big change: every behaviour the game is known
to have, checked again. Report each item as **pass**, **fail** or **not checked**, with numbers.
**Add a line whenever a new behaviour goes in.**

## 0. Before Studio

- `sh tools/lint.sh` is clean.
- Script Sync is linked (probe one script in each synced folder).

## 1. Scenario suite (server)

- `DebugHook:Invoke("run")`, poll `Invoke("results")`. Note the count, every failure's message, and any
  script errors. Re-run each failure 3+ times: report the rate, not "flaky".

## 2. The player's side (client)

- Logs: no MessageError in the Server or Client datamodel after start.
- HUD / menus on desktop and on a phone layout (Device Simulator).
- <Your game's core loop, done with real input: e.g. equip the weapon, hit a target, see the effect.>

## 3. Performance

- Server frame time (`Stats.HeartbeatTime`, `PhysicsStepTime`) and client draw calls under the standard
  load (<e.g. 12 enemies awake>), before and after the session's changes.

## 4. Behaviours (one line each, newest last)

- <behaviour>: <how to check it> (scenario `<name>` or manual steps)
