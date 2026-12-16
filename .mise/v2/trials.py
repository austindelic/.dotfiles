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
