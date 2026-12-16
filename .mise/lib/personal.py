"""Seed private app files without making future GUI saves public."""

import json
import os
import re
import stat
import subprocess
import sys
import tempfile
from pathlib import Path


def parse(text):
    # Preserve // inside quoted values. Fail closed for unsupported JSONC.
    clean = re.sub(
        r'"(?:\\.|[^"\\])*"|//[^\n]*|/\*.*?\*/|,(?=\s*[}\]])',
        lambda m: m[0] if m[0].startswith('"') else "",
        text,
        flags=re.DOTALL,
    )
    return json.loads(clean)


def guard(text):
    data = parse(text)
    if (
        not isinstance(data, dict)
        or data.get("ssh_connections")
        or re.search(r'/(Users|home)/[^/"\s]+', text + json.dumps(data))
    ):
        raise SystemExit("Private remote settings or home paths in shared Zed settings")


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        tmp.write(data)
    os.replace(tmp.name, path)


def main():
    seed = Path("zed/settings.json")
    if "check" in sys.argv:
        guard(subprocess.check_output(["git", "show", ":zed/settings.json"], text=True))
        return
    apply = os.getenv("usage_apply") == "true"
    root = Path.home() / ".config"
    state = Path.home() / ".local/state/dots/personal"
    target = root / seed
    base = parse(seed.read_text())
    overlay = state / "zed.local.json"
    if target.is_symlink() and target.resolve() != seed.resolve():
        sys.exit("Unexpected Zed settings link. Inspect before migrating.")
    if target.exists() and (target.is_symlink() or os.getenv("usage_capture") == "true"):
        # Preserve local changes, including deliberately absent settings.
        live = target.read_bytes()
        current = parse(live.decode())
        delta = {
            "values": {
                k: v
                for k, v in current.items()
                if k not in base or v != base[k] or k == "ssh_connections"
            },
            "omit": sorted(base.keys() - current.keys()),
        }
        print("Capture private Zed differences and detach the live settings file")
        if apply:
            write(overlay, json.dumps(delta, indent=2).encode())
            write(target, live)
    elif not target.exists() or os.getenv("usage_render") == "true":
        guard(seed.read_text())
        print("Render Zed defaults plus the private overlay")
        if apply:
            delta = json.loads(overlay.read_text()) if overlay.exists() else {}
            base.update(delta.get("values", {}))
            for key in delta.get("omit", []):
                base.pop(key, None)
            if target.exists():
                write(state / "zed.before.json", target.read_bytes())
            write(target, (json.dumps(base, ensure_ascii=False, indent=2) + "\n").encode())
    for name in ("atuin/config.toml", "zellij/config.kdl"):
        dest = root / name
        if not dest.exists() and not dest.is_symlink():
            print("Seed", name)
            if apply:
                write(dest, Path(name).read_bytes())
    env = Path("mise/.env")
    if env.is_symlink():
        sys.exit("Refusing unexpected environment link")
    if env.exists() and env.stat().st_uid != os.getuid():
        sys.exit("Unexpected environment owner")
    if not env.exists() or stat.S_IMODE(env.stat().st_mode) != 0o600:
        print("Set private environment permissions")
        if apply:
            env.touch(mode=0o600, exist_ok=True)
            env.chmod(0o600)


if __name__ == "__main__":
    main()
