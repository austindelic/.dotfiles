"""Read project metadata without executing its code or logging environment values."""

import http.client
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

mode = os.getenv("usage_mode", "summary")
caller = Path(os.getenv("DOTS_CALLER") or os.getenv("MISE_ORIGINAL_CWD") or ".").resolve()
apply = os.getenv("usage_apply") == "true"
os.umask(0o077)
state = Path.home() / ".local/state/dots"


def git(*args):
    return subprocess.check_output(
        ["git", "--no-optional-locks", "-c", "core.fsmonitor=false", "-C", caller, *args],
        text=True,
        errors="replace",
        timeout=15,
        env=dict(os.environ, GIT_NO_LAZY_FETCH="1"),
    ).rstrip("\n")


if mode == "trust":
    sys.exit(subprocess.call(["mise", "-C", caller, "trust", "--show"]))
if mode == "model":
    client = http.client.HTTPConnection("127.0.0.1", 11434, timeout=3)
    try:
        client.request("GET", "/api/tags")
        response = client.getresponse()
        if response.status != 200:
            sys.exit("Local model service unavailable")
        models = {item["name"]: item for item in json.loads(response.read(2**20))["models"]}
    except (OSError, ValueError, KeyError, http.client.HTTPException):
        sys.exit("Ollama loopback service unavailable or unexpected response")
    print(len(models), "local models")
    if os.getenv("usage_model") and os.environ["usage_model"] not in models:
        sys.exit("Requested model missing")
    if os.getenv("usage_model"):
        item = models[os.environ["usage_model"]]
        size = int(item.get("size", 0))
        ram = int(subprocess.check_output(["sysctl", "-n", "hw.memsize"]))
        print(
            "Model bytes",
            size,
            "system RAM",
            ram,
            "quantization",
            item.get("details", {}).get("quantization_level", "unknown"),
        )
        if size >= ram:
            print("Weights alone may exceed RAM. Allow additional space for context and runtime.")
    sys.exit()
root = Path(git("rev-parse", "--show-toplevel"))
caller = root
if mode == "tools":
    manifest = root / ".capabilities.toml"
    spec = (
        tomllib.loads(manifest.read_text())
        if manifest.is_file()
        else {"required": ["git", "mise"], "optional": ["rg", "fzf", "zed"]}
    )
    failed = False
    for group in ("required", "optional"):
        for tool in spec.get(group, []):
            if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._+-]*", tool):
                sys.exit("Invalid binary name")
            present = shutil.which(tool, path=os.getenv("DOTS_CALLER_PATH") or os.environ["PATH"])
            print(group, tool, "available" if present else "missing")
            if not present and group == "required":
                failed = True
    sys.exit(int(failed))
sha = git("rev-parse", "HEAD")
if mode == "worktree":
    print("Detached checkout of", sha, "with a sibling cache and build directory")
    if apply:
        base = state / "worktrees"
        base.mkdir(parents=True, exist_ok=True)
        dest = Path(tempfile.mkdtemp(dir=base))
        for name in ("cache", "build"):
            (dest / name).mkdir()
        print(git("worktree", "add", "--detach", str(dest / "repo"), sha))
        print("Checkout", dest / "repo")
        print("XDG_CACHE_HOME", dest / "cache", "CARGO_TARGET_DIR", dest / "build")
    sys.exit()
summary = {
    "commit": sha,
    "branch": git("branch", "--show-current") or "detached",
    "checkout": root.name,
    "tracked_changes": len(git("diff", "--name-only", "-z", "HEAD").split("\0")) - 1,
    "checks": [
        name
        for name in ("check", "test", "lint", "doctor")
        if (root / ".mise/tasks" / name).is_file()
    ],
}
if mode == "handoff":
    for key in ("goal", "checks", "risk", "next"):
        summary[key] = os.getenv("usage_" + key) or "unspecified"
    if apply and "unspecified" in summary.values():
        sys.exit("Supply --goal --checks --risk --next")
elif mode != "summary":
    sys.exit("Unknown context mode")
text = json.dumps(summary, indent=2)
print(text)
if mode == "handoff" and apply:
    state.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        "w", dir=state, prefix="handoff-", suffix=".json", delete=False
    ) as f:
        f.write(text + "\n")
        print(f.name)
