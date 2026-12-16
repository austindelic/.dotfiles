"""Record only the managed booleans, never the rest of the preferences domain."""

import json
import os
import subprocess
import tomllib
from pathlib import Path

os.umask(0o077)
target = Path.home() / ".local/state/dots/finder.json"
prefs = tomllib.loads(Path("mise/config.finder.toml").read_text())["bootstrap"]["settings"][
    "macos"
]["defaults"]
undo = os.getenv("usage_undo") == "true"
apply = os.getenv("usage_apply") == "true"
if undo and not target.is_file():
    raise SystemExit("No saved Finder state")
saved = json.loads(target.read_text()) if undo else {}
before = {}
changes = []
for domain, entries in prefs.items():
    for key, enabled in entries.items():
        result = subprocess.run(["defaults", "read", domain, key], capture_output=True, text=True)
        if result.returncode:
            if "does not exist" not in result.stderr:
                raise SystemExit("Cannot read " + key)
            actual = None
        else:
            if "boolean" not in subprocess.check_output(
                ["defaults", "read-type", domain, key], text=True
            ):
                raise SystemExit("Non-boolean preference " + key)
            if result.stdout.strip() not in ("0", "1"):
                raise SystemExit("Expected boolean " + key)
            actual = result.stdout.strip() == "1"
        before[key] = actual
        desired = saved[key] if undo else enabled
        if desired is not None and type(desired) is not bool:
            raise SystemExit("Invalid setting")
        if desired != actual:
            print(key, actual, "to", desired)
            changes.append(
                ["defaults", "delete", domain, key]
                if desired is None
                else ["defaults", "write", domain, key, "-bool", str(desired).lower()]
            )
if apply and changes:
    if not undo:
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists():
            raise SystemExit("Restore or review the previous Finder backup first")
        with target.open("x") as out:
            json.dump(before, out)
    for command in changes:
        subprocess.run(command, check=True)
if apply and undo:
    target.rename(target.with_suffix(".restored.json"))
