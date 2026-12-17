"""Resolve source declarations and publish only managed, unedited profiles."""

import hashlib
import json
import os
import platform
import re
import shutil
import sys
import tempfile
import tomllib
from pathlib import Path

from common import apply, arg, caller, home, local, repo, run, save, toml

profiles = toml(repo / ".mise/v2/profiles.toml")
machine = local / "machine.toml"
options = toml(machine) if machine.exists() else {}
dest = home / ".config/mise"
previous = dest.with_name(".dots-previous")
source = repo / "mise"
groups = {
    name: toml(source / f"config.{name}.toml")["tools"]
    for name in ("ai", "systems", "hardware", "creative", "mobile")
}
tools = toml(source / "config.toml")["tools"]
for group in groups.values():
    tools.update(group)
packages = toml(source / "conf.d/packages.toml")["bootstrap"]
# These selections are intentionally absent from the global package set.
for profile in profiles.values():
    for optional in profile.get("optional", []):
        packages["packages"][optional] = "latest"
packages["brew"]["taps"]["nikitabobko/tap"] = "https://github.com/nikitabobko/homebrew-tap.git"
packages["brew"]["taps"]["FelixKratz/formulae"] = (
    "https://github.com/FelixKratz/homebrew-formulae.git"
)
links = toml(source / "conf.d/dotfiles.toml")["dotfiles"]
lockfiles = [source / "mise.lock", repo / ".mise/v2/hardware.lock"]
locks = {k: v for f in lockfiles for k, v in toml(f)["tools"].items()}


def lock_for(plan):
    parts = ["lockfile_version = 5"]
    for f in lockfiles:
        for block in re.split(r"(?m)(?=^\[\[tools\.)", f.read_text())[1:]:
            key = next(iter(tomllib.loads(block)["tools"]))
            if key in plan["tools"]:
                parts.append(block.strip())
    result = "\n\n".join(parts) + "\n"
    if set(tomllib.loads(result)["tools"]) != set(plan["tools"]):
        sys.exit("Missing tool lock")
    return result


def resolve(names, settings=None):
    options_here = options if settings is None else settings
    selected = {}

    def add(name):
        if name not in profiles:
            sys.exit(f"Unknown profile {name}")
        if name in selected:
            return
        p = profiles[name]
        selected[name] = p
        for dep in p.get("include", []):
            add(dep)

    add("core")
    for key in ("form", "context"):
        for extra in options_here.get("variations", {}).get(options_here.get(key), []):
            add(extra)
    for name in names.split(","):
        add(name.strip())
    result = {"tools": {}, "packages": {}, "dotfiles": {}}
    for name, p in selected.items():
        for key in p.get("tools", groups.get(p.get("group"), {})):
            result["tools"].setdefault(key, name)
        for pkg in p.get("packages", []) + p.get("optional", []):
            key = pkg if ":" in pkg else "brew:" + pkg
            if name != "core" and key in options_here.get("exclude", []):
                continue
            result["packages"].setdefault(key, name)
        for key in p.get("links", []):
            result["dotfiles"].setdefault("~/" + key, name)
    return result, [p["check"] for p in selected.values() if "check" in p]


def encode(v):
    if isinstance(v, dict):
        return "{ " + ", ".join(json.dumps(k) + " = " + encode(x) for k, x in v.items()) + " }"
    return json.dumps(v)


def render(names):
    result, checks = resolve(names)
    text = "[settings]\nexperimental = true\n"
    for category, section, table in [
        ("tools", "tools", tools),
        ("packages", "bootstrap.packages", packages["packages"]),
        ("dotfiles", "dotfiles", links),
    ]:
        text += f"\n[{section}]\n"
        for key in sorted(result[category]):
            text += encode(key) + " = " + encode(table[key]) + "\n"
    taps = []
    for tap, url in packages["brew"]["taps"].items():
        if any(
            k.startswith(("brew:" + tap + "/", "brew-cask:" + tap + "/"))
            for k in result["packages"]
        ):
            taps.append(encode(tap) + " = " + encode(url))
    if taps:
        text += "\n[bootstrap.brew.taps]\n" + "\n".join(taps) + "\n"
    return text, checks


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify(path):
    if (
        path.is_symlink()
        or not path.is_dir()
        or {p.name for p in path.iterdir()} != {"config.toml", "mise.lock", ".dots.json"}
        or any(p.is_symlink() for p in path.iterdir())
    ):
        sys.exit("Unmanaged setup or extra files. No replacement allowed.")
    record = json.loads((path / ".dots.json").read_text())
    for name in ("config.toml", "mise.lock"):
        if digest(path / name) != record[name]:
            sys.exit("Local changes detected in " + name)
    return record["profile"]


def download_sizes(requests):
    """Best-effort compressed sizes from public lock URLs. Never download bodies."""
    from concurrent.futures import ThreadPoolExecutor
    from http.client import HTTPException
    from urllib.parse import urlsplit
    from urllib.request import Request, urlopen

    machine = {"arm64": "macos-arm64", "x86_64": "macos-x64"}.get(platform.machine())

    def size(key):
        urls = {row.get("platforms." + str(machine), {}).get("url") for row in locks[key]}
        url = next(iter(urls)) if len(urls) == 1 else None
        if not url or urlsplit(url).scheme != "https":
            return None
        try:
            with urlopen(Request(url, method="HEAD"), timeout=6) as response:
                if response.geturl().startswith("https://") and response.headers.get(
                    "Content-Length"
                ):
                    return int(response.headers["Content-Length"])
        except (OSError, HTTPException, ValueError):
            pass
        return None

    with ThreadPoolExecutor(max_workers=4) as pool:
        values = list(pool.map(size, requests))
    print(
        "Known runtime archive MiB",
        round(sum(v or 0 for v in values) / 2**20, 1),
        "unknown sizes",
        values.count(None),
        "excludes Homebrew",
    )


def publish(names, action, write):
    if dest.is_symlink():
        sys.exit("Refusing linked setup")
    if not dest.exists() and previous.exists():
        verify(previous)
        print("Interrupted update. Restore previous setup and rerun.")
        if write:
            previous.rename(dest)
        return
    if action == "restore":
        verify(previous)
        verify(dest)
        print("Swap active and previous profile, including the lock")
        if write:
            with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
                swap = Path(tmp) / "swap"
                previous.rename(swap)
                try:
                    replace(swap)
                except BaseException:
                    if swap.exists():
                        swap.rename(previous)
                    raise
        return
    if action == "upgrade":
        current = verify(dest)
        names = arg("first") or current
    text, checks = render(names)
    plan, _ = resolve(names)
    print(
        platform.mac_ver()[0],
        platform.machine(),
        {k: shutil.which(k) for k in ("brew", "git", "mise", "gum")},
    )
    print(
        names,
        len(plan["tools"]),
        "runtime requests,",
        len(plan["packages"]),
        "brew requests before dependency resolution",
    )
    installed = json.loads(run("mise", "ls", "-i", "--json", cwd=home))
    missing = [
        k
        for k in plan["tools"]
        if not {v["version"] for v in installed.get(k, [])}.intersection(
            v["version"] for v in locks[k]
        )
    ]
    print("Runtime downloads expected", len(missing), *missing)
    if arg("sizes") == "true":
        download_sizes(missing)
    print(
        "Additional Homebrew downloads up to",
        len(plan["packages"]),
        "direct packages, excluding dependencies",
    )
    lock = lock_for(plan)
    print(
        dest / "config.toml",
        text,
        "Write selected mise.lock",
        hashlib.sha256(lock.encode()).hexdigest(),
    )
    print(
        "Next steps from home: mise bootstrap --dry-run, mise bootstrap, mise install --locked",
        *checks,
        sep="\n",
    )
    if dest.exists():
        print("Existing mise installation. Only unchanged generated profiles can be upgraded.")
    if not write:
        return
    if not all(shutil.which(k) for k in ("brew", "git", "mise")) or sys.platform != "darwin":
        sys.exit("Requires macOS, brew, git and mise")
    if dest.exists():
        current = verify(dest)
        if (dest / "config.toml").read_text() == text and (dest / "mise.lock").read_text() == lock:
            return
        if action != "upgrade":
            sys.exit("Use profiles upgrade for managed changes")
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        new = Path(tmp) / "new"
        new.mkdir()
        save(new / "config.toml", text)
        save(new / "mise.lock", lock)
        save(
            new / ".dots.json",
            {"profile": names, **{k: digest(new / k) for k in ("config.toml", "mise.lock")}},
        )
        verify(new)
        if previous.exists() or previous.is_symlink():
            verify(previous)
            previous.rename(Path(tmp) / "retired")
        replace(new)


def replace(new):
    if dest.exists():
        dest.rename(previous)
    try:
        new.rename(dest)
    except BaseException:
        if previous.exists() and not dest.exists():
            previous.rename(dest)
        raise


def main():
    action = arg("action", "setup")
    names = arg("profile") or options.get("profile", "minimal")
    if action == "list":
        print(*profiles)
    elif action in ("info", "capabilities"):
        print(
            platform.mac_ver()[0],
            platform.machine(),
            options.get("form", "auto"),
            options.get("context", "personal"),
            names,
        )
        print(
            run("sysctl", "-n", "hw.memsize"),
            "bytes RAM",
            run("pmset", "-g", "batt").splitlines()[0],
        )
        print(
            {
                k: shutil.which(k)
                for k in ("brew", "mise", "xcodebuild", "displayplacer", "aerospace", "sketchybar")
            }
        )
    elif action == "diff":
        if os.getenv("DOTS_MACHINE"):
            configs = [toml(caller / arg(k)) for k in ("first", "second")]
            a, b = [resolve(c.get("profile", "minimal"), c)[0] for c in configs]
            for section in ("preferences", "bar"):
                left, right = [c.get(section, {}) for c in configs]
                print(
                    section,
                    "changed keys",
                    sorted(k for k in left.keys() | right.keys() if left.get(k) != right.get(k)),
                )
        else:
            a, b = [resolve(arg(k))[0] for k in ("first", "second")]
        for key in a:
            print(
                key,
                "add",
                sorted(b[key].keys() - a[key].keys()),
                "remove",
                sorted(a[key].keys() - b[key].keys()),
            )
    elif action == "explain":
        for name in profiles:
            for category, items in resolve(name)[0].items():
                for k, owner in items.items():
                    if k.split(":")[-1] == arg("first") and owner == name:
                        print(category, k, "from", owner)
    elif action == "inventory":
        from collections import defaultdict

        owners = defaultdict(list)
        if shutil.which("brew"):
            info = json.loads(run("brew", "info", "--json=v2", "--installed", timeout=240))
            for item in info["formulae"]:
                owners[item["name"]].extend("brew " + v["version"] for v in item["installed"])
            for item in info["casks"]:
                owners[item["token"]].append("cask " + str(item["installed"]))
        for name, versions in json.loads(run("mise", "ls", "-i", "--json")).items():
            for item in versions:
                owners[name.split(":")[-1]].append("mise " + item["version"])
        for name, entries in sorted(owners.items()):
            print(
                name,
                ", ".join(entries),
                "review overlap" if len({x.split()[0] for x in entries}) > 1 else "",
            )
    elif action == "report":
        plan, _ = resolve(arg("first") or names)
        for k in plan["tools"]:
            value = tools[k]
            spec = value["version"] if isinstance(value, dict) else value
            kind = (
                "fixed"
                if re.fullmatch(r"[0-9]+[.][0-9]+[.][0-9]+|[0-9]{4}-[0-9]{2}-[0-9]{2}", spec)
                else "floating request"
            )
            print(k, spec, kind, "locked", [v["version"] for v in locks.get(k, [])])
        for k in plan["packages"]:
            print(k, "rolling")
    elif action in ("setup", "upgrade", "restore"):
        if (
            action == "setup"
            and not arg("profile")
            and not arg("ci")
            and sys.stdin.isatty()
            and shutil.which("gum")
        ):
            names = (
                ",".join(
                    run(
                        "gum",
                        "choose",
                        "--no-limit",
                        "--header",
                        "Core required. Choose profiles",
                        *list(profiles)[1:],
                        timeout=None,
                    ).splitlines()
                )
                or "minimal"
            )
        publish(names, action, apply)
    else:
        sys.exit("Unknown profile action")


if __name__ == "__main__":
    main()
