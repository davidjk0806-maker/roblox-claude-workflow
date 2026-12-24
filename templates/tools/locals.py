#!/usr/bin/env python3
"""tools/locals.py: every script through Luau's own compiler (Homebrew's luau-compile), for what
luau-analyze doesn't check because it doesn't compile: Luau allows a function at most 200 locals in
use at once (and 200 upvalues, 255 registers). Past that the script doesn't compile at all, and
Studio only says so when it starts (one project lost its whole HUD that way). So a script that doesn't compile fails here, and one whose main body (where they
pile up: every top-level local is in use to its end) has fewer than LEFT locals left is named, as
a warning, with how many.

How many are left is found by adding locals at the end of the main body (before a module's last
`return`) until it doesn't compile. Each is read after, as a local never read takes no register
and can't fail: 300 of those compile, in Studio too, while 201 read ones don't (Studio's
loadstring, 2026-11-05), so a test with unread locals says nothing of the limit. (It's measured at the main body's end: a
`do` block in the middle holding more isn't seen, but past 200 that doesn't compile, and fails
here anyway.)

Run from the repository's root: python3 tools/locals.py (tools/lint.sh runs it).
"""
import glob
import os
import re
import subprocess
import sys
import tempfile

LEFT = 10  # warn with fewer than this many left (of 200)
MOST = 200


def compiles(path):
    result = subprocess.run(["luau-compile", "--null", path], capture_output=True, text=True)
    out = (result.stdout + result.stderr).strip()
    return result.returncode == 0 and "rror" not in out, out


def with_probes(source, count):
    probes = "".join(f"local __probe{i} = game\n" for i in range(count))
    probes += "".join(f"print(__probe{i})\n" for i in range(count))
    # (A main body's own `return` is its last statement, at the start of a line, though what it
    # returns may run on: `return {`.)
    last = None
    for last in re.finditer(r"^return\b", source, re.M):
        pass
    if last:
        return source[: last.start()] + probes + source[last.start():]
    return source.rstrip("\n") + "\n" + probes


def main():
    with tempfile.TemporaryDirectory() as folder:
        return check(os.path.join(folder, "probe.luau"))


def check(probe):
    failed = False
    for path in sorted(glob.glob("src/**/*.luau", recursive=True)):
        good, out = compiles(path)
        if not good:
            print(f"{path}: doesn't compile: {out[-200:]}")
            failed = True
            continue
        source = open(path, encoding="utf8").read()
        with open(probe, "w", encoding="utf8") as file:
            file.write(with_probes(source, LEFT))
        if compiles(probe)[0]:
            continue
        low, high = 0, LEFT - 1
        while low < high:
            middle = (low + high + 1) // 2
            with open(probe, "w", encoding="utf8") as file:
                file.write(with_probes(source, middle))
            if compiles(probe)[0]:
                low = middle
            else:
                high = middle - 1
        print(f"warning: {path}: {low} locals left in its main body (of {MOST}); move some into a do block or a module")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
