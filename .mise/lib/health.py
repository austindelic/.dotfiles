"""Read-only checks for workstation and repository state."""

import hashlib
import json
import os
import re
import subprocess
import sys
import tomllib
from pathlib import Path


def read(path):
    return tomllib.loads(path.read_text())


def output(*args):
    try:
        return subprocess.check_output(args, text=True, timeout=180).strip()
    except subprocess.TimeoutExpired:
        sys.exit(f"Timed out checking {args[0]} after 180 seconds")


def locks():
    failed = False
    sums = dict(
        line.split("  ", 1)[::-1] for line in Path(".mise/sidecars.sha256").read_text().splitlines()
    )
    for config in (Path(".mise.toml"), Path("mise/config.toml")):
        root = config.parent
        locked = read(root / "mise.lock")["tools"]
        tools = {}
        for source in [config, *(root / name for name in read(config).get("include", []))]:
            for name, spec in read(source)["tools"].items():
                if name in tools:
                    print(f"{source}: duplicate tool {name}")
                    failed = True
                tools[name] = spec["version"] if isinstance(spec, dict) else spec
        for name, spec in tools.items():
            matches = [row for row in locked.get(name, []) if spec in row.get("specifiers", [])]
            if not matches:
                print(f"{config}: missing or stale lock for {name} ({spec})")
                failed = True
            for row in matches:
                if "aube" in row:
                    for file in ("package.json", "aube-lock.yaml"):
                        path = root / row["aube"]["path"] / file
                        if (
                            not path.is_file()
                            or path.is_symlink()
                            or hashlib.sha256(path.read_bytes()).hexdigest()
                            != sums.pop(str(path), None)
                        ):
                            print(f"Missing or changed npm lock data: {path}")
                            failed = True
        for name in locked.keys() - tools.keys():
            print(f"{config}: stale lock for {name}")
            failed = True
        print(f"{config}: checked {len(tools)} tool requests")
    if sums:
        print("Orphan sidecar checksums")
    return int(failed or bool(sums))


def prune_candidates(preview):
    names = re.findall(r"^remove brew:(.+)@[^@\s]+$", preview, re.MULTILINE)
    if any(
        ("remove" in line.lower() or "brew:" in line)
        and not re.fullmatch(r"remove brew:(.+)@[^@\s]+", line)
        for line in preview.splitlines()
    ):
        sys.exit(
            "Unexpected package preview. Review mise bootstrap packages prune --dry-run manually."
        )
    return names


def packages():
    preview = output("mise", "bootstrap", "packages", "prune", "--dry-run")
    names = prune_candidates(preview)
    if not names:
        print(preview or "No unlisted formulae")
        return
    declared = read(Path("mise/conf.d/packages.toml"))["bootstrap"]["packages"]
    wanted = {k.split(":", 1)[1].split("/")[-1] for k in declared if k.startswith("brew:")}
    installed = json.loads(output("brew", "info", "--json=v2", "--installed", "--formula"))[
        "formulae"
    ]
    aliases, users = {}, {}
    for formula in installed:
        for alias in [formula["name"], *formula["oldnames"], *formula["aliases"]]:
            aliases[alias] = formula["name"]
        for version in formula["installed"]:
            for dependency in version.get("runtime_dependencies", []):
                users.setdefault(dependency["full_name"].split("/")[-1], set()).add(formula["name"])
    wanted = {aliases.get(name, name) for name in wanted}
    for name in names:
        canonical = aliases.get(name, name)
        if canonical in wanted:
            print(f"Keep {name}: declared as {canonical}")
        elif canonical in users:
            print(f"Keep {canonical}: used by {', '.join(sorted(users[canonical]))}")
        else:
            print(f"Review {name}: no installed formula dependents found")


def paths(name):
    seen = set()
    for directory in os.environ.get("DOTS_CALLER_PATH", os.environ["PATH"]).split(os.pathsep):
        path = Path(os.environ.get("DOTS_CALLER", ".")) / directory / name
        if path.is_file() and os.access(path, os.X_OK) and path not in seen:
            seen.add(path)
            yield path


def explain(name, verbose=False):
    if not re.fullmatch(r"[a-zA-Z0-9_+.][a-zA-Z0-9_.+-]*", name):
        raise SystemExit("Expected an executable name")
    found = list(paths(name))
    if not found:
        if verbose:
            raise SystemExit(f"{name} missing from PATH")
        return
    if name in {"node", "python3", "rustc", "cargo", "clang", "ffmpeg"}:
        home = Path.home()
        installs = Path(os.getenv("MISE_DATA_DIR") or home / ".local/share/mise")
        selected = found[0]
        managed = selected.is_relative_to(installs) or selected.resolve().is_relative_to(
            installs.resolve()
        )
        cargo = Path(os.getenv("CARGO_HOME") or home / ".cargo") / "bin"
        if name in ("rustc", "cargo") and selected.parent == cargo:
            managed = True
        if not managed:
            print(f"Review {name}: expected mise or its Rust toolchain, found {selected}")
    binaries = {}
    for path in found:
        if (
            path.parent.name not in ("shims", "command-wrappers")
            and "command-wrappers" not in path.parts
        ):
            binaries.setdefault(path.resolve(), path)
    if verbose or len(binaries) > 1:
        print(f"{name}: PATH selects {found[0]}")
        for path in found:
            kind = (
                "shim"
                if path.parent.name == "shims"
                else "wrapper"
                if "command-wrappers" in path.parts
                else "binary"
            )
            resolved = path.resolve()
            provider = ""
            if "Cellar" in resolved.parts:
                parts = resolved.parts[resolved.parts.index("Cellar") + 1 :]
                provider = " (Homebrew " + " ".join(parts[:2]) + ")"
            elif path.is_relative_to("/usr/bin"):
                provider = " (macOS)"
            print(f"  {kind:7} {path}{provider}")
        if len(binaries) > 1:
            print("  Multiple providers, check precedence if unexpected")
    if verbose:
        cwd = os.environ.get("DOTS_CALLER") or os.environ.get("MISE_ORIGINAL_CWD") or os.getcwd()
        cmd = ["mise", "-C", cwd]
        lookup = subprocess.run([*cmd, "which", name], capture_output=True, text=True)
        if lookup.returncode:
            print("No mise provider resolved in this directory")
            return
        tool = output(*cmd, "which", "--plugin", name)
        version = output(*cmd, "which", "--version", name)
        print(f"mise: {tool} {version} → {lookup.stdout.strip()}")
        for row in json.loads(output(*cmd, "ls", "--current", "--json", tool)):
            if row["version"] != version:
                continue
            if not row.get("source", {}).get("path"):
                print("Source:", row.get("source", {}).get("type", "unknown"))
                continue
            source = Path(row["source"]["path"])
            print(f"Configured by {source}")
            lock = source.parent / "mise.lock"
            if source.resolve() == Path("mise/config.toml").resolve():
                for filename in read(source).get("include", []):
                    if tool in read(source.parent / filename).get("tools", {}):
                        print("Profile:", filename)
            entries = read(lock).get("tools", {}).get(tool, []) if lock.exists() else []
            print(
                "Matching lock:", "yes" if any(e["version"] == version for e in entries) else "no"
            )


if __name__ == "__main__":
    match sys.argv[1:]:
        case ["locks"]:
            sys.exit(locks())
        case ["audit"]:
            packages()
            for name in (
                "ffmpeg",
                "python3",
                "node",
                "clang",
                "cmake",
                "docker",
                "gh",
                "rustc",
                "cargo",
            ):
                explain(name)
        case ["why", name]:
            explain(name, True)
        case _:
            sys.exit("Expected locks, audit or why TOOL")
