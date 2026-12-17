"""Optional development board and local KiCad checks. No device writes."""

import json
import os
import re
import shutil
import subprocess
from pathlib import Path


def board(item):
    label = item.get("_name", "USB")
    vid = item.get("vendor_id", "").split(" ")[0].lower()
    pid = item.get("product_id", "").lower()
    families = {
        "0x2341": "Arduino",
        "0x2e8a": "Raspberry Pi",
        "0x303a": "Espressif",
        "0x0d28": "DAPLink",
        "0x1366": "SEGGER",
    }
    return label, vid, pid, families.get(vid, "unclassified")


def check_project(project):
    data = json.loads(project.read_text())
    missing = []
    for ext in (".kicad_pcb", ".kicad_sch"):
        if not project.with_suffix(ext).is_file():
            missing.append(ext)
    for name in ("sym-lib-table", "fp-lib-table"):
        path = project.parent / name
        if not path.is_file():
            continue
        for uri in re.findall(r'\(uri\s+"([^"]+)"', path.read_text()):
            uri = uri.replace("$" + "{KIPRJMOD}", str(project.parent))
            value = Path(os.path.expandvars(uri))
            if "$" in str(value) or not (project.parent / value).exists():
                missing.append(name + " unresolved library")
    for kind in ("pinned_footprint_libs", "pinned_symbol_libs"):
        print(kind, len(data.get("libraries", {}).get(kind, [])))
    print("Missing project dependencies", missing)
    return int(bool(missing))


def compatibility():
    probes = {
        "Xcode": ["xcodebuild", "-version"],
        "iOS simulator": ["xcrun", "--sdk", "iphonesimulator", "--show-sdk-version"],
        "Java": ["java", "-version"],
        "ADB": ["adb", "version"],
        "KiCad": ["kicad-cli", "version"],
        "HDL": ["iverilog", "-V"],
        "Rust": ["rustc", "--version"],
        "Cargo": ["cargo", "--version"],
    }
    versions = {}
    if not shutil.which("iverilog") and shutil.which("verilator"):
        probes["HDL"] = ["verilator", "--version"]
    for key, cmd in probes.items():
        if not shutil.which(cmd[0]):
            continue
        try:
            lines = subprocess.check_output(
                cmd, stderr=subprocess.STDOUT, text=True, timeout=15
            ).splitlines()
            if lines:
                versions[key] = lines[0]
        except subprocess.SubprocessError:
            pass
    for name in probes:
        print(name, versions.get(name, "unavailable"))
    for group, keys in [
        ("mobile Apple", ["Xcode", "iOS simulator"]),
        ("Android", ["Java", "ADB"]),
        ("hardware", ["KiCad", "HDL"]),
        ("Rust", ["Rust", "Cargo"]),
    ]:
        ok = all(k in versions for k in keys)
        if group == "Rust" and ok:
            ok = versions["Rust"].split()[1] == versions["Cargo"].split()[1]
        print(group, "probe passed" if ok else "check toolchain")
