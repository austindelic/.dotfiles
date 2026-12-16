import json
import re
import sys
import tomllib

from common import apply, arg, home, repo, run

spaces = [
    "Misc",
    "Code",
    "Terminal",
    "Browser",
    "AI",
    "Design",
    "Motion",
    "Hardware",
    "Communication",
    "Research",
]
apps = {
    "Code": "Zed",
    "Terminal": "Ghostty",
    "Browser": "Zen|Safari|Google Chrome",
    "AI": "T3 Code.*|Claude|Codex",
    "Design": "Figma|Adobe Illustrator.*",
    "Motion": "Adobe After Effects.*|Adobe Premiere.*",
    "Hardware": "KiCad|FreeCAD",
    "Communication": "Slack|Messages",
}


def render():
    text = [
        "config-version = 2",
        "start-at-login = false",
        """exec-on-workspace-change = ["/bin/sh", "-c", 'if command -v sketchybar >/dev/null; then sketchybar --trigger aerospace_workspace_change FOCUSED_WORKSPACE="$AEROSPACE_FOCUSED_WORKSPACE"; fi']""",
        "persistent-workspaces = " + json.dumps(spaces),
        "[workspace-to-monitor-force-assignment]",
        'Design = ["secondary", "main"]',
        'Motion = ["secondary", "main"]',
        "[mode.main.binding]",
    ]
    for i, name in enumerate(spaces):
        text.extend(
            [
                f'ctrl-alt-{i} = "workspace {name}"',
                f'ctrl-alt-shift-{i} = "move-node-to-workspace {name}"',
            ]
        )
    text.extend(
        [
            'ctrl-alt-slash = "mode passthrough"',
            "[mode.passthrough.binding]",
            'ctrl-alt-slash = "mode main"',
        ]
    )
    # Dialog rules must precede applications because the first match wins.
    text.extend(
        [
            "[[on-window-detected]]",
            'if.window-title-regex-substring = "^(Open|Save|Preferences|Settings|Export)"',
            'run = "layout floating"',
        ]
    )
    for name, regex in apps.items():
        rules = [f"move-node-to-workspace {name}"]
        if name in ("Design", "Motion"):
            rules.insert(0, "layout floating")
        text.extend(
            [
                "[[on-window-detected]]",
                f'if.app-name-regex-substring = "^({regex})$"',
                "run = " + json.dumps(rules),
            ]
        )
    return "\n".join(text) + "\n"


def chord(s):
    return tuple(
        sorted(
            s.lower()
            .replace("option", "alt")
            .replace("control", "ctrl")
            .replace("command", "cmd")
            .split("+")
        )
    )


def check():
    keys = {chord(k.replace("-", "+")) for k in tomllib.loads(render())["mode"]["main"]["binding"]}
    for file in ["ghostty/config", "zed/keymap.json"]:
        for match in re.findall(r"(?:[a-zA-Z]+[-+])+(?:[0-9]|slash)", (repo / file).read_text()):
            if chord(match.replace("-", "+")) in keys:
                print("Conflict", file, match)
    for profile in json.loads((repo / "karabiner/karabiner.json").read_text())["profiles"]:
        if not profile.get("selected"):
            continue
        for rule in profile["complex_modifications"]["rules"]:
            if not rule.get("enabled", True):
                continue
            for m in rule["manipulators"]:
                src = m.get("from", {})
                mods = [
                    re.sub("^(left|right)_", "", k)
                    for k in src.get("modifiers", {}).get("mandatory", [])
                ]
                if chord("+".join(mods + [src.get("key_code", "")])) in keys:
                    print("Conflict Karabiner", rule["description"])
    print("Checked explicit chords. Verify physical input and macOS shortcuts separately.")


if __name__ == "__main__":
    action = arg("action", "check")
    if action == "check":
        check()
    elif action == "config":
        path = home / ".config/aerospace/aerospace.toml"
        print(path, render(), sep="\n")
        if apply:
            if (home / ".aerospace.toml").exists() or path.is_symlink() or path.exists():
                sys.exit("Existing config preserved")
            path.parent.mkdir(exist_ok=True, parents=True)
            with path.open("x") as f:
                f.write(render())
    elif action in ("enable", "disable"):
        command = ["aerospace", "enable", "on" if action == "enable" else "off"]
        print(*command)
        if apply:
            run(*command)
    else:
        sys.exit("Unknown window action")
