# Roblox + Claude Code workflow

A handoff from building a physics ragdoll game in Roblox Studio with Claude Code as the main programmer: how it was
wired, how bugs got found and checked, and how the day-to-day work ran. Use it as a starting point for your own game.

## Read in this order

| | Guide | What's in it |
|---|---|---|
| 1 | [Connecting Claude Code to Roblox Studio](1-studio-mcp-and-script-sync.md) | **Script Sync** (files on disk ⇄ Studio), the **Studio MCP server** (Claude drives Studio), sharing Studio with Claude, `CLAUDE.md`, a from-zero checklist |
| 2 | [Debugging and testing](2-debugging-and-testing.md) | lint, running logic outside Studio, **debug hooks**, the **scenario suite**, screenshots/contact sheets/real input, lag and performance, regressions, reading your videos |
| 3 | [Working with Claude](3-working-with-claude.md) | where knowledge lives (CLAUDE.md vs memory), how a session runs, bug lists, commits, overnight sessions, token costs, assets |

## Starter files (`templates/`)

Copy these into your new game's repo and adjust:

```
templates/
├── CLAUDE.md                          project instructions Claude reads every session (fill in the <...> parts)
├── src/Server/Tests/
│   ├── DebugHook.server.luau          Studio-only BindableFunction Claude calls from execute_luau
│   └── Scenarios.luau                 minimal scenario runner + one example test
└── tools/
    ├── lint.sh                        luau-analyze + nameclash + locals, run before every Studio test
    ├── nameclash.py                   a module field defined twice
    ├── locals.py                      warns before a script hits Luau's 200-locals limit
    ├── boxview.py                     renders part positions dumped from the server as front/side/top images
    └── rigorous-check.md              the list of every behaviour to check again after big changes
```

## Quick start

```sh
# 1. Start your game's repo from this one (or press "Use this template" on GitHub)
mkdir my-game && cd my-game && git init
cp -R ../roblox-claude-workflow/templates/. .
mkdir -p src/Client src/Shared

# 2. Tools
brew install luau ffmpeg

# 3. Connect Claude to Studio (Studio open, "Enable Studio as MCP server" on)
claude mcp add Roblox_Studio -- /Applications/RobloxStudio.app/Contents/MacOS/StudioMCP
claude mcp list        # Roblox_Studio ... ✔ Connected

# 4. In Studio: Script Sync the three folders to ./src (guide 1), then start Claude Code here
claude
```

Then ask Claude: *"Read CLAUDE.md, list the Roblox studios, get the state, start a playtest, run the
partFallsAndRests scenario through the DebugHook and tell me the result."* If that works end to end, you're set up.

## Notes

- Paths shown are macOS. On Windows the MCP server binary and Homebrew steps differ.
- The template Luau passes `luau-analyze` and the helper scripts were run on sample input, but the templates
  haven't been run in a Studio playtest. Try the quick-start check above first.
- Roblox's APIs change fast. Have Claude call the Studio MCP's `get_best_practices` and `list_roblox_skills` before it
  builds on an engine feature, rather than trusting what it remembers.
