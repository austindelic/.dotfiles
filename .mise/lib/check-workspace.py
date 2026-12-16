"""Launch an isolated Zellij PTY and validate the actual layout without opening an editor."""

import fcntl
import os
import pty
import select
import struct
import subprocess
import tempfile
import termios
import time
from pathlib import Path

with tempfile.TemporaryDirectory(dir="/tmp", prefix="dots-") as temp:
    root = Path(temp).resolve()
    project = root / "project dir"
    project.mkdir()
    (project / ".mise.toml").write_text(
        '[tasks.probe]\nrun = "echo started >> service-started && sleep 90"\n'
    )
    config = root / ".config/zellij"
    config.mkdir(parents=True)
    (config / "config.kdl").write_bytes(
        Path("zellij/config.kdl").read_bytes()
        + b"\nsession_serialization true\nserialization_interval 1\n"
    )
    env = dict(
        HOME=str(root),
        USER=os.environ["USER"],
        PATH=os.environ["PATH"],
        TERM="xterm-256color",
        SHELL="/bin/sh",
        ZDOTDIR=str(Path("zsh/config").resolve()),
        MISE_AUTO_INSTALL="0",
        MISE_OFFLINE="1",
        MISE_TRUSTED_CONFIG_PATHS=str(project),
        ZELLIJ_SOCKET_DIR=str(root / "sockets"),
    )
    preview = subprocess.check_output(
        [
            "/bin/zsh",
            "-fc",
            'fpath=("$ZDOTDIR/.zfunctions" $fpath); autoload workspace; workspace --preview "$1" probe',
            "zsh",
            project,
        ],
        env=env,
        text=True,
    )
    name, layout = preview.split(" (edit) ", 1)
    for resume in (False, True):
        launch = 'workspace --resume "$1"' if resume else 'workspace "$1" probe'
        pid, fd = pty.fork()
        if not pid:
            os.chdir(root)
            fcntl.ioctl(0, termios.TIOCSWINSZ, struct.pack("HHHH", 32, 110, 0, 0))
            os.execve(
                "/bin/zsh",
                [
                    "zsh",
                    "-fc",
                    'fpath=("$ZDOTDIR/.zfunctions" $fpath); autoload workspace; zed() { [[ $1 == "$PWD" ]] }; '
                    + launch,
                    "zsh",
                    str(project),
                ],
                env,
            )
        try:
            end = time.monotonic() + 30
            while time.monotonic() < end:
                if select.select([fd], [], [], 0.25)[0] and not os.read(fd, 65536):
                    raise SystemExit("Zellij closed early")
                result = subprocess.run(
                    ["zellij", "-s", name, "action", "dump-layout"],
                    env=env,
                    capture_output=True,
                    timeout=8,
                    text=True,
                )
                if (
                    result.returncode == 0
                    and "project dir" in result.stdout
                    and result.stdout.count("pane") >= 2
                    and (project / "service-started").exists()
                ):
                    time.sleep(2.5)
                    assert "mise" in result.stdout, "Expected a task pane"
                    assert (project / "service-started").read_text().splitlines() == ["started"], (
                        "Service relaunched on resume"
                    )
                    print(
                        "Restored without rerunning the task"
                        if resume
                        else "Zellij opened the requested project panes"
                    )
                    break
            else:
                raise SystemExit("Project layout did not appear")
        finally:
            subprocess.run(
                ["zellij", "kill-session", name], env=env, capture_output=True, timeout=10
            )
            os.close(fd)
            os.waitpid(pid, 0)
