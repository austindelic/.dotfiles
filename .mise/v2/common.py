import json
import os
import subprocess
import tempfile
import tomllib
from pathlib import Path

os.umask(0o077)
repo = Path(__file__).resolve().parents[2]
home = Path.home()
state = home / ".local/state/dots"
local = home / ".config/dots"
caller = Path(os.getenv("DOTS_CALLER") or os.getenv("MISE_ORIGINAL_CWD") or os.getcwd()).resolve()


def arg(name, default=""):
    return os.getenv("usage_" + name) or default


apply = arg("apply") == "true"


def run(*args, cwd=None, timeout=30):
    return subprocess.check_output(args, cwd=cwd, text=True, timeout=timeout).strip()


def toml(path):
    return tomllib.loads(path.read_text())


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as f:
        f.write(data if isinstance(data, str) else json.dumps(data, indent=2) + "\n")
    os.replace(f.name, path)
