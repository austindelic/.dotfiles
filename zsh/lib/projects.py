"""On-demand project metadata. No fetch, package installs or sourcing projects."""

import json
import os
import subprocess
import sys
import tempfile
import time
import tomllib
from datetime import date
from pathlib import Path

cache = Path(os.getenv("XDG_CACHE_HOME") or Path.home() / ".cache") / "zsh/projects.json"
mode, *args = sys.argv[1:]
manifests = {
    "package.json": "JS/TS",
    "Cargo.toml": "Rust",
    "go.mod": "Go",
    "pyproject.toml": "Python",
    "build.zig": "Zig",
    "Package.swift": "Swift",
}


def run(directory, *command):
    try:
        return subprocess.run(
            command,
            cwd=directory,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            timeout=5,
            text=True,
            errors="replace",
            env=dict(os.environ, GIT_NO_LAZY_FETCH="1"),
        ).stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return ""


def clean(text):
    return "".join(c if c.isprintable() else " " for c in text)[:200]


def manager(directory):
    try:
        declared = (
            json.loads((directory / "package.json").read_text())
            .get("packageManager", "")
            .split("@")[0]
        )
    except (OSError, ValueError, AttributeError):
        declared = ""
    if declared in ("npm", "yarn", "pnpm", "bun"):
        return declared
    found = {
        m
        for f, m in [
            ("bun.lock", "bun"),
            ("bun.lockb", "bun"),
            ("yarn.lock", "yarn"),
            ("pnpm-lock.yaml", "pnpm"),
            ("package-lock.json", "npm"),
        ]
        if (directory / f).exists()
    }
    return next(iter(found)) if len(found) == 1 else "ambiguous" if found else "npm"


def inspect(directory, previous=None):
    def git(*args):
        return subprocess.run(
            ["git", "--no-optional-locks", "-c", "core.fsmonitor=false", *args],
            cwd=directory,
            check=True,
            capture_output=True,
            timeout=6,
            text=True,
            errors="replace",
            env=dict(os.environ, GIT_NO_LAZY_FETCH="1", GIT_TERMINAL_PROMPT="0"),
        ).stdout

    row = {
        "updated": int(directory.stat().st_mtime),
        "changes": None,
        "behind": None,
        "ahead": None,
        "branch": "",
        "trees": [],
        "checked": int(time.time()),
        "tracking": "not a repository",
    }
    if not (directory / ".git").exists():
        return row
    try:
        lines = git("status", "--porcelain=v2", "--branch").splitlines()
        info = {k: v for k, v in (l[2:].split(" ", 1) for l in lines if l.startswith("# branch."))}
        branch = info["branch.head"]
        row.update(
            branch=branch,
            changes=sum(not l.startswith("# ") for l in lines),
            tracking="detached" if branch == "(detached)" else "no upstream",
        )
        if "branch.upstream" in info:
            row["tracking"] = "upstream unavailable"
            if "branch.ab" in info:
                a, b = info["branch.ab"].split()
                row.update(ahead=int(a), behind=-int(b), tracking="tracked")
        row["oid"] = info["branch.oid"]
        if (
            previous
            and previous.get("oid") == row["oid"]
            and row["oid"] != "(initial)"
            and previous.get("changes") is not None
        ):
            row["updated"] = previous["updated"]
        elif info["branch.oid"] != "(initial)":
            row["updated"] = int(git("log", "-1", "--format=%ct"))
        row["trees"] = [
            l[9:]
            for l in git("worktree", "list", "--porcelain", "-z").split("\0")
            if l.startswith("worktree ")
        ]
        fetch = directory / git("rev-parse", "--git-path", "FETCH_HEAD").strip()
        if fetch.is_file():
            row["fetch"] = int(fetch.stat().st_mtime)
    except (subprocess.SubprocessError, OSError, ValueError, KeyError) as error:
        row.update(changes=None, tracking=type(error).__name__, ahead=None, behind=None)
    return row


def show(directory, row):
    print(
        clean(directory.name), " ".join(v for k, v in manifests.items() if (directory / k).exists())
    )
    if (directory / "package.json").is_file():
        print("Package manager", manager(directory))
    if row:
        if row["changes"] is not None:
            print(clean(row["branch"]), "·", row["changes"], "changes")
        if row.get("tracking") == "tracked":
            print(row["ahead"], "ahead", row["behind"], "behind upstream")
        else:
            print(row.get("tracking", "refresh required"))
        for label, field in [("Last fetch", "fetch"), ("Last picker visit", "visit")]:
            if row.get(field):
                print(label, date.fromtimestamp(row[field]))
        print("Last commit or directory update", date.fromtimestamp(row["updated"]))
        print("Snapshot", date.fromtimestamp(row["checked"]))
        print(*map(clean, row["trees"][:6]), sep="\n")
    else:
        print("Run project refresh for Git snapshots.")
    port = ""
    tasks = {p.name for p in (directory / ".mise/tasks").glob("*") if p.is_file()}
    for name in ("mise.toml", ".mise.toml"):
        try:
            with (directory / name).open("rb") as stream:
                config = tomllib.load(stream)
                tasks.update(config.get("tasks", {}))
                env = config.get("env", {})
                if isinstance(env, dict):
                    port = str(env.get("PORT", port))
        except (OSError, ValueError):
            pass
    if port.isdecimal() and len(port) <= 5 and 0 < int(port) < 65536:
        print("Declared PORT", port)
    if tasks:
        print("Tasks", ", ".join(map(clean, sorted(tasks)[:20])))
    readme = directory / "README.md"
    if readme.is_file():
        with readme.open(errors="replace") as stream:
            print(*map(clean, stream.read(750).splitlines()[:8]), sep="\n")


def summary(directory, cached):
    show(directory, data.get(str(directory)) if cached else inspect(directory))
    if (directory / "package.json").exists() and not (directory / "node_modules").exists():
        print("No node_modules directory. Check the package manager before installing.")
    for filename, tool in [
        (".nvmrc", "node"),
        (".node-version", "node"),
        (".python-version", "python3"),
    ]:
        version = directory / filename
        if version.is_file():
            wanted = version.read_text().strip().lstrip("v")
            actual = run(directory, tool, "--version").split()
            print(tool, "requested", wanted, "active", " ".join(actual) or "missing")
            if wanted and wanted[0].isdigit() and actual:
                parts = wanted.split(".")
                if actual[-1].lstrip("v").split(".")[: len(parts)] != parts:
                    print("Possible runtime mismatch")
    port = os.getenv("PORT", "")
    if port.isdecimal() and len(port) <= 5 and 0 < int(port) < 65536:
        listener = run(directory, "lsof", "-nP", "-iTCP:" + port, "-sTCP:LISTEN")
        print("PORT", port, "already in use" if listener else "no visible listener")
        for pid in run(
            directory, "lsof", "-nP", "-t", "-iTCP:" + port, "-sTCP:LISTEN"
        ).splitlines():
            if not pid.isdigit():
                continue
            cwd = run(directory, "lsof", "-a", "-p", pid, "-d", "cwd", "-Fn")
            paths = [Path(l[1:]) for l in cwd.splitlines() if l.startswith("n/")]
            print(
                pid,
                "unknown owner"
                if not paths
                else "project listener"
                if any(p.is_relative_to(directory) for p in paths)
                else "other directory",
            )
    if os.getenv("ZSH_WARN_PRODUCTION") == "1" and any(
        os.getenv(k, "").lower() in ("prod", "production")
        for k in ("NODE_ENV", "APP_ENV", "RAILS_ENV")
    ):
        print("Advisory: an environment variable indicates production. Verify the actual target.")


try:
    data = json.loads(cache.read_text())
except (OSError, ValueError):
    data = {}
if mode == "summary":
    path = Path(args[0])
    summary(Path(run(path, "git", "rev-parse", "--show-toplevel") or path), "--cached" in args[1:])
    sys.exit()

if mode == "reviews":
    import shutil

    if not shutil.which("gh"):
        sys.exit("Missing GitHub CLI")
    directory = Path(args[0]).resolve()
    row = data.get(str(directory))
    if row:
        print("Cached branch", clean(row.get("branch", "")), date.fromtimestamp(row["checked"]))
    try:
        result = subprocess.run(
            [
                "gh",
                "pr",
                "list",
                "--json",
                "number,headRefName,reviewDecision,isDraft",
                "--limit",
                "50",
            ],
            cwd=directory,
            check=True,
            capture_output=True,
            text=True,
            timeout=15,
            env=dict(os.environ, GH_PROMPT_DISABLED="1"),
        )
        prs = json.loads(result.stdout)
        if not isinstance(prs, list):
            raise ValueError
        print(len(prs), "open pull requests returned")
        for pr in prs:
            head = pr["headRefName"]
            marker = "*" if row and row.get("branch") == head else " "
            print(
                marker,
                pr["number"],
                clean(head),
                "draft" if pr["isDraft"] else clean(pr["reviewDecision"] or "pending"),
            )
    except (subprocess.SubprocessError, KeyError, TypeError, ValueError, OSError):
        sys.exit("Review provider unavailable or unexpected response")
    sys.exit()

if mode == "manager":
    print(manager(Path.cwd()))
    sys.exit()
if mode == "visit":
    key = str(Path(args[0]).resolve())
    if key not in data:
        data[key] = inspect(Path(key))
    data[key]["visit"] = int(time.time())
elif mode == "refresh":
    from concurrent.futures import ThreadPoolExecutor

    fresh = {}

    def scan(path):
        old = data.get(str(path), {})
        row = inspect(path, None if os.getenv("PROJECT_FULL") == "1" else old)
        row["visit"] = old.get("visit", 0)
        return str(path), row

    paths = {
        p.resolve()
        for root in map(Path, args)
        if root.is_dir()
        for p in root.iterdir()
        if p.is_dir()
        and not p.name.startswith(".")
        and p.name not in ("node_modules", "target", "vendor")
    }
    with ThreadPoolExecutor(max_workers=4) as pool:
        fresh.update(pool.map(scan, sorted(paths)))
    data = fresh
    print("Indexed", len(data), "directories")
if mode in ("refresh", "visit"):
    cache.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", dir=cache.parent, delete=False) as f:
        json.dump(data, f)
    os.replace(f.name, cache)
    sys.exit()

if mode == "preview":
    path = Path(args[0]).resolve()
    show(path, data.get(str(path)))
    sys.exit()
if not data:
    sys.exit("Run project refresh first.")
roots = {Path(p).resolve() for p in args}
for name, row in sorted(
    data.items(), key=lambda item: (item[1].get("visit", 0), item[1]["updated"]), reverse=True
):
    if Path(name).parent not in roots or not Path(name).is_dir():
        continue
    if mode == "archive":
        if (
            time.time() - row["checked"] < 86400
            and row.get("tracking") == "tracked"
            and time.time() - max(row["updated"], row.get("visit", 0)) > 90 * 86400
        ):
            live = inspect(Path(name))
            if (
                live["changes"] == live["ahead"] == live["behind"] == 0
                and len(live["trees"]) == 1
                and live["updated"] == row["updated"]
                and time.time() - live.get("fetch", 0) < 7 * 86400
            ):
                print("Review", date.fromtimestamp(row["updated"]), repr(name))
    elif (
        mode == "recent"
        or (mode == "dirty" and row["changes"])
        or (mode == "outdated" and row["behind"])
    ):
        sys.stdout.buffer.write(os.fsencode(name) + b"\0")
