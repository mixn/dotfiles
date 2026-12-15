#!/usr/bin/env python3
"""Apply a mixn-triage plan to Things 3 through AppleScript.

Usage:
    apply_plan.py PLAN.json            run every action
    apply_plan.py PLAN.json --dry-run  validate and print, change nothing

Why AppleScript and not the Things MCP: the MCP write tools use the Things
URL scheme, which needs THINGS_AUTH_TOKEN. Without it they report success,
change nothing, and open one error dialog per call. AppleScript only needs the
one-time "allow control of Things" permission (System Settings, Privacy &
Security, Automation).

Plan format: {"actions": [...]} or a bare list. Each action:
    {"op": "file", "id": ..., "title"?, "area"? | "project"?, "tag"?, "when"?, "deadline"?}
    {"op": "create", "title": ..., "notes"?, "area" | "project", "tag"?, "when"?, "deadline"?}
    {"op": "complete", "id": ..., "reason"?}
    {"op": "cancel", "id": ..., "reason"?}
"when" is anytime | today | someday | keep | YYYY-MM-DD.
"""

import json
import re
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().with_name("things.applescript")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
WHEN_WORDS = {"anytime", "today", "someday", "keep"}


def check(action):
    """Return an error message for a malformed action, or None."""
    op = action.get("op")
    if op not in {"file", "create", "complete", "cancel"}:
        return f"unknown op {op!r}"
    if op in {"file", "complete", "cancel"} and not action.get("id"):
        return f"{op} needs an id"
    if op == "create":
        if not action.get("title"):
            return "create needs a title"
        if not (action.get("area") or action.get("project")):
            return "create needs an area or a project"
    when = action.get("when", "")
    if when and when not in WHEN_WORDS and not DATE.match(when):
        return f"bad when {when!r}"
    deadline = action.get("deadline", "")
    if deadline and not DATE.match(deadline):
        return f"bad deadline {deadline!r}"
    return None


def argv_for(action):
    op = action["op"]
    get = lambda key: str(action.get(key) or "")
    if op == "file":
        return [op, get("id"), get("title"), get("area"), get("project"),
                get("tag"), get("when") or "keep", get("deadline")]
    if op == "create":
        return [op, get("title"), get("notes"), get("area"), get("project"),
                get("tag"), get("when") or "anytime", get("deadline")]
    return [op, get("id")]


def describe(action):
    op = action["op"]
    target = action.get("project") or action.get("area") or ""
    label = action.get("title") or action.get("id")
    parts = [op, label]
    if target:
        parts.append(f"-> {target}")
    if action.get("tag"):
        parts.append(f"#{action['tag']}")
    if action.get("when"):
        parts.append(f"when={action['when']}")
    if action.get("deadline"):
        parts.append(f"deadline={action['deadline']}")
    if action.get("reason"):
        parts.append(f"({action['reason']})")
    return " ".join(parts)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    dry_run = "--dry-run" in sys.argv
    if len(args) != 1:
        sys.exit(__doc__)

    plan = json.loads(Path(args[0]).read_text())
    actions = plan["actions"] if isinstance(plan, dict) else plan

    problems = [(i, check(a)) for i, a in enumerate(actions, 1)]
    problems = [(i, msg) for i, msg in problems if msg]
    if problems:
        for i, msg in problems:
            print(f"invalid action {i}: {msg}", file=sys.stderr)
        sys.exit(2)

    failures = 0
    for i, action in enumerate(actions, 1):
        if dry_run:
            print(f"{i:>3}. DRY {describe(action)}")
            continue
        result = subprocess.run(
            ["osascript", str(SCRIPT), *argv_for(action)],
            capture_output=True, text=True,
        )
        if result.returncode == 0:
            print(f"{i:>3}. {result.stdout.strip()}")
        else:
            failures += 1
            err = result.stderr.strip()
            hint = ""
            if "-1743" in err:
                hint = " (no permission to control Things: System Settings > Privacy & Security > Automation)"
            print(f"{i:>3}. FAILED {describe(action)}: {err}{hint}", file=sys.stderr)

    if not dry_run:
        print(f"\n{len(actions) - failures}/{len(actions)} actions applied")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
