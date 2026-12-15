"""Read provider catalogues without starting a conversation."""
import json
import signal
import subprocess
import sys


def catalogue(command, requests, ready):
    with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          text=True) as process:
        try:
            for request in requests:
                print(json.dumps(request), file=process.stdin, flush=True)
                for line in process.stdout:
                    response = json.loads(line)
                    if ready(response, request):
                        break
                else:
                    raise SystemExit(f"{command[0]} exited before listing skills")
            return response
        finally:
            process.terminate()
            try:
                process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                process.kill()


def timeout(*_):
    raise SystemExit("Timed out reading skill catalogues")


signal.signal(signal.SIGALRM, timeout)
signal.alarm(45)
codex = catalogue(
    ["codex", "app-server"],
    [{"id": 0, "method": "initialize", "params": {"clientInfo": {"name": "dots", "version": "1"}}},
     {"id": 1, "method": "skills/list", "params": {"forceReload": True}}],
    lambda response, request: response.get("id") == request["id"],
)
claude = catalogue(
    ["claude", "-p", "--input-format", "stream-json", "--output-format", "stream-json",
     "--verbose", "--no-session-persistence", "--strict-mcp-config", "--setting-sources", "user"],
    [{"type": "control_request", "request_id": "1", "request": {"subtype": "initialize"}}],
    lambda response, _: response.get("type") == "control_response",
)
failed = False
for provider, entries in [
    ("Codex", [s for row in codex["result"]["data"] for s in row["skills"] if s["enabled"]]),
    ("Claude", claude["response"]["response"]["commands"]),
]:
    missing = set(sys.argv[1:]) - {entry["name"] for entry in entries}
    if missing:
        print(provider, "missing", ", ".join(sorted(missing)))
        failed = True
    else:
        print(provider, "discovered all shared skills")
sys.exit(failed)
