"""Inspect only declared dependencies and counts, never private values."""

import json
import os
import shutil
import subprocess
import sys
import tempfile

from common import apply, arg, home, repo, run, save, state, toml

manifest = toml(repo / ".mise/v2/tools.toml")


def check(commands):
    missing = []
    for name in sorted(set(commands)):
        installed = shutil.which(name) or (home / ".local/share/nvim/mason/bin" / name).is_file()
        print(name, "available" if installed else "missing")
        if not installed:
            missing.append(name)
    return missing


def editors(mode):
    profiles = arg("profile", "developer").split(",")
    if "workstation" in profiles:
        profiles = list(manifest["editors"])
    if "web" in profiles:
        profiles.append("developer")
    if any(k not in manifest["editors"] for k in profiles):
        sys.exit("Unknown editor profile")
    selected = [manifest["editors"][k] for k in profiles]
    if mode == "servers":
        languages = json.loads((repo / ".mise/v2/servers.json").read_text())
        selected_languages = {"developer": "Rust", "web": "TypeScript", "ai": "Python"}
        zed = {}
        lua = []
        for profile, language in selected_languages.items():
            if profile not in profiles:
                continue
            server, name, command, types = languages[language]
            zed[language] = {"language_servers": [server]}
            args = [command] + ([] if language == "Rust" else ["--stdio"])
            lua.append(
                f'vim.lsp.config("{name}", {{ cmd = {{ {", ".join(map(json.dumps, args))} }}, filetypes = {{ {", ".join(map(json.dumps, types))} }} }})'
            )
            lua.append(f'vim.lsp.enable("{name}")')
        if not zed:
            sys.exit("Choose developer, web or ai for server configuration")
        root = state / "servers"
        for name, value in [
            ("settings.json", json.dumps({"languages": zed}, indent=2)),
            ("servers.lua", "\n".join(lua) + "\n"),
        ]:
            print(root / name, value)
            if apply:
                save(root / name, value)
        return
    if mode == "snippets":
        for path in [
            home / ".config/zed/snippets/python.json",
            home / ".config/nvim/snippets/python.json",
        ]:
            print(path)
            if apply:
                path.parent.mkdir(parents=True, exist_ok=True)
                if path.exists() or path.is_symlink():
                    print("Existing file preserved")
                    continue
                with path.open("x") as f:
                    f.write((repo / ".mise/v2/snippets.json").read_text())
        return
    if mode not in ("status", "extensions", "check", "diff"):
        sys.exit("Unknown editor action")
    wanted = sorted({x for p in selected for x in p["extensions"]})
    installed = home / "Library/Application Support/Zed/extensions/installed"
    missing = [name for name in wanted if not (installed / name).is_dir()]
    print("Missing extensions", missing)
    print(json.dumps({"auto_install_extensions": dict.fromkeys(wanted, True)}))
    if mode == "extensions" and apply:
        path = home / ".config/zed/settings.json"
        if path.is_symlink() or not path.is_file():
            sys.exit("Seed private settings first")
        sys.path.insert(0, str(repo / ".mise/lib"))
        from personal import parse

        before = path.read_text()
        data = parse(before)
        for name in wanted:
            data.setdefault("auto_install_extensions", {}).setdefault(name, True)
        state.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(
            mode="w", dir=state, prefix="editor-backup-", delete=False
        ) as f:
            f.write(before)
            print("Previous settings", f.name)
        save(path, data)
    if mode != "extensions":
        absent = check([x for p in selected for x in p["commands"]])
        if mode == "check" and (missing or absent):
            sys.exit(1)


def ai(mode):
    if mode in ("models", "tools"):
        if mode == "models":
            print("System RAM bytes", run("sysctl", "-n", "hw.memsize"), flush=True)
        os.environ["usage_mode"] = "model" if mode == "models" else mode
        os.execv(sys.executable, [sys.executable, "-B", str(repo / ".mise/lib/context.py")])
    if mode == "skills":
        sys.exit(subprocess.call([".mise/tasks/skills"]))
    if mode not in ("check", "status", "integrations"):
        sys.exit("Unknown AI action")
    missing = [] if mode == "integrations" else check(manifest["agents"]["commands"])
    for name, command in manifest["integrations"].items():
        print(name, command, "available" if shutil.which(command) else "optional")
    inventories = {}
    known = set(manifest["integrations"].values())
    for host, path in manifest["mcp"].items():
        inventories[host] = set()
        file = home / path
        if file.is_file():
            try:
                data = toml(file) if path.endswith(".toml") else json.loads(file.read_text())
                entries = data.get("mcp_servers", data.get("mcpServers", {}))
                if not isinstance(entries, dict):
                    sys.exit("Expected an MCP table")
                inventories[host] = set(entries)
                refs = {
                    os.path.basename(v["command"])
                    for v in entries.values()
                    if isinstance(v, dict) and isinstance(v.get("command"), str)
                }
                print(
                    host,
                    "declared commands",
                    sorted(known & refs),
                    "other commands",
                    len(refs - known),
                )
                print(
                    host,
                    len(data.get("mcp_servers", data.get("mcpServers", {}))),
                    "configured MCP entries",
                )
            except ValueError:
                sys.exit("Invalid private configuration for " + host)
    for host, names in inventories.items():
        print(
            host,
            "integrations absent from other clients",
            len(names - set.intersection(*inventories.values())),
        )
    if mode == "check":
        result = subprocess.call([".mise/tasks/skills"])
        sys.exit(int(bool(result or missing)))


if __name__ == "__main__":
    (editors if sys.argv[1:] == ["editors"] else ai)(arg("action", "status"))
