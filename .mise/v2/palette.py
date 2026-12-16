"""List resources without evaluating a selected line."""

import hashlib
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

from common import apply, arg, caller, home, repo, run

sources = {
    "processes": ["ps", "-axo", "pid,user,%cpu,%mem,comm"],
    "ports": ["lsof", "-nP", "-iTCP", "-sTCP:LISTEN"],
    "branches": [
        "git",
        "for-each-ref",
        "--format=%(refname:short) %(upstream:short) %(upstream:track)",
        "refs/heads/",
    ],
    "recent": ["zoxide", "query", "--list"],
    "sessions": ["zellij", "list-sessions", "-n"],
    "containers": ["docker", "ps", "--format", "{{.Names}}\t{{.Status}}\t{{.Ports}}"],
    "services": ["brew", "services", "list"],
    "launchd": ["launchctl", "list"],
    "history": ["git", "log", "-100", "--oneline", "--decorate", "--no-color"],
    "review": [
        "gh",
        "pr",
        "list",
        "--json",
        "number,title,url",
        "--jq",
        ".[]|[.number,.title,.url]|@tsv",
    ],
}
special = ["worktrees", "repos", "tasks", "docs", "changes", "health"]


def git(path, *args):
    return run("git", "-C", path, *args)


def status(path):
    branch = git(path, "branch", "--show-current") or "detached"
    dirty = git(path, "status", "--porcelain=v1", "--no-renames", "-z").count(chr(0))
    tracking = "no upstream"
    if (
        subprocess.run(
            ["git", "-C", path, "rev-parse", "--verify", "@{upstream}"], capture_output=True
        ).returncode
        == 0
    ):
        ahead, behind = git(
            path, "rev-list", "--left-right", "--count", "HEAD...@{upstream}"
        ).split()
        tracking = f"ahead {ahead} behind {behind}"
    local = git(path, "rev-list", "--count", "HEAD", "--not", "--remotes")
    reflog = git(path, "reflog", "show", "-1", "--date=unix", "--format=%gD", "HEAD")
    stamp = re.search(r"[{]([0-9]+)[}]", reflog)
    age = (time.time() - int(stamp[1])) / 86400 if stamp else None
    risks = []
    if dirty:
        risks.append("uncommitted paths")
    if int(local):
        risks.append("unpublished commits")
    if age is None:
        risks.append("unknown activity")
    elif age > 90:
        risks.append("no HEAD movement for 90 days, inspect ignored files")
    session = (
        re.sub("[^A-Za-z0-9_-]", "-", path.name)[:24]
        + "-"
        + hashlib.sha256(str(path.resolve()).encode()).hexdigest()[:10]
    )
    return (
        f"{path}  {branch}  {tracking}  dirty paths {dirty}  local-only {local}  {session} "
        + ", ".join(risks)
    )


def listing(action):
    if action == "worktrees":
        paths = [
            Path(s[9:])
            for s in git(caller, "worktree", "list", "--porcelain", "-z").split("\0")
            if s.startswith("worktree ")
        ]
    elif action == "repos":
        paths = [
            p
            for r in [Path(os.environ.get("PROJECTS_HOME") or home / "Projects"), home / "work"]
            if r.is_dir()
            for p in r.iterdir()
            if (p / ".git").exists()
        ]
    elif action == "docs":
        return [
            f"{p.name}:{i}  {line.strip()}"
            for p in [
                repo / "README.md",
                *sorted((repo / "docs").glob("*.md")),
                repo / "zed/keymap.json",
                repo / "ghostty/config",
            ]
            for i, line in enumerate(p.read_text().splitlines(), 1)
            if line.strip()
        ]
    elif action == "tasks":
        return [
            item["name"] + "  " + (item.get("description") or "")
            for item in json.loads(run("mise", "tasks", "ls", "--no-global", "--json", cwd=caller))
        ]
    elif action == "health":
        return [
            status(caller),
            git(caller, "diff", "--stat"),
            git(caller, "diff", "--cached", "--stat"),
        ]
    elif action == "changes":
        ref = arg("ref", "HEAD")
        sha = git(caller, "rev-parse", "--verify", "--end-of-options", ref + "^{commit}")
        return git(caller, "diff", "--stat", sha, *(["HEAD"] if arg("ref") else [])).splitlines()
    elif action in sources:
        return run(*sources[action], cwd=caller).splitlines()
    else:
        sys.exit("Unknown resource")
    rows = []
    for path in paths:
        try:
            rows.append(status(path))
        except (subprocess.CalledProcessError, FileNotFoundError):
            rows.append(str(path) + " unavailable or empty, preserve")
    return rows


def choose(rows):
    if arg("list") or not sys.stdin.isatty():
        print(*rows, sep="\n")
        return None
    return subprocess.run(
        ["fzf", "--no-multi"], text=True, input="\n".join(rows), stdout=subprocess.PIPE
    ).stdout.strip()


def main():
    action = arg("action", "menu")
    if action == "menu":
        action = choose([*sources, *special])
        if not action:
            sys.exit()
    if action == "services" and arg("operation"):
        service = arg("service")
        if arg("operation") not in ("start", "stop", "restart") or service not in {
            r["name"] for r in json.loads(run("brew", "services", "list", "--json"))
        }:
            sys.exit("Choose an existing service and action")
        cmd = ["brew", "services", arg("operation"), service]
        print(*cmd)
        if apply:
            run(*cmd)
    else:
        row = choose(listing(action))
        if row:
            if action == "history":
                print(git(caller, "show", "--stat", row.split()[0]))
            else:
                print(row)


if __name__ == "__main__":
    main()
