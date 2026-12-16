"""Build a private production inventory without following project links."""

import json
import os
import shutil
import subprocess
import sys
from fractions import Fraction
from pathlib import Path

from common import apply, arg, caller, repo, run, save

sys.path.insert(0, str(repo / ".mise/lib"))
from media import probe, sha

folders = [
    "01_Brief",
    "02_References",
    "03_Assets",
    "04_Design",
    "05_Motion",
    "06_Audio",
    "07_Renders",
    "08_Delivery",
    "09_Archive",
]


def media(action):
    if not arg("input"):
        sys.exit("Supply a project or delivery directory")
    root = caller / arg("input")
    if action == "new":
        if root.exists() or root.is_symlink():
            sys.exit("Choose a new project directory")
        print(root, *folders, "fonts.txt", "motion.json", sep="\n")
        if apply:
            root.mkdir()
            for folder in folders:
                (root / folder).mkdir()
            save(root / "fonts.txt", "# Family:Style\n")
            save(
                root / "05_Motion/motion.json",
                dict(width=1920, height=1080, fps=30, shots=[], renders="../07_Renders"),
            )
        return
    if not root.is_dir() or root.is_symlink():
        sys.exit("Supply a real directory")
    target = root / "delivery-manifest.json"
    files = []
    issues = []
    formats = set()
    for f in sorted(root.rglob("*")):
        if f.is_symlink():
            issues.append("Linked input " + str(f.relative_to(root)))
            continue
        if not f.is_file() or f == target or f.name == ".DS_Store":
            continue
        row = {"file": str(f.relative_to(root)), "bytes": f.stat().st_size}
        if not row["bytes"]:
            issues.append("Empty " + row["file"])
        if action in ("manifest", "archive-check"):
            row["sha256"] = sha(f)
        if f.suffix.lower() in (".mp4", ".mov", ".mkv", ".webm", ".m4v", ".avi"):
            try:
                info = probe(f)
                stream = next(x for x in info["streams"] if x["codec_type"] == "video")
                fmt = (stream["width"], stream["height"], Fraction(stream["avg_frame_rate"]))
                formats.add(fmt)
                row["video"] = stream
                if action == "validate":
                    cmd = [sys.executable, repo / ".mise/lib/media.py"]
                    if subprocess.run(
                        cmd, env={**os.environ, "usage_action": "check", "usage_input": str(f)}
                    ).returncode:
                        issues.append("Failed preset " + row["file"])
            except (
                subprocess.SubprocessError,
                StopIteration,
                KeyError,
                ValueError,
                ZeroDivisionError,
            ):
                issues.append("Unreadable video " + row["file"])
        files.append(row)
    if action == "validate" and not formats:
        issues.append("No video to validate")
    if len(formats) > 1:
        issues.append("Mixed frame rates or dimensions")
    if not files:
        issues.append("No files")
    if action == "archive-check":
        if not target.is_file() or target.is_symlink() or json.loads(target.read_text()) != files:
            issues.append("Missing or stale manifest")
        if (root / "fonts.txt").is_file() and not (root / "fonts.txt").is_symlink():
            if subprocess.run(
                [sys.executable, repo / ".mise/lib/media.py"],
                env={**os.environ, "usage_action": "fonts", "usage_input": str(root / "fonts.txt")},
            ).returncode:
                issues.append("Font requirements failed")
    print(json.dumps(dict(files=files, issues=issues), indent=2))
    if action == "manifest" and apply and not issues:
        if target.exists() and json.loads(target.read_text()) != files:
            sys.exit("Move the previous manifest before replacing it")
        save(target, files)
    return int(bool(issues))


def lab(mode):
    if mode in ("status", "hardware"):
        print("macOS", run("sw_vers", "-productVersion"), run("uname", "-m"))
        for tool in (
            "kicad-cli",
            "iverilog",
            "vvp",
            "ngspice",
            "probe-rs",
            "verilator",
            "xcodebuild",
            "adb",
            "sdkmanager",
            "java",
        ):
            print(tool, shutil.which(tool) or "optional, unavailable on PATH")
        return
    if mode == "devices":
        for port in sorted(Path("/dev").glob("cu.*")):
            print(port)

        def visit(items):
            for item in items:
                if "vendor_id" in item:
                    print(
                        item.get("_name", "USB"),
                        item["vendor_id"].split()[0],
                        item.get("product_id", ""),
                    )
                visit(item.get("_items", []))

        visit(json.loads(run("system_profiler", "SPUSBDataType", "-json")).get("SPUSBDataType", []))
        return
    project = caller / arg("file")
    if project.suffix != ".kicad_pro" or not project.is_file():
        sys.exit("Supply a KiCad project")
    json.loads(project.read_text())
    missing = []
    for ext in (".kicad_pcb", ".kicad_sch"):
        if not project.with_suffix(ext).is_file():
            missing.append(ext)
    print("Missing project sources", missing)
    return int(bool(missing))


if __name__ == "__main__":
    sys.exit(lab(arg("check")) if arg("check") else media(arg("action")))
