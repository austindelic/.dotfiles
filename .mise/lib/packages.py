"""Check installed package ownership separately from project version requests."""

import json
import os
import subprocess
import tempfile
import tomllib
from pathlib import Path

os.umask(0o077)
state = Path.home() / ".local/state/dots"
if os.getenv("usage_projects") == "true":
    roots = [
        Path(os.getenv("PROJECTS_HOME") or Path.home() / "Projects"),
        Path(os.getenv("WORK_HOME") or Path.home() / "work"),
    ]
    roots.extend(Path(p) for p in os.getenv("PROJECT_ROOTS", "").split(":") if p)
    for root in roots:
        for child in sorted(root.glob("*")):
            if not child.is_dir() or child.is_symlink():
                continue
            for name in (
                ".mise.toml",
                "mise.toml",
                ".tool-versions",
                ".nvmrc",
                ".python-version",
                "rust-toolchain.toml",
            ):
                path = child / name
                if not path.is_file() or path.is_symlink():
                    continue
                if name.endswith("toml"):
                    try:
                        data = tomllib.loads(path.read_text())
                        tools = data.get("tools", {})
                        if name == "rust-toolchain.toml":
                            tools = {"rust": data["toolchain"]["channel"]}
                        for k, v in tools.items():
                            print(
                                repr(child.name),
                                repr(k),
                                repr(v.get("version", "unspecified") if isinstance(v, dict) else v),
                            )
                    except (ValueError, KeyError, OSError):
                        print(repr(child.name), "review", name)
                else:
                    print(repr(child.name), "review", name)
    raise SystemExit()
declared = tomllib.loads(Path("mise/conf.d/packages.toml").read_text())["bootstrap"]["packages"]
wanted = {key.split(":", 1)[1].split("/")[-1] for key in declared}
info = json.loads(
    subprocess.check_output(
        ["brew", "info", "--json=v2", "--installed"],
        timeout=240,
        env=dict(os.environ, HOMEBREW_NO_AUTO_UPDATE="1"),
    )
)
rows = {}
for item in info["formulae"]:
    rows["formula/" + item["name"]] = {
        "declared": bool(wanted.intersection([item["name"], *item["aliases"], *item["oldnames"]])),
        "requested": any(v.get("installed_on_request") for v in item["installed"]),
        "versions": [v["version"] for v in item["installed"]],
    }
for item in info["casks"]:
    rows["cask/" + item["token"]] = {
        "declared": item["token"] in wanted,
        "versions": item["installed"],
    }
print("Installed", len(rows), "declared matches", sum(row["declared"] for row in rows.values()))
target = state / "brew.json"
if target.exists():
    old = json.loads(target.read_text())
    for key in sorted(old.keys() | rows.keys()):
        if old.get(key) != rows.get(key):
            print("Changed", key)
if os.getenv("usage_apply") == "true":
    state.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", dir=state, delete=False) as tmp:
        json.dump(rows, tmp, sort_keys=True)
    os.replace(tmp.name, target)
