import json
import shlex
import shutil
import subprocess
import sys

from common import apply, arg, run, save, state


def current():
    lines = run("displayplacer", "list").splitlines()
    return shlex.split(next(line for line in reversed(lines) if line.startswith("displayplacer ")))[
        1:
    ]


def ids(spec):
    if not spec or not all(
        isinstance(x, str) and x.startswith("id:") and "enabled:false" not in x for x in spec
    ):
        sys.exit("Unsupported arrangement")
    return sorted(x.split()[0] for x in spec)


def use(before, after, write):
    if ids(before) != ids(after):
        sys.exit("Display set changed. Reconnect or recapture.")
    if sorted(before) == sorted(after):
        print("Already active")
        return
    print("Current", before, "Proposed", after)
    if write:
        try:
            run("displayplacer", *after)
            if sorted(current()) != sorted(after):
                raise RuntimeError("Display verification failed")
        except (RuntimeError, subprocess.SubprocessError, StopIteration):
            run("displayplacer", *before)
            raise


def main():
    action, name = arg("action", "list"), arg("name")
    root = state / "displays"
    if action == "list":
        print("Saved:", *[p.stem for p in root.glob("*.json")])
        screens = json.loads(run("system_profiler", "SPDisplaysDataType", "-json"))
        for gpu in screens["SPDisplaysDataType"]:
            for monitor in gpu.get("spdisplays_ndrvs", []):
                print(
                    monitor.get("_name"),
                    monitor.get("_spdisplays_resolution"),
                    monitor.get("spdisplays_connection_type", ""),
                )
        return
    if name not in ("laptop", "desk", "presentation", "ultrawide"):
        sys.exit("Select a named arrangement")
    if not shutil.which("displayplacer"):
        sys.exit("Optional displayplacer required for capture and switching")
    spec = current()
    ids(spec)
    path = root / (name + ".json")
    if action == "save":
        print(path, spec)
        if apply:
            save(path, spec)
    elif action == "use" and path.is_file():
        use(spec, json.loads(path.read_text()), apply)
    else:
        sys.exit("Capture the arrangement first")


if __name__ == "__main__":
    main()
