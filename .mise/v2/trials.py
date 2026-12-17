"""Check defaults, display rollback and process ownership only in fixtures."""

import json
import os
import subprocess
import sys
import time
import tomllib
from unittest.mock import patch

import displays
import macos
import windows
import workspace
from common import repo


def trial(root):
    domain = str(root / "fixture")
    record = root / "undo"
    for name, value in [("bool", True), ("int", 3), ("float", 4.5), ("str", "png")]:
        macos.change(domain, name, value, False, False, record)
        macos.change(domain, name, value, False, True, record)
        assert macos.read(domain, name, type(value)) == value
        macos.change(domain, name, value, True, True, record)
        assert macos.read(domain, name, type(value)) is None
    assert json.loads(record.read_text()) == {}
    before = ["id:one res:100x100"]
    after = ["id:one res:200x200"]
    with (
        patch.object(displays, "run") as move,
        patch.object(displays, "current", return_value=before),
    ):
        displays.use(before, before, True)
        move.assert_not_called()
        try:
            displays.use(before, after, True)
        except RuntimeError:
            pass
        else:
            raise AssertionError("Expected rollback")
        assert move.call_args.args == ("displayplacer", *before)
    cfg = tomllib.loads(windows.render())
    assert len(cfg["persistent-workspaces"]) == 10 and len(cfg["mode"]["main"]["binding"]) == 21
    project = root / "service"
    project.mkdir()
    (project / ".mise.toml").write_text(
        '[tasks.probe]\nrun = "echo started >> count && sleep 60"\n'
    )
    cfg = project / ".workspace.toml"
    cfg.write_text('[layouts.default]\ntasks=["probe"]\n')

    def call(action):
        subprocess.run(
            [sys.executable, "-B", repo / ".mise/v2/workspace.py"],
            env={
                **os.environ,
                "usage_action": action,
                "usage_apply": "true",
                "usage_task": "probe",
                "DOTS_CALLER": str(project),
                "MISE_TRUSTED_CONFIG_PATHS": str(project),
            },
            check=True,
        )

    for bad in ({"url": "https://example.invalid"}, {"tasks": ["-invalid"]}, {"apps": ["unknown"]}):
        try:
            workspace.plan({"layouts": {"default": bad}}, "default")
        except SystemExit:
            pass
        else:
            raise AssertionError("Invalid layout accepted")
    call("trust")
    try:
        call("start")
        call("start")
        for _ in range(50):
            if (project / "count").exists():
                break
            time.sleep(0.1)
        assert (project / "count").read_text() == "started\n"
    finally:
        call("stop")
    assert not list(workspace.root.glob("*.json"))
    print("Preference, display recovery, window rules and workspace checks passed")


def specialist(root):
    import contextlib
    import io

    import bar
    import production
    import theme
    import tools
    from common import home

    assert all(
        theme.contrast(theme.spec[n][key], theme.spec[n]["paper"]) >= 4.5
        for n in ("light", "dark")
        for key in ("ink", "accent", "add", "remove")
    )
    for n in ("light", "dark"):
        files = theme.bundle(n)
        assert json.loads(files["zed.json"])["theme"]
        tomllib.loads(files["yazi.toml"])
        subprocess.run(["/bin/zsh", "-fn"], input=files["fzf.zsh"], text=True, check=True)
    subprocess.run(["/bin/zsh", "-fn"], input=bar.render(bar.widgets), text=True, check=True)
    with contextlib.redirect_stdout(io.StringIO()):
        os.environ["usage_input"] = str(root / "Campaign")
        production.media("new")
        assert not (root / "Campaign").exists()
        production.apply = True
        production.media("new")
        (root / "Campaign/fonts.txt").unlink()
        assert not production.media("manifest")
        assert not production.media("archive-check")
        (root / "Campaign/05_Motion/motion.json").write_text("{}")
        assert production.media("archive-check")
        tools.apply = True
        private = home / ".config/zed/settings.json"
        private.parent.mkdir(parents=True, exist_ok=True)
        private.write_text('{"theme":"custom","auto_install_extensions":{"toml":false}}')
        tools.editors("extensions")
        config = json.loads(private.read_text())
        assert config["theme"] == "custom" and config["auto_install_extensions"] == dict(
            toml=False, lua=True
        )
        with patch.dict(os.environ, usage_profile="web,ai"):
            tools.editors("servers")
            assert set(
                json.loads((tools.state / "servers/settings.json").read_text())["languages"]
            ) == {"Python", "Rust", "TypeScript"}
            assert (tools.state / "servers/servers.lua").read_text().count("vim.lsp.enable") == 3
        with (
            patch.object(theme, "apply", True),
            patch.dict(os.environ, usage_action="use", usage_name="light", usage_app="zed"),
        ):
            theme.main()
            theme.main()
            assert len(list(theme.state.glob("zed-theme-*"))) == 1
            assert json.loads(private.read_text())["auto_install_extensions"]["toml"] is False
            for app in ("btop", "git", "fzf", "nvim", "yazi", "zellij", "ghostty"):
                with patch("os.execvp") as launch, patch("os.chdir"):
                    os.environ["usage_app"] = app
                    theme.main()
                    launch.assert_called_once()
        tools.editors("snippets")
        for app in ("zed", "nvim"):
            assert json.loads((home / ".config" / app / "snippets/python.json").read_text())[
                "Guard main"
            ]
    print("Theme, bar, archive tamper detection, extensions and snippet fixtures passed")
