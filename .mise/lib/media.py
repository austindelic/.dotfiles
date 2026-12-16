"""Local delivery checks. Store generated products by input and recipe digest."""

import hashlib
import json
import math
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path


def run(*cmd, timeout=120):
    return subprocess.run(
        cmd, stdout=subprocess.PIPE, check=True, text=True, timeout=timeout
    ).stdout.strip()


def sha(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def probe(p):
    fields = "format=duration,format_name:stream=codec_type,codec_name,width,height,avg_frame_rate,r_frame_rate,pix_fmt,color_space,color_transfer,color_primaries,channels,channel_layout,sample_rate"
    return json.loads(run("ffprobe", "-v", "error", "-show_entries", fields, "-of", "json", p))


def providers():
    seen = set()
    passed = False
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp) / "test.mp4"
        for path in os.get_exec_path():
            exe = Path(path) / "ffmpeg"
            if not exe.is_file() or exe.resolve() in seen:
                continue
            seen.add(exe.resolve())
            try:
                version = run(exe, "-version").splitlines()[0]
                encoders = run(exe, "-hide_banner", "-encoders")
                filters = run(exe, "-hide_banner", "-filters")
                print(exe, version, "drawtext" in filters, "drawtext")
                for codec in ("libx264", "h264_videotoolbox", "mpeg4"):
                    if codec not in encoders:
                        continue
                    start = time.monotonic()
                    try:
                        run(
                            exe,
                            "-v",
                            "error",
                            "-y",
                            "-f",
                            "lavfi",
                            "-i",
                            "testsrc2=size=320x180:rate=24:duration=1",
                            "-c:v",
                            codec,
                            "-threads",
                            "2",
                            target,
                            timeout=60,
                        )
                        run(
                            exe,
                            "-v",
                            "error",
                            "-xerror",
                            "-i",
                            target,
                            "-f",
                            "null",
                            "-",
                            timeout=60,
                        )
                        print(
                            codec,
                            round(time.monotonic() - start, 2),
                            "seconds",
                            target.stat().st_size,
                            "bytes",
                        )
                        passed = True
                    except subprocess.SubprocessError:
                        print(codec, "unavailable")
            except subprocess.SubprocessError:
                print("Provider failed", exe)
    return int(not passed)


def main():
    action = os.environ["usage_action"]
    if action == "providers":
        return providers()
    if not os.getenv("usage_input"):
        sys.exit("Supply a file")
    p = (
        Path(os.getenv("DOTS_CALLER") or os.getenv("MISE_ORIGINAL_CWD") or ".")
        / os.environ["usage_input"]
    ).resolve(strict=True)
    if not p.is_file():
        sys.exit("Supply a regular file")
    if action == "csv":
        # No raw values, sample rows or user-defined SQL.
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "input.csv"
            src.symlink_to(p)
            sql = f"""select Delimiter from sniff_csv('{src}');
                select count(*) as rows from read_csv_auto('{src}');
                select column_name,column_type,null_percentage from (summarize from read_csv_auto('{src}'));"""
            print(run("duckdb", "-init", "/dev/null", ":memory:", "-c", sql))
        return
    if action == "fonts":
        failed = False
        for font in p.read_text().splitlines():
            if not font or font.startswith("#"):
                continue
            actual = run(
                "fc-match", "-f", "%{family[0]}:%{style[0]}", "--", font.replace(":", ":style=", 1)
            )
            ok = actual.lower() == font.lower()
            print(font, "ok" if ok else "missing")
            failed |= not ok
        return int(failed)
    preset = os.getenv("usage_preset", "landscape")
    if action in ("inspect", "check", "sheet"):
        info = probe(p)
        if action == "inspect":
            print(json.dumps(info, indent=2))
            return
        video = next((s for s in info["streams"] if s["codec_type"] == "video"), None)
        if not video:
            sys.exit("No video stream")
        if action == "check":
            rules = {
                "landscape": {
                    "width": 1920,
                    "height": 1080,
                    "codec_name": "h264",
                    "pix_fmt": "yuv420p",
                },
                "vertical": {
                    "width": 1080,
                    "height": 1920,
                    "codec_name": "h264",
                    "pix_fmt": "yuv420p",
                },
                "archive": {"codec_name": "prores"},
            }
            if preset not in rules:
                sys.exit("Unknown preset")
            errors = [k for k, v in rules[preset].items() if video.get(k) != v]
            print(preset, "mismatches", errors)
            return int(bool(errors))
    elif action != "ocr":
        sys.exit("Unknown media action")
    os.umask(0o077)
    tool = "ffmpeg" if action == "sheet" else "tesseract"
    recipe = {
        "input": sha(p),
        "action": action,
        "version": run(tool, "-version" if action == "sheet" else "--version").splitlines()[0],
        "recipe": sha(Path(__file__)),
        "preset": preset,
    }
    if action == "sheet":
        capabilities = run("ffmpeg", "-hide_banner", "-filters")
        if "drawtext" not in capabilities:
            sys.exit("Use the mise FFmpeg build with drawtext")
        font = Path(run("fc-match", "-f", "%{file}", "monospace"))
        recipe["font"] = sha(font)
    elif p.suffix.lower() == ".pdf":
        recipe["rasterizer"] = run("magick", "-version").splitlines()[0]
    root = Path.home() / ".local/state/dots/products"
    target = root / (action + "-" + hashlib.sha256(json.dumps(recipe).encode()).hexdigest()[:24])
    name = "contact.jpg" if action == "sheet" else "result.txt"
    print(target / name)
    if target.exists():
        receipt = json.loads((target / "receipt.json").read_text())
        if receipt != {**recipe, "output": sha(target / name)}:
            sys.exit("Stored product differs. Inspect before rebuilding.")
        print("Verified cached result")
        return
    if os.getenv("usage_apply") != "true":
        return
    root.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=root) as temp:
        stage = Path(temp) / "publish"
        stage.mkdir()
        if action == "sheet":
            seconds = float(info["format"]["duration"])
            if not math.isfinite(seconds) or seconds <= 0:
                sys.exit("Invalid duration")
            filters = (
                f"fps=12/{seconds},scale=320:-2,"
                r"drawtext=font=monospace:text='%{pts\:hms}':fontsize=14:fontcolor=white:box=1:boxcolor=black@0.65:x=6:y=h-th-6,tile=4x3"
            )
            run(
                "ffmpeg",
                "-nostdin",
                "-v",
                "error",
                "-i",
                p,
                "-vf",
                filters,
                "-frames:v",
                "1",
                stage / name,
            )
        else:
            source = p
            if p.suffix.lower() == ".pdf":
                source = Path(temp) / "pages.tif"
                run(
                    "magick",
                    "-density",
                    "200",
                    p,
                    "-background",
                    "white",
                    "-alpha",
                    "remove",
                    source,
                )
            run("tesseract", source, stage / "result", "--psm", "1")
        if sha(p) != recipe["input"] or not (stage / name).stat().st_size:
            sys.exit("Input changed or empty output")
        (stage / "receipt.json").write_text(json.dumps({**recipe, "output": sha(stage / name)}))
        stage.rename(target)


if __name__ == "__main__":
    sys.exit(main())
