"""On-demand local helpers. Treat search results as data, never shell text."""

import base64
import http.client
import json
import os
import re
import socket
import subprocess
import sys
import time
from pathlib import Path

action, *args = sys.argv[1:]
if action == "timeout":
    import signal

    with subprocess.Popen(args[1:], start_new_session=True) as proc:
        try:
            code = proc.wait(timeout=int(args[0]))
            sys.exit(code if code >= 0 else 128 - code)
        except (subprocess.TimeoutExpired, KeyboardInterrupt) as err:
            os.killpg(proc.pid, signal.SIGTERM)
            try:
                proc.wait(timeout=2)
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid, signal.SIGKILL)
            sys.exit(130 if isinstance(err, KeyboardInterrupt) else 124)
elif action == "matches":
    scope, query = args
    if not query:
        sys.exit()
    options = {
        "all": [],
        "tests": ["-g", "*test*", "-g", "*spec*", "-g", "**/tests/**"],
        "src": ["-g", "**/src/**", "-g", "**/lib/**"],
        "changed": [],
    }
    paths = ["."]
    if scope == "changed":
        raw = subprocess.check_output(
            [
                "git",
                "diff",
                "--relative",
                "--name-only",
                "--diff-filter=ACMRT",
                "-z",
                "HEAD",
                "--",
                ".",
            ]
        )
        paths = [os.fsdecode(p) for p in raw.split(b"\0") if p]
        if not paths:
            sys.exit()
    with subprocess.Popen(
        ["rg", "--smart-case", "--json", *options[scope], "--", query, *paths],
        stdout=subprocess.PIPE,
    ) as proc:
        for line in proc.stdout:
            obj = json.loads(line)
            if obj["type"] != "match":
                continue
            row = obj["data"]
            path = row["path"]
            identity = path.get("bytes") or base64.b64encode(os.fsencode(path["text"])).decode()
            label = path.get("text", "[binary path]") + " " + row["lines"].get("text", "").strip()
            print(
                identity,
                row["line_number"],
                "".join(c if c.isprintable() else " " for c in label[:400]),
                sep="\t",
                flush=True,
            )
        if proc.wait() > 1:
            sys.exit(proc.returncode)
elif action in ("preview", "open"):
    key, line = args
    path = os.fsdecode(base64.b64decode(key, validate=True))
    if not line.isdecimal() or not Path(path).is_file():
        sys.exit(2)
    if action == "preview":
        os.execlp("bat", "bat", "--color=always", "-n", "--highlight-line", line, "--", path)
    sys.stdout.buffer.write(os.fsencode(os.getcwd() + "/" + path + ":" + line) + b"\0")
elif action == "wait":
    port = int(args[0])
    limit = int(args[1]) if len(args) > 1 else 30
    if not 0 < port < 65536 or not 0 < limit <= 600 or len(args) > 3:
        sys.exit(2)
    start = time.monotonic()
    while time.monotonic() - start < limit:
        timeout = min(0.5, limit - (time.monotonic() - start))
        try:
            if len(args) == 3:
                if not re.fullmatch("/[^\\s]*", args[2]):
                    sys.exit(2)
                client = http.client.HTTPConnection("127.0.0.1", port, timeout=timeout)
                try:
                    client.request("GET", args[2])
                    if not 200 <= client.getresponse().status < 300:
                        raise OSError
                finally:
                    client.close()
            else:
                socket.create_connection(("127.0.0.1", port), timeout).close()
            print("Ready after %.2fs" % (time.monotonic() - start))
            sys.exit()
        except (OSError, http.client.HTTPException):
            time.sleep(0.1)
    sys.exit("Local service timed out")
elif action == "scratch":
    import tempfile

    root = Path.home() / ".local/state/dots/scratch"
    if args == ["list"]:
        for p in root.glob("*/.scratch"):
            if not p.is_symlink() and not p.parent.is_symlink():
                print(p.parent, "review" if time.time() - p.stat().st_mtime > 604800 else "recent")
    elif args == ["keep"]:
        if Path.cwd().parent != root.resolve():
            sys.exit(2)
        Path(".scratch").unlink()
    else:
        name = args[0] if args else "scratch"
        if not re.fullmatch("[A-Za-z0-9_-]{1,40}", name):
            sys.exit(2)
        root.mkdir(parents=True, exist_ok=True, mode=0o700)
        path = Path(tempfile.mkdtemp(prefix=name + "-", dir=root))
        (path / ".scratch").touch()
        print(path)
