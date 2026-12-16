"""Bounded checks. Machine-readable output contains only fixed labels and counts."""

import json
import os
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

results = []
strict = os.getenv("usage_strict") == "true"
machine = os.getenv("usage_json") == "true"


def check(label, command=None, *, ok=True, required=True, timeout=40):
    start = time.monotonic()
    state = "pass"
    if command:
        with subprocess.Popen(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            start_new_session=True,
            text=True,
            errors="replace",
            env=dict(os.environ, MISE_AUTO_INSTALL="0", HOMEBREW_NO_AUTO_UPDATE="1"),
        ) as p:
            try:
                output = p.communicate(timeout=timeout)[0]
                ok = p.returncode == 0
                if label != "weekly-loaded" and not machine and (label == "workstation" or not ok):
                    print(output.rstrip())
            except subprocess.TimeoutExpired:
                os.killpg(p.pid, signal.SIGKILL)
                p.communicate()
                state = "timeout"
    if state == "pass" and not ok:
        state = "fail" if required else "warning"
    results.append(
        {
            "check": label,
            "state": state,
            "required": required,
            "ms": round((time.monotonic() - start) * 1000),
        }
    )
    if not machine:
        print(label, state)


state = Path.home() / ".local/state/dots"
if len(sys.argv) > 1 and sys.argv[1] == "inventory":
    import re

    keys = set()
    env = Path("mise/.env")
    if env.exists():
        keys = set(
            re.findall(r"(?m)^\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=", env.read_text())
        )
    print(
        "Global dotenv keys",
        len(keys),
        "inherited by this task",
        len(keys.intersection(os.environ)),
    )
    for name in [
        ".dotfiles/mise/.env",
        ".local/state/dots/personal",
        ".config/zed/settings.json",
        ".config/atuin/config.toml",
        ".config/zellij/config.kdl",
        ".local/share/atuin",
        ".ssh",
        ".config/gh/hosts.yml",
        ".dotfiles/agents/private",
        ".local/share/zoxide",
    ]:
        p = Path.home() / name
        print(name, "present" if p.exists() else "absent")
    print("Local manifests", len(list(Path("mise/conf.d").glob("*.local.toml"))))
    for group in ["agents", "btop", "ghostty", "zed", "karabiner", "wallpapers"]:
        print(
            group,
            len(
                subprocess.check_output(["git", "status", "--porcelain", "-z", "--", group]).split(
                    b"\0"
                )
            )
            - 1,
            "changes",
        )
    sys.exit()
check("workstation", ["/bin/zsh", "-ef", ".mise/lib/workstation.zsh"], timeout=120)
env = Path("mise/.env")
check(
    "private-environment",
    ok=env.is_file()
    and not env.is_symlink()
    and env.stat().st_mode & 0o777 == 0o600
    and env.stat().st_uid == os.getuid(),
)
check("profiles", ["env", "usage_test=true", ".mise/tasks/profiles"])
check("plugin-revisions", ["python3", ".mise/lib/plugins.py", "verify"], required=False)
if shutil.which("ghostty"):
    check("ghostty", ["ghostty", "+validate-config"], required=False)
if shutil.which("zellij"):
    check(
        "zellij",
        ["zellij", "--config", str(Path("zellij/config.kdl").resolve()), "setup", "--check"],
        required=False,
    )
check(
    "weekly-loaded",
    ["launchctl", "print", f"gui/{os.getuid()}/dev.mise.dots-health"],
    required=False,
)
stamp = state / "weekly.json"
try:
    last = json.loads(stamp.read_text())
    recent = 0 <= time.time() - last["time"] < 9 * 86400 and last["exit"] == 0
except (OSError, ValueError, KeyError, TypeError):
    recent = False
check("weekly-success", ok=recent, required=False)
if machine:
    print(json.dumps({"schema": 1, "checks": results}))
sys.exit(int(any(r["state"] != "pass" and (strict or r["required"]) for r in results)))
