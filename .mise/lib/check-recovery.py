"""Negative tests with a disposable index, clean environment and working tree."""

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from health import prune_candidates

assert prune_candidates("") == []
assert prune_candidates("remove brew:icu4c@78@78.3\nremove brew:tap/owner/pkg@1.2") == [
    "icu4c@78",
    "tap/owner/pkg",
]
try:
    prune_candidates("would remove brew:unknown")
except SystemExit:
    pass
else:
    raise AssertionError("Unknown prune format passed")

repo = Path.cwd()
python = sys.executable
with tempfile.TemporaryDirectory(prefix="dots fixture ") as home:
    root = Path(home).resolve()
    env = {
        "HOME": str(root),
        "PATH": os.environ["PATH"],
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": "/dev/null",
        "GIT_AUTHOR_NAME": "fixture",
        "GIT_AUTHOR_EMAIL": "test@example.invalid",
        "GIT_COMMITTER_NAME": "fixture",
        "GIT_COMMITTER_EMAIL": "test@example.invalid",
        "MISE_OFFLINE": "1",
        "MISE_AUTO_INSTALL": "0",
    }

    def run(*cmd, fail=False, **extra):
        proc = subprocess.run(
            cmd, cwd=root, env={**env, **extra}, capture_output=True, text=True, timeout=30
        )
        if fail != (proc.returncode != 0):
            raise AssertionError((cmd, proc.returncode, proc.stderr[-300:]))
        return proc.stdout

    def script(name, *args, **opts):
        return run(python, repo / ".mise/lib" / name, *args, **opts)

    run("git", "init", "-q", "-b", "main")
    (root / "zed").mkdir()
    settings = root / "zed/settings.json"
    settings.write_text('{"theme":"plain"}')
    run("git", "add", "zed")
    settings.write_text('{"ssh_connections":[{"host":"example.invalid"}]}')
    script("personal.py", "check")
    run("git", "add", "zed")
    settings.write_text("{}")
    script("personal.py", "check", fail=True)
    (root / "AGENTS.md").write_text("hello")
    (root / "CLAUDE.md").symlink_to("AGENTS.md")
    (root / ".gitignore").write_text("ignored\n")
    run("git", "add", ".")
    run("git", "commit", "-qm", "base")
    (root / "ignored").write_text("private")
    (root / "extra").write_text("untracked")
    (root / "AGENTS.md").write_text("new")
    archive = Path(script("snapshot.py", usage_apply="true").splitlines()[-1])
    (root / "AGENTS.md").write_text("other")
    assert "Different" in script("snapshot.py", usage_recover=archive.name)
    script("snapshot.py", usage_recover=archive.name, usage_apply="true")
    out = next(archive.parent.glob("recovered-*"))
    assert (out / "CLAUDE.md").read_text() == "new" and (root / "AGENTS.md").read_text() == "other"
    assert not (out / "ignored").exists() and not (out / "extra").exists()
    archive.write_bytes(archive.read_bytes()[:70])
    script("snapshot.py", usage_recover=archive.name, usage_apply="true", fail=True)
    run("git", "add", "-f", "ignored")
    script("snapshot.py", usage_apply="true", fail=True)
    for filename in (".mise.toml", "mise.lock", ".mise/sidecars.sha256", "mise/mise.lock"):
        (root / filename).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(repo / filename, root / filename)
    for file in (repo / "mise").glob("config*.toml"):
        shutil.copy(file, root / "mise")
    shutil.copytree(repo / "mise/.mise/locks", root / "mise/.mise/locks")
    script("health.py", "locks")
    next((root / "mise/.mise/locks").rglob("aube-lock.yaml")).write_text("broken")
    script("health.py", "locks", fail=True)
    for name in ("-a:tab\té", "space name"):
        (root / name).write_text("needle-line\n")
    results = run(python, repo / "zsh/lib/dev.py", "matches", "all", "needle-line")
    paths = []
    for line in results.splitlines():
        key, num, _ = line.split("\t")
        paths.append(Path(run(python, repo / "zsh/lib/dev.py", "open", key, num).rstrip("\0")).name)
    assert sorted(paths) == ["-a:tab\té:1", "space name:1"]
    for lock, manager in [("bun.lock", "bun"), ("pnpm-lock.yaml", "pnpm"), ("yarn.lock", "yarn")]:
        (root / lock).touch()
        assert run(python, repo / "zsh/lib/projects.py", "manager").strip() == manager
        (root / lock).unlink()
    print(
        "Private settings, snapshot corruption, sidecar drift, search identity and package managers passed"
    )
