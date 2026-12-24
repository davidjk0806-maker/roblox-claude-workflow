# 3. Working with Claude: sessions, lists, memory, commits

How a day of work actually runs: what you hand Claude, what it hands back, and the habits that keep a long project
from drifting. Guides 1 and 2 are the plumbing; this is the routine.

---

## Where knowledge lives

| Place | What goes there | Who writes it |
|---|---|---|
| `CLAUDE.md` (repo root, in git) | Rules true every session: layout, sync rules, hooks, test rules, commit style, "never publish" | You + Claude, when a rule is settled |
| Claude's memory (`~/.claude/projects/<slug>/memory/`) | Things learned along the way: your preferences, decisions and why, tool quirks, where your files are | Claude, as it learns them |
| `tools/rigorous-check.md` (in git) | Every known behaviour of the game, to check again after big changes | Claude, a line per new behaviour |
| `research/` (in git) | Notes backing design numbers ("blood loss to unconsciousness: source X") | Claude, when it researches |
| `docs/` (in git) | How a big system works (e.g. how the body model fits together) | Claude, for itself and future you |
| A gitignored `gameplay/` folder | Your screenshots, videos, and your bug lists saved word for word | You drop files; Claude saves lists |

Rule of thumb: if it's about the **code**, it goes in the repo. If it's about **how you like to work**, or a quirk Claude
keeps tripping on, it goes in memory. Tell Claude "remember that ..." when you want something kept.

**Constants carry their source.** Every tuning number is in CAPS with units, and either cites a note in `research/` or is marked
*(estimate)*. When someone asks "why 0.28?", the answer is in the code.

---

## A session, start to finish

**At the start, Claude:**
1. reads `CLAUDE.md` (automatic) and checks git (`git status`, recent log);
2. `list_roblox_studios` → `get_studio_state` (is someone playing?);
3. probes Script Sync (guide 1);
4. reads your list.

**You give it a list.** Long lists work well, with one process:

1. **Claude saves your text word for word** into the gitignored folder first. Long sessions get summarized, and your exact
   wording must survive that.
2. **It reads the list back, numbered, in your order:** every bug, change and question, how it understood each, and
   whether it could reproduce it. **Your questions get answered first**, in that same message.
3. **Then it builds the whole list without waiting for a "go".** It states its reading of anything ambiguous and builds
   that, so a wrong guess is cheap to undo. It still stops and asks when something is yours to decide: design taste,
   anything that needs an upload or a publish, anything hard to reverse, or when you said "talk to me first".
4. **It says plainly what it couldn't reproduce.** It never guesses a cause and calls it fixed.

**At the end, you get:**
- what changed, by commit;
- each check as **pass / fail / not checked**, with numbers;
- what's **unverified**, said plainly;
- a **short checklist** for your own playtest ("hit the dummy in the knee while it walks; it should limp, not fall"),
  not an open-ended "test everything";
- for a long session, whether it's safe to clear the conversation (everything saved), or what isn't saved yet.

> Text Claude writes *between* tool calls may never reach you. Anything you need to read (questions, results,
> steps for you) belongs in the message that ends its turn.

---

## Commits

- **One change per commit**, message says **what changed, why, and how it was checked, with numbers**
  ("6 of 8 runs held the wound, was 2 of 8; lint clean; suite 612/615, the 3 fails pre-existing: ..."). Quote your own
  words when the change came from your request, so the history explains itself.
- Claude commits; **you publish** the game. Claude never publishes.
- Never commit generated junk, big media, or secrets (add them to `.gitignore`).

---

## Long unattended sessions ("overnights")

Claude can work for hours while you sleep. What made that safe:

- **A start message before you leave:** the plan, the order, and **the rough token cost**, especially for helper agents
  (5 agents reading recordings ≈ 2M tokens). Asleep is not consent: you get to say no before, not after.
- **A baseline file you own** (ours: `tools/autopilot/baseline.md`): goals in priority order, plus **hard rules that are
  never broken**: never publish, never stop your playtest, leave Studio in Edit, never weaken a test to make it pass,
  never touch the other branch. Claude may *suggest* edits to it, never make them.
- **A timestamped log** as it works, with times from `date`, never estimated (guessed times once ran 70 minutes off).
- **The rigorous check at the end:** lint, the full scenario suite, real weapons, the UI on desktop and touch,
  whatever the session touched. Every item reported pass / fail / not checked.
- **A morning report** (Claude can publish it as a private page and give you the link).
- Before a long suite, keep the computer awake (`caffeinate -dims -t 7200 &` on a Mac) and the **lid open**: sleep breaks
  the playtest and Script Sync.

---

## Tokens

Your plan has limits, and the expensive things are easy to start by accident:

- **Background or scheduled Claude runs** (a weekly report job here once ate most of a week's tokens): ask for the cost first.
- **Many helper agents at once:** a full-code review by 18 agents ≈ 7M tokens. Ask for an estimate and a cheaper split.
- Cheap habits: small models for mechanical lookups, contact sheets instead of many screenshots, a logic simulator
  instead of hours of Studio waits.

---

## Assets

- **Creator Store models:** before saving one in the place, **read every script in it, then remove all scripts**, seats,
  sounds and lights. One car model here carried adware. Keep them in ServerStorage and clone them in.
- **Blender → Studio (OBJ):** Studio makes one MeshPart per `g` group (named after it), **turns the OBJ 180° about Y**, and
  decimates meshes over 20k triangles. Have the export script write pieces pre-turned and split. Verify an import by
  reading vertices back with `AssetService:CreateEditableMeshAsync`.
- **Sounds:** Claude can't hear them, but it can measure them silently (AudioPlayer → Wire → AudioAnalyzer: loudness,
  spectrum) and count plays. You can hear Studio, so it keeps test sounds quiet and warns before playing any.
- **Uploads are yours** (decals, meshes, audio need your account). Claude prepares the files and a list.
- Lighting properties like `LightingStyle` can't be set by game scripts. Claude sets them in Edit, and **you save the place**.

---

## Two versions of one game (optional pattern)

We ran two branches of one codebase: a main game and a "sandbox" edition with extra features the main one left out.
What kept them sane:

- **Never merge.** Each side ports the other's commits **by hand** (`git cherry-pick -n` or `git apply -3`, adjusted).
- A **tag marks the last commit ported** (`git log --oneline synced..main` lists what's waiting).
- A shared **`UPDATES.md`** outside git: after every commit, each side writes what changed and whether the other side
  should take it ("port" / "this side only, because ..."), and marks entries "ported in <sha>".
- `git worktree` gives each branch its own folder, so both can be open in Studio at once, each synced to its own `src`.

If you only have one game, skip this. A single branch with editions as settings is simpler.

---

## Habits worth copying

- **Reproduce first, then fix.** Your video plus a scenario that fails is worth more than a guess.
- **When Claude's test missed a bug you found, ask it why the test missed it**, and fix the *method*, not just the code.
- **Prefer fewer, deeper changes** to a long list of shallow ones.
- **Smooth and fast beat realistic** on the big trade-offs, but keep messy physics that's *plausible*; fix only what's
  *implausible* (energy from nowhere, decisions no person would make).
- **Name settings by their on-screen label** ("the 'Body on screen' switch in Settings → Tests") so you both mean the same thing.
