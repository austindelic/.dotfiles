"""Exercise optional integrations with captured command boundaries in the fixture HOME."""

import contextlib
import io
import json
import os
import shlex
import subprocess
import tomllib
from unittest.mock import patch

import bar
import displays
import engineering
import macos
import palette
import setup
import windows
import workspace
from common import save


def desktop(root):
    with (
        patch.object(displays, "state", root),
        patch.object(displays, "apply", True),
        patch("shutil.which", return_value="fixture"),
        patch.object(displays, "run") as command,
    ):
        for name, width in zip(
            ("laptop", "desk", "presentation", "ultrawide"), (1440, 2560, 1920, 3440)
        ):
            spec = ["id:A res:1440x900 hz:60"]
            if name != "laptop":
                spec.append(f"id:B res:{width}x1080 hz:60")
            command.return_value = shlex.join(["displayplacer", *spec])
            with patch.dict(os.environ, usage_action="save", usage_name=name):
                displays.main()
                assert json.loads((root / "displays" / (name + ".json")).read_text()) == spec
                os.environ["usage_action"] = "use"
                command.reset_mock()
                displays.main()
                command.assert_called_once_with("displayplacer", "list")
        command.reset_mock()
        try:
            displays.use(spec[:1], spec, True)
        except SystemExit:
            pass
        else:
            raise AssertionError("Disconnected display accepted")
        command.assert_not_called()
        updated = [x.replace("hz:60", "hz:120") for x in spec]
        displays.use(spec, updated, False)
        command.assert_not_called()
        command.return_value = shlex.join(["displayplacer", *updated])
        displays.use(spec, updated, True)
        assert command.call_args_list[0].args == ("displayplacer", *updated)
    save(root / "macos-version", "previous")
    out = io.StringIO()
    with (
        patch.object(macos, "state", root),
        patch.object(macos, "change") as change,
        contextlib.redirect_stdout(out),
    ):
        macos.main()
        assert "Review drift" in out.getvalue() and change.called
    config = tomllib.loads(windows.render())
    keys = config["mode"]["main"]["binding"]
    for i, name in enumerate(windows.spaces):
        assert keys[f"ctrl-alt-{i}"] == "workspace " + name
        assert keys[f"ctrl-alt-shift-{i}"] == "move-node-to-workspace " + name
    assert config["mode"]["passthrough"]["binding"]["ctrl-alt-slash"] == "mode main"
    rules = config["on-window-detected"]
    assert "window-title-regex-substring" in rules[0]["if"]
    for name in windows.apps:
        actions = next(r["run"] for r in rules if "move-node-to-workspace " + name in r["run"])
        if name in ("Design", "Motion"):
            assert actions[0] == "layout floating"
            assert config["workspace-to-monitor-force-assignment"][name] == ["secondary", "main"]
    for items in [bar.widgets, ["workspace", "app", "health"], ["services"]]:
        script = 'sketchybar() { print -r -- "$@"; }\n' + bar.render(items)
        lines = subprocess.check_output(["/bin/zsh", "-efc", script], text=True).splitlines()
        assert [row.split()[2] for row in lines[1:]] == ["dots." + i for i in items]
    save(root / "checks.json", {"checks": [{"state": "fail"}, {"state": "pass"}]})
    with (
        patch.object(bar, "state", root),
        patch.object(bar, "apply", True),
        patch.object(
            bar, "run", side_effect=['{"a":{},"b":{}}', "/usr/bin/ffmpeg\n/usr/bin/aerender"]
        ),
        patch("shutil.which", return_value=None),
        patch.dict(os.environ, usage_action="updates"),
    ):
        bar.main()
        os.environ["usage_action"] = "refresh"
        bar.main()
        for item, count in dict(health=1, renders=2, updates=2, services=0).items():
            assert (root / "bar" / item).read_text().startswith(str(count) + " ")


def layouts(root):
    project = root / "layouts"
    for mode, layout in [("edit", "default"), ("watch", "compact"), ("media", "strider")]:
        save(
            project / ".workspace.toml",
            f'[layouts.{mode}]\nmode="{mode}"\nterminal=true\narrange=true\n',
        )
        with (
            patch.object(workspace, "caller", project),
            patch.object(workspace, "apply", True),
            patch.dict(os.environ, usage_layout=mode, usage_action="trust"),
            patch.object(workspace, "run") as run,
            patch("shutil.which", return_value="fixture"),
            patch("subprocess.run") as launch,
        ):
            workspace.main()
            os.environ["usage_action"] = "start"
            launch.return_value.stdout = ""
            workspace.main()
            run.assert_called_with("aerospace", "workspace", "Code")
            cmd = launch.call_args.args[0]
            assert cmd[1:3] == ["--new-session-with-layout", layout]
            launch.return_value.stdout = cmd[-1] + "\n"
            workspace.main()
            assert launch.call_args.args[0] == ["zellij", "attach", cmd[-1]]


def acceptance(root):
    with contextlib.redirect_stdout(io.StringIO()):
        desktop(root)
        layouts(root)
        a, b = root / "one.toml", root / "two.toml"
        save(a, 'profile="minimal"')
        save(b, 'profile="developer"\n[preferences]\nprivate="never shown"')
        out = io.StringIO()
        with (
            patch.dict(
                os.environ,
                DOTS_MACHINE="1",
                usage_action="diff",
                usage_first=str(a),
                usage_second=str(b),
            ),
            contextlib.redirect_stdout(out),
        ):
            setup.main()
        assert "brew:docker" in out.getvalue() and "never shown" not in out.getvalue()
        assert engineering.board({"vendor_id": "0x2341 (Arduino)"})[-1] == "Arduino"
        project = root / "example.kicad_pro"
        save(project, {})
        for suffix in (".kicad_pcb", ".kicad_sch"):
            project.with_suffix(suffix).touch()
        save(root / "sym-lib-table", '(lib (uri "$' + '{KIPRJMOD}/parts.kicad_sym"))')
        assert engineering.check_project(project)
        (root / "parts.kicad_sym").touch()
        assert not engineering.check_project(project)
        for source, row in [
            ("containers", "fixture-api Up"),
            ("services", "fixture-db started"),
            ("review", "42 fixture-review"),
        ]:
            with (
                patch.object(palette, "run", return_value="other\n" + row),
                patch("sys.stdin.isatty", return_value=True),
                patch.dict(os.environ, FZF_DEFAULT_OPTS="--filter=fixture"),
            ):
                assert palette.choose(palette.listing(source)) == row
        with (
            patch.dict(
                os.environ, usage_action="services", usage_operation="restart", usage_service="db"
            ),
            patch.object(palette, "run", return_value='[{"name":"db"}]') as brew,
        ):
            palette.main()
            brew.assert_called_once_with("brew", "services", "list", "--json")
            with patch.object(palette, "apply", True):
                palette.main()
                assert brew.call_args.args == ("brew", "services", "restart", "db")
        fixture = root / "shortcuts"
        save(fixture / "ghostty/config", "keybind = ctrl+alt+1=new_tab")
        save(fixture / "zed/keymap.json", {"ctrl-alt-2": "task::Spawn"})
        save(
            fixture / "karabiner/karabiner.json",
            {
                "profiles": [
                    {
                        "selected": True,
                        "complex_modifications": {
                            "rules": [
                                {
                                    "description": "fixture",
                                    "manipulators": [
                                        {
                                            "from": {
                                                "key_code": "3",
                                                "modifiers": {
                                                    "mandatory": ["left_control", "right_option"]
                                                },
                                            }
                                        }
                                    ],
                                }
                            ]
                        },
                    }
                ]
            },
        )
        out = io.StringIO()
        with patch.object(windows, "repo", fixture), contextlib.redirect_stdout(out):
            windows.check()
        assert out.getvalue().count("Conflict") == 3
    print("Machine, display, upgrade, window, bar, picker and engineering fixtures passed")
