"""Run with disposable homes, no credential environment or network requirements."""

import contextlib
import io
import itertools
import os
import tempfile
import tomllib
from pathlib import Path

import setup


def blocked(fn):
    try:
        fn()
    except SystemExit:
        return
    raise AssertionError("Expected a refusal")


def profiles(root):
    setup.dest = root / ".config/mise"
    setup.previous = root / ".config/.dots-previous"
    setup.options = {}
    for names in itertools.combinations_with_replacement(setup.profiles, 2):
        config = tomllib.loads(setup.render(",".join(names))[0])
        assert "python" in config["tools"]
        assert not any("thenextsomething" in k for k in config["tools"])
        for key in config["tools"]:
            assert key in setup.locks, key
    setup.options = {
        "context": "work",
        "form": "laptop",
        "variations": {"work": ["developer"], "laptop": ["desktop"]},
    }
    assert {"brew:btop", "brew:docker"} <= setup.resolve("minimal")[0]["packages"].keys()
    setup.options = {"exclude": ["brew:docker", "brew:git"]}
    assert "brew:docker" not in setup.resolve("developer")[0]["packages"]
    assert "brew:git" in setup.resolve("developer")[0]["packages"]
    setup.options = {}

    def install(action="setup", write=True):
        setup.publish("minimal", action, write)

    with contextlib.redirect_stdout(io.StringIO()):
        install(write=False)
        assert not setup.dest.exists()
        install()
        stamp = setup.dest.stat().st_ino
        install()
        assert setup.dest.stat().st_ino == stamp
        os.environ["usage_first"] = "web,creative"
        install("upgrade")
        assert setup.verify(setup.dest) == "web,creative"
        install("restore")
        assert setup.verify(setup.dest) == "minimal"
        setup.dest.rename(root / "interrupted")
        install()
        assert setup.verify(setup.dest) == "web,creative"
        (setup.dest / "config.toml").write_text("local")
        blocked(lambda: install("upgrade"))
        assert (setup.dest / "config.toml").read_text() == "local"
        (setup.dest / "private").touch()
        blocked(install)
    print(
        "All profile pairs, public selection, conflict, repeat, upgrade, recovery and restore passed"
    )


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="public user ") as tmp:
        profiles(Path(tmp) / "isolated")
        from trials import specialist, trial

        trial(Path(tmp).resolve())
        specialist(Path(tmp).resolve())
        from acceptance import acceptance

        acceptance(Path(tmp).resolve())
