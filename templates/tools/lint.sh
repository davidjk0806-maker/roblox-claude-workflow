#!/bin/sh
# tools/lint.sh: run from the repository's root before testing in Studio: sh tools/lint.sh
#
# 1. Every script through luau-analyze (brew install luau), for what Studio won't say until the line runs:
#    a name used but never defined (e.g. a constant left behind when code moved: nil in its new module),
#    a local never used, one that hides another, a top-level local used above its own line.
#    Without Roblox's type definitions, Roblox's globals are allowed by name below and type errors aren't shown.
# 2. A module field defined twice (tools/nameclash.py): the later one silently wins.
# 3. Every script through Luau's compiler, warning when a main body nears Luau's 200-locals limit (tools/locals.py).
ROBLOX='game|workspace|Vector3|CFrame|Instance|task|math|string|table|os|Enum|typeof|Color3|Ray|RaycastParams|OverlapParams|Random|NumberRange|UDim2|UDim|Vector2|tick|script|require|PhysicalProperties|NumberSequence|NumberSequenceKeypoint|ColorSequence|ColorSequenceKeypoint|TweenInfo|BrickColor|buffer|Content|Rect|DateTime|utf8|bit32|debug|shared|_G|Faces|Axes|Region3|Font|SharedTable|vector|warn|print|Path2DControlPoint|PathWaypoint|Vector2int16|Vector3int16|delay|spawn|wait|elapsedTime|settings|UserSettings|plugin|version|gcinfo|unpack|coroutine'
found=$(find src -name '*.luau' | sort | while read -r f; do
	luau-analyze --formatter=plain "$f" 2>&1
done | grep -E "Unknown global '[A-Za-z_0-9]+'|LocalUnused|FunctionUnused|ImportUnused|SyntaxError|shadows a global variable used at line" \
	| grep -v -E "Unknown global '($ROBLOX)'|Variable '($ROBLOX)' shadows a global")
if [ -n "$found" ]; then
	echo "$found"
	exit 1
fi
python3 tools/nameclash.py || exit 1
python3 tools/locals.py || exit 1
echo "lint: clean"
