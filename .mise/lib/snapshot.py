"""Private working-tree recovery. Never extract over the checkout."""

import hashlib
import io
import json
import os
import subprocess
import tarfile
import tempfile
import time
from pathlib import Path


def git(*args):
    return subprocess.check_output(["git", *args])


def names(*args):
    return {os.fsdecode(p) for p in git("ls-files", "-z", *args).split(b"\0") if p}


def digest(f):
    return hashlib.file_digest(f, "sha256").hexdigest()


def verify(file, dest=None):
    with tarfile.open(file, "r:gz") as tar:
        members = tar.getmembers()
        if not members or members[-1].name != ".snapshot.json" or members[-1].size > 10**7:
            raise ValueError("Missing snapshot manifest")
        meta = json.load(tar.extractfile(members[-1]))
        expected = meta["files"].copy()
        for m in members[:-1]:
            if (
                not m.isfile()
                or Path(m.name).is_absolute()
                or ".." in Path(m.name).parts
                or ".git" in Path(m.name).parts
                or digest(tar.extractfile(m)) != expected.pop(m.name)
            ):
                raise ValueError("Invalid archive entry")
        if expected:
            raise ValueError("Incomplete snapshot")
        if meta["links"] not in ({}, {"CLAUDE.md": "AGENTS.md"}):
            raise ValueError("Unexpected link")
        if dest:
            for name, target in meta["links"].items():
                (dest / name).symlink_to(target)
            for m in members[:-1]:
                path = dest / m.name
                path.parent.mkdir(parents=True, exist_ok=True)
                with path.open("xb") as out:
                    import shutil

                    shutil.copyfileobj(tar.extractfile(m), out)
                path.chmod(0o700 if m.mode & 0o111 else 0o600)
        return meta


os.umask(0o077)
root = Path(os.getenv("XDG_STATE_HOME") or Path.home() / ".local/state") / "dots/snapshots"
apply = os.getenv("usage_apply") == "true"
restore = os.getenv("usage_recover")
if restore:
    if Path(restore).name != restore or not restore.endswith(".tar.gz"):
        raise SystemExit("Specify archive basename")
    file = root / restore
    meta = verify(file)
    print(
        meta["commit"],
        meta["created"],
        len(meta["files"]),
        "files",
        len(meta["deleted"]),
        "deletions",
    )
    for name, sha in meta["files"].items():
        p = Path(name)
        if p.is_symlink() or not p.is_file() or digest(p.open("rb")) != sha:
            print("Different", repr(name))
    if apply:
        dest = Path(tempfile.mkdtemp(dir=root, prefix="recovered-"))
        verify(file, dest)
        print("Recovered into", dest)
    raise SystemExit()
archives = sorted(root.glob("*.tar.gz"), reverse=True)
size = sum(p.stat().st_size for p in archives)
print(len(archives), "archives,", size // 1048576, "MiB. Review above 10 archives or 2 GiB.")
if os.getenv("usage_list") == "true":
    for i, p in enumerate(archives):
        print(p.name, "review" if i >= 10 or size > 2**31 else "")
    raise SystemExit()
if names("--cached", "--ignored", "--exclude-per-directory=.gitignore"):
    raise SystemExit("Ignored files in index")
files = names()
print(
    len(names("--others", "--exclude-standard")),
    "untracked files excluded, along with ignored and private state",
)
meta = {
    "commit": git("rev-parse", "HEAD").decode().strip(),
    "created": int(time.time()),
    "files": {},
    "deleted": [],
    "links": {},
    "dirty": bool(git("status", "--porcelain", "-uno")),
}
for name in sorted(files):
    p = Path(name)
    if name == "CLAUDE.md" and p.is_symlink() and os.readlink(p) == "AGENTS.md":
        meta["links"][name] = "AGENTS.md"
        continue
    if p.is_symlink() or p.resolve() != p.absolute() or (p.exists() and not p.is_file()):
        raise SystemExit(f"Unsupported snapshot path {name!r}")
    if not p.exists():
        meta["deleted"].append(name)
    else:
        with p.open("rb") as f:
            meta["files"][name] = digest(f)
print("Tracked files", len(meta["files"]), "missing", len(meta["deleted"]), "dirty", meta["dirty"])
if apply:
    root.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=root) as stage:
        tmp = Path(stage) / "working.tar.gz"
        with tarfile.open(tmp, "w:gz", dereference=True) as tar:
            for name in meta["files"]:
                tar.add(name, recursive=False)
            raw = json.dumps(meta).encode()
            m = tarfile.TarInfo(".snapshot.json")
            m.size = len(raw)
            tar.addfile(m, io.BytesIO(raw))
        if verify(tmp) != meta:
            raise SystemExit("Manifest mismatch")
        final = root / f"{meta['created']}-{meta['commit'][:10]}-{Path(stage).name}.tar.gz"
        tmp.rename(final)
        print(final)
