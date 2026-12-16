"""No polling. The user refreshes expensive values after maintenance."""

import json
import shutil
import sys

from common import apply, arg, caller, local, run, save, state, toml

widgets = ["workspace", "app", "project", "services", "renders", "updates", "health"]


def render(items):
    lines = [
        "#!/bin/zsh -ef",
        "sketchybar --bar height=27 --add event dots_refresh --add event aerospace_workspace_change",
    ]
    for item in items:
        if item not in widgets:
            sys.exit("Unknown widget")
        line = f"sketchybar --add item dots.{item} " + ("left" if item in widgets[:3] else "right")
        if item == "app":
            line += ' --set dots.app script=\'sketchybar --set "$NAME" label="$INFO"\' --subscribe dots.app front_app_switched'
        elif item == "workspace":
            line += ' --set dots.workspace script=\'sketchybar --set "$NAME" label="$FOCUSED_WORKSPACE"\' --subscribe dots.workspace aerospace_workspace_change'
        else:
            line += f""" --set dots.{item} script='sketchybar --set "$NAME" label="$(cat "$HOME/.local/state/dots/bar/{item}" 2>/dev/null)"' --subscribe dots.{item} dots_refresh"""
        lines.append(line)
    return "\n".join(lines) + "\n"


def main():
    action = arg("action", "config")
    cfg = local / "machine.toml"
    opts = toml(cfg).get("bar", {}) if cfg.exists() else {}
    items = opts.get("widgets", widgets)
    if arg("compact") or opts.get("compact"):
        items = [i for i in items if i in ("workspace", "app", "health")]
    root = state / "bar"
    if action == "config":
        code = render(items)
        print(code)
        if apply:
            save(root / "sketchybarrc", code)
            (root / "sketchybarrc").chmod(0o700)
        return
    if action == "updates":
        count = len(json.loads(run("mise", "outdated", "--json", timeout=180)))
        print(count, "runtime updates")
        if apply:
            save(state / "updates.count", str(count))
        return
    if action == "status":
        for proc in ("sketchybar", "AeroSpace"):
            print(
                proc,
                [
                    l.strip()
                    for l in run("ps", "-axo", "%cpu,rss,comm").splitlines()
                    if l.endswith("/" + proc)
                ],
            )
        return
    if action != "refresh":
        sys.exit("Expected config, status or refresh")
    from workspace import running

    active = 0
    for path in (state / "workspaces").glob("*.json"):
        record = json.loads(path.read_text())
        active += running(record["pid"]) == record["identity"]
    failures = "?"
    if (state / "checks.json").is_file():
        failures = sum(
            c["state"] == "fail" for c in json.loads((state / "checks.json").read_text())["checks"]
        )
    updates = state / "updates.count"
    statuses = {
        "project": caller.name,
        "services": f"{active} tasks",
        "health": f"{failures} failures",
        "updates": (updates.read_text().strip() if updates.exists() else "?") + " updates",
        "renders": str(sum(l.endswith("/ffmpeg") for l in run("ps", "-axo", "comm").splitlines()))
        + " ffmpeg",
    }
    for item, value in statuses.items():
        if item in items:
            print(item, value)
            if apply:
                save(root / item, value)
    if apply and shutil.which("sketchybar"):
        run("sketchybar", "--trigger", "dots_refresh")


if __name__ == "__main__":
    main()
