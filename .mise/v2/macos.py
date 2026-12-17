import json
import platform
import subprocess
import sys

from common import apply, arg, home, local, repo, run, save, state, toml

groups = {
    "dock": ("com.apple.dock", {"orientation": "bottom", "tilesize": 44.0, "autohide": True}),
    "capture": ("com.apple.screencapture", {"type": "png", "location": str(home / "Desktop")}),
    "keyboard": ("NSGlobalDomain", {"KeyRepeat": 2, "InitialKeyRepeat": 15}),
    "trackpad": ("com.apple.AppleMultitouchTrackpad", {"Clicking": 1}),
    "mission": ("com.apple.dock", {"mru-spaces": False}),
    "menu": ("NSGlobalDomain", {"_HIHideMenuBar": False}),
    "desktop": ("com.apple.finder", {"CreateDesktop": True}),
}
for domain, prefs in toml(repo / "mise/config.finder.toml")["bootstrap"]["settings"]["macos"][
    "defaults"
].items():
    groups["finder" if domain == "com.apple.finder" else "extensions"] = (domain, prefs)
types = {float: "float", str: "string", int: "integer", bool: "boolean"}


def read(domain, key, kind):
    p = subprocess.run(["defaults", "read", domain, key], capture_output=True, text=True)
    if p.returncode:
        if "does not exist" in p.stderr:
            return None
        sys.exit("Unreadable preference " + key)
    stored = run("defaults", "read-type", domain, key)
    if kind in (int, float) and "float" in stored:
        kind = float
    if kind in (int, float) and "integer" in stored:
        kind = int
    if types[kind] not in stored:
        sys.exit("Unexpected type for " + key)
    value = p.stdout.removesuffix("\n")
    return bool(int(value)) if kind is bool else kind(value)


def change(domain, key, target, undo, write, record):
    old = read(domain, key, type(target))
    saved = json.loads(record.read_text()) if record.exists() else {}
    if undo and key not in saved:
        return
    desired = saved[key] if undo else target
    if (
        desired is not None
        and type(desired) != type(target)
        and not (type(desired) in (int, float) and type(target) in (int, float))
    ):
        sys.exit("Invalid restore value")
    if old == desired:
        if arg("action") == "status":
            print(key, "matches", domain)
        return
    print(
        domain,
        key,
        repr(old),
        "→",
        repr(desired),
        "restart",
        domain if domain != "NSGlobalDomain" else "login session",
    )
    if not write:
        return
    if not undo:
        saved.setdefault(key, old)
        save(record, saved)
    if desired is None:
        run("defaults", "delete", domain, key)
    else:
        run(
            "defaults",
            "write",
            domain,
            key,
            {float: "-float", str: "-string", int: "-int", bool: "-bool"}[type(desired)],
            str(desired).lower() if type(desired) == bool else str(desired),
        )
    if read(domain, key, type(target)) != desired:
        sys.exit("Preference did not persist")
    if undo:
        del saved[key]
        save(record, saved)


def main():
    mode = arg("action", "status")
    if mode not in ("apply", "restore", "diff", "status"):
        sys.exit("Unknown mode")
    if apply and (not arg("group") or mode not in ("apply", "restore")):
        sys.exit("Select apply or restore and --group")
    overrides = (
        toml(local / "machine.toml").get("preferences", {})
        if (local / "machine.toml").exists()
        else {}
    )
    version = state / "macos-version"
    if version.exists() and version.read_text() != platform.mac_ver()[0]:
        print("macOS changed since last apply. Review drift.")
    count = 0
    for group, (domain, prefs) in groups.items():
        if arg("group") and arg("group") != group:
            continue
        for key, default in prefs.items():
            if arg("key") and key != arg("key"):
                continue
            target = overrides.get(key, default)
            if type(target) != type(default):
                sys.exit("Invalid override " + key)
            count += 1
            change(
                domain, key, target, mode == "restore", apply, state / f"preferences-{group}.json"
            )
    if not count:
        sys.exit("Unknown group or key")
    if apply:
        save(version, platform.mac_ver()[0])


if __name__ == "__main__":
    main()
