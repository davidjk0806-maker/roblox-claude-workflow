#!/usr/bin/env python3
"""A module's field defined twice, as a function and as a value, or as a function twice: the later one replaces the earlier
for every caller, and luau-analyze says nothing (one project lost a whole system to a table that replaced a function of the same name). Run from the repository's root, by tools/lint.sh."""
import glob
import re
import sys

FUNCTION = re.compile(r"^\s*function ([A-Z][A-Za-z0-9_]*)\.([A-Za-z0-9_]+)\s*\(")
ASSIGNED = re.compile(r"^\s*([A-Z][A-Za-z0-9_]*)\.([A-Za-z0-9_]+)\s*=[^=]")

found = []
functions = {}
assigned = {}
for path in sorted(glob.glob("src/**/*.luau", recursive=True)):
    with open(path) as source:
        for number, line in enumerate(source, 1):
            match = FUNCTION.match(line)
            if match:
                key = match.group(1) + "." + match.group(2)
                if key in functions:
                    found.append(f"{path}:{number}: {key} defined twice (also {functions[key]})")
                functions.setdefault(key, f"{path}:{number}")
                continue
            match = ASSIGNED.match(line)
            if match:
                assigned.setdefault(match.group(1) + "." + match.group(2), f"{path}:{number}")
for key, where in assigned.items():
    if key in functions:
        found.append(f"{where}: {key} set here, and a function at {functions[key]}")
if found:
    print("\n".join(found))
    sys.exit(1)
