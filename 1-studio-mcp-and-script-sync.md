# 1. Connecting Claude Code to Roblox Studio

How the code gets from your disk into Studio (**Script Sync**) and how Claude drives Studio (**the Studio MCP server**).
Set up both once, at the start of a project.

```
 your repo (git)                     Roblox Studio
 ───────────────                     ─────────────
 src/Server   ◄── Script Sync ──►   ServerScriptService/Server
 src/Client   ◄── Script Sync ──►   StarterPlayer/StarterPlayerScripts/Client
 src/Shared   ◄── Script Sync ──►   ReplicatedStorage/Shared

 Claude Code ──── MCP (StudioMCP) ───► runs Luau in Edit / Server / Client,
                                        starts & stops playtests, screenshots,
                                        clicks, keys, reads logs
```

Claude edits files on disk with its normal tools. Script Sync moves them into Studio. Claude then tests them in Studio
through MCP. You never paste code by hand.

---

## What to install

| Tool | Why | How |
|---|---|---|
| Roblox Studio | the game | roblox.com |
| Claude Code | the agent | see claude.com/claude-code (CLI or desktop app) |
| git + a GitHub repo | history, and Claude's commits | `git init` in the project folder |
| Luau CLI (`luau`, `luau-analyze`, `luau-compile`) | lint, and running game logic outside Studio | `brew install luau` |
| Python 3 | the small helper tools in `templates/tools` | already on a Mac |
| ffmpeg (optional) | turning your playtest videos into contact sheets Claude can read | `brew install ffmpeg` |

---

## Step 1: Script Sync (disk ⇄ Studio)

Script Sync is built into Studio. It keeps a Studio folder and a folder on disk in step, both ways.

1. Make the repo: `src/Server`, `src/Client`, `src/Shared` (empty is fine).
2. In Studio, make the three folders: `ServerScriptService.Server`,
   `StarterPlayer.StarterPlayerScripts.Client`, `ReplicatedStorage.Shared`.
3. Select all three in the Explorer, right-click, choose the sync option, and pick the repo's `src` folder.
   Studio files each one under its own name (`src/Server`, ...).
4. Check it worked: add a comment to a file on disk, and within about a second the script's source in Studio should show it.

**File names** say what kind of script each file is. Studio writes these names itself; this project's are:

| File | Studio instance |
|---|---|
| `Main.server.luau` | Script |
| `Hud.local.luau` | LocalScript |
| `Physics.luau` | ModuleScript |

### Script Sync rules (break them and data can silently go missing)

- The synced folders hold **only** Script, LocalScript, ModuleScript and Folder. Parts, UI, RemoteEvents and the
  rest live elsewhere. The simplest way: have your main server script **create the remotes at run time**.
- **No attributes or tags on synced scripts.** Sync ignores them, and they get lost.
- **Script names must be unique within a folder**, and work as file names.
- Inside the synced folders you can nest folders by topic (`src/Client/UI`, `src/Server/Body`, ...). Keep script
  names unique across the whole synced folder anyway, so a search by name never finds two.

### When the link breaks (it will)

The link drops without warning. Seen so far:

- the Mac slept with Studio open (lid closed): "crash during sync auto-resume ... disabling for this session";
- Studio crashed, or the computer restarted. Studio reopens the last **saved** place, so its scripts can be older than your files;
- **"Publish to Roblox As"** made a copy, and the copy isn't linked;
- just **one** of the three folders dropping while the other two stayed linked.

**Check the link at the start of every test session.** Either:
- add a probe comment to one file in *each* folder and read that script's `Source` in Studio, or
- compare `#script.Source` in Studio with `wc -c` of the file on disk for a few scripts.

If it's off: stop the sync in Studio (keep the **disk** copy if it asks), then sync the folders to `src` again.

> A test on stale code proves nothing. Most "my fix didn't work" moments in this project came from Studio running
> old code.

### Moving or renaming the project folder

The MCP registration and Claude's memory are both tied to the folder's path. If you move it:
1. Stop Sync in Studio (keep files).
2. Move the folder.
3. `claude mcp remove Roblox_Studio` in the old path, and `claude mcp add ...` (below) in the new one.
4. Copy `~/.claude/projects/<old-path-slug>/memory` to the new slug. The slug is the path with every
   non-alphanumeric character replaced by `-`.
5. Sync the three folders to the new `src` again.

---

## Step 2: The Studio MCP server (Claude ⇄ Studio)

Studio ships its own MCP server. Claude Code talks to it, and through it to the open Studio window(s).

1. **In Studio:** turn on **"Enable Studio as MCP server"** (in the Assistant's settings). Studio has to be
   open for the tools to work.
2. **In a terminal, in your project folder:**
   ```sh
   # macOS (the binary sits inside the Studio app):
   claude mcp add Roblox_Studio -- /Applications/RobloxStudio.app/Contents/MacOS/StudioMCP
   ```
   On Windows, the `StudioMCP` executable is in Studio's install folder. Check Roblox's MCP docs for the current path.
   This adds it at **local** scope (this folder only). Add `--scope user` to have it in every project.
3. **Restart Claude Code.** MCP tools only load in sessions started *after* the server was added.
4. Check: `claude mcp list` should show `Roblox_Studio ... ✔ Connected`.

### The tools you'll use most

| Tool | What it does |
|---|---|
| `list_roblox_studios` | Lists open Studio windows and their ids. **Every call needs a `studio_id`.** The id changes after Studio restarts or the network drops, so list again when a call fails. |
| `get_studio_state` | Edit or Play mode. **Call it first, every time** (see etiquette below). |
| `execute_luau` | Runs Luau in the **Edit**, **Server** or **Client** datamodel. This is the main testing tool. |
| `start_stop_play` | Starts and stops a playtest. |
| `script_grep` / `script_read` / `script_search` | Reads the scripts as Studio has them, which is how you check that sync delivered your change. |
| `get_console_output` | The Output window. Only gives the **start** of the log; see the debugging guide for catching errors properly. |
| `screen_capture` | A screenshot of the viewport (it can set a camera position). |
| `user_mouse_input` / `user_keyboard_input` | Real input into the playtest. |
| `inspect_instance`, `search_game_tree`, `list_place` | Reading the place's instance tree. |
| `list_roblox_skills` / `get_roblox_skill` / `get_best_practices` | Roblox's own current guides. Roblox changes faster than any model's training, so have Claude check these before building on an engine API. |

### Studio is shared: etiquette for Claude

You and Claude use the **same** Studio window. Put these rules in your `CLAUDE.md` (the template has them):

- Call `get_studio_state` before anything else.
- **Never stop a playtest Claude didn't start.** If Studio is already in Play mode, it's probably you playing.
  (Our rule: if your playtest has sat idle for 30 minutes after you gave Claude a task, it may stop it and must say so.)
- Leave Studio in **Edit** mode when done.
- **Never publish.** You publish.
- Settings Claude changes for a test (simulated lag, graphics quality) must be put back, because they persist into your playtests.
- With two places open (two games, or two branches), Claude names the right window by `studio_id` on every call.

---

## Step 3: Tell Claude about the project (`CLAUDE.md`)

Claude Code reads `CLAUDE.md` in the project root at the start of every session. Use it for things that are true every
session: the layout, the sync rules, the debug hooks, the testing rules, the commit style. Start from
[`templates/CLAUDE.md`](templates/CLAUDE.md).

Claude also keeps **memory** (`~/.claude/projects/<slug>/memory/`): facts learned along the way, like "the mouse tool's
y is off by 58 px" or "the developer wants X". Guide 3 covers what goes where.

---

## Checklist: a new project from zero

- [ ] `git init`, make `src/Server`, `src/Client`, `src/Shared`, copy in `templates/`
- [ ] Studio: make the three folders, Script Sync them to `src`, probe the link
- [ ] Studio: "Enable Studio as MCP server"
- [ ] `claude mcp add Roblox_Studio -- <path to StudioMCP>`, restart Claude Code, `claude mcp list`
- [ ] Fill in `CLAUDE.md`
- [ ] Ask Claude: *"list the Roblox studios, get the state, and run `print('hello')` in Edit"*: if that works, you're connected
- [ ] Add the debug hook (guide 2) before the first real feature
