"""Run one allowlisted task per layout with a private process record."""

import fcntl
import hashlib
import http.client
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time
import tomllib
from urllib.parse import urlsplit

from common import apply, arg, caller, run, save, state

root = state / "workspaces"


def key(path):
    return hashlib.sha256(str(path).encode()).hexdigest()[:16]


def plan(data, layout):
    item = data["layouts"][layout]
    if item.get("mode", "edit") not in ("edit", "watch", "media"):
        sys.exit("Unknown layout mode")
    for task in item.get("tasks", []):
        if not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9:_-]*", task):
            sys.exit("Invalid task")
    for app in item.get("apps", []):
        if app not in ("Zed", "Ghostty", "Figma", "KiCad", "Safari"):
            sys.exit("Unsupported app")
    if "health" in item and (
        "url" not in item
        or not re.fullmatch(r"/[A-Za-z0-9_.~/-]*", item["health"])
        or item["health"].startswith("//")
    ):
        sys.exit("Expected local health path and preview URL")
    if "url" in item:
        url = urlsplit(item["url"])
        if (
            url.scheme != "http"
            or url.hostname not in ("127.0.0.1", "localhost")
            or url.username is not None
            or not url.port
        ):
            sys.exit("Only explicit loopback HTTP ports are allowed")
    return item


def running(pid):
    try:
        return run("ps", "-p", str(pid), "-o", "lstart=,pgid=")
    except subprocess.CalledProcessError:
        return None


def main():
    action = arg("action", "plan")
    layout = arg("layout", "default")
    task = arg("task")
    prefix = key(caller)
    trust = root / (prefix + ".trust")
    record = root / (prefix + "-" + key(layout) + ".json")
    if apply:
        root.mkdir(parents=True, exist_ok=True)
        lock = (root / (prefix + ".lock")).open("a")
        fcntl.flock(lock, fcntl.LOCK_EX)
    saved = json.loads(record.read_text()) if record.exists() else {}
    active = bool(saved and running(saved["pid"]) == saved["identity"])
    if action in ("status", "stop"):
        print(layout, saved.get("task", ""), "running" if active else "inactive")
        if action == "stop" and apply and active:
            if os.getpgid(saved["pid"]) != saved["pid"]:
                sys.exit("Process group changed")
            os.killpg(saved["pid"], signal.SIGTERM)
            for _ in range(50):
                if running(saved["pid"]) != saved["identity"]:
                    break
                time.sleep(0.1)
            else:
                sys.exit("Still running after TERM. No escalation.")
            record.unlink()
        return
    path = caller / ".workspace.toml"
    if path.is_symlink() or not path.is_file():
        sys.exit("Expected local .workspace.toml")
    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    data = tomllib.loads(raw.decode())
    if action == "trust":
        for name in data["layouts"]:
            print(name, plan(data, name))
        if apply:
            save(trust, digest)
        return
    if action not in ("plan", "start") or layout not in data["layouts"]:
        sys.exit("Unknown action or layout")
    item = plan(data, layout)
    if task and task not in item.get("tasks", []):
        sys.exit("Select a declared task")
    session = (
        re.sub("[^A-Za-z0-9_-]", "-", caller.name)[:24]
        + "-"
        + hashlib.sha256(str(caller).encode()).hexdigest()[:10]
    )
    if layout != "default":
        session += "-" + key(layout)[:6]
    print(session, layout, item, "selected", task or "none", flush=True)
    if action != "start" or not apply:
        return
    if not trust.exists() or trust.read_text() != digest:
        sys.exit("Review dots workspace trust and explicitly approve with --apply")
    if task and active and saved["task"] != task:
        sys.exit("Stop the current task first")
    if task and not active:
        catalog = json.loads(run("mise", "tasks", "ls", "--no-global", "--json", cwd=caller))
        if task not in [t["name"] for t in catalog]:
            sys.exit("Missing trusted mise task")
        with record.with_suffix(".log").open("ab") as log:
            p = subprocess.Popen(
                ["mise", "run", task],
                cwd=caller,
                start_new_session=True,
                stdin=subprocess.DEVNULL,
                stdout=log,
                stderr=log,
            )
        identity = running(p.pid)
        if not identity:
            sys.exit("Service exited during launch")
        save(record, dict(pid=p.pid, identity=identity, task=task, session=session))
    # Allow stop and reconnect while the frontend is attached.
    lock.close()
    for app in item.get("apps", []):
        if app == "Zed":
            run("zed", caller)
        else:
            run("open", "-a", app)
    if item.get("url"):
        url = urlsplit(item["url"])
        for _ in range(60):
            conn = http.client.HTTPConnection("127.0.0.1", url.port, timeout=0.5)
            try:
                conn.request("GET", item.get("health", url.path or "/"))
                if 200 <= conn.getresponse().status < 300:
                    break
            except (OSError, http.client.HTTPException):
                pass
            finally:
                conn.close()
            time.sleep(0.25)
        else:
            sys.exit("Service not ready. Inspect workspace status.")
        run("open", item["url"])
    if item.get("arrange") and shutil.which("aerospace"):
        run("aerospace", "workspace", "Code")
    if item.get("terminal"):
        if os.getenv("ZELLIJ"):
            sys.exit("Attach from outside the current Zellij session")
        modes = {"edit": "default", "watch": "compact", "media": "strider"}
        if (
            session
            in subprocess.run(
                ["zellij", "list-sessions", "-ns"], capture_output=True, text=True
            ).stdout.splitlines()
        ):
            cmd = ["zellij", "attach", session]
        else:
            cmd = [
                "zellij",
                "--new-session-with-layout",
                modes[item.get("mode", "edit")],
                "options",
                "--session-name",
                session,
            ]
        subprocess.run(cmd, cwd=caller, check=True)


if __name__ == "__main__":
    main()
