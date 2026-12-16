"""Exercise the real macOS defaults binary only against temporary plist paths."""

import subprocess
import sys
import tempfile
from pathlib import Path

script = Path(__file__).with_name("finder.py").resolve()
with tempfile.TemporaryDirectory(prefix="preferences ") as home:
    root = Path(home).resolve()
    before = root / "before"
    extra = root / "extra"
    (root / "mise").mkdir()
    (root / "mise/config.finder.toml").write_text(f"""[bootstrap.settings.macos.defaults."{before}"]
Enabled = true
Missing = true
[bootstrap.settings.macos.defaults."{extra}"]
Visible = true
""")

    def pref(*args):
        return subprocess.run(
            ["/usr/bin/defaults", *args], capture_output=True, text=True, timeout=10
        )

    def run(apply=False, undo=False):
        subprocess.run(
            [sys.executable, script],
            cwd=root,
            env={
                "HOME": str(root),
                "PATH": "/usr/bin:/bin",
                "usage_apply": str(apply).lower(),
                "usage_undo": str(undo).lower(),
            },
            check=True,
        )

    pref("write", before, "Enabled", "-bool", "false").check_returncode()
    pref("write", extra, "Visible", "-bool", "true").check_returncode()
    run()
    assert pref("read", before, "Enabled").stdout.strip() == "0"
    run(True)
    assert pref("read", before, "Enabled").stdout.strip() == "1"
    assert pref("read", before, "Missing").stdout.strip() == "1"
    run(False, True)
    assert pref("read", before, "Missing").returncode == 0
    run(True, True)
    assert pref("read", before, "Enabled").stdout.strip() == "0"
    assert pref("read", before, "Missing").returncode != 0
    assert pref("read", extra, "Visible").stdout.strip() == "1"
    print("Restored disabled, enabled and absent preferences")
