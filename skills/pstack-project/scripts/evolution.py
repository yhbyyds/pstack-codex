"""In-process adapter for a matching, locally installed pstack-evolution."""
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import stat
import sys
from types import ModuleType


def checked_bytes(path):
    info = path.lstat()
    if (info.st_nlink != 1 or not stat.S_ISREG(info.st_mode)
            or getattr(info, "st_file_attributes", 0) & 1024 or info.st_size > 2_000_000):
        raise ValueError("unsafe integration file")
    with path.open("rb") as stream:
        if not os.path.samestat(info, os.fstat(stream.fileno())):
            raise ValueError("changed integration file")
        return stream.read(info.st_size + 1)


def sources():
    home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
    if (not home.is_absolute() or str(home).startswith("\\\\") or ".." in home.parts
            or Path(__file__).absolute() != home / "skills/pstack-project/scripts/evolution.py"):
        return {}
    base = home / "pstack-evolution"
    receipt = base / "install.json"
    if not os.path.lexists(receipt):
        return {}
    for folder in (*reversed(home.parents), home, home / "pstack-codex", base):
        info = folder.lstat()
        if not stat.S_ISDIR(info.st_mode) or getattr(info, "st_file_attributes", 0) & 1024:
            raise ValueError("unsafe integration path")
    peer = json.loads(checked_bytes(receipt))
    local = json.loads(checked_bytes(home / "pstack-codex/.pstack-win-v1.json"))
    state = base / "setup-state.json"
    if (os.path.lexists(home / "pstack-codex/setup-pending.json")
            or os.path.lexists(state) and json.loads(checked_bytes(state)).get("pending")):
        raise ValueError("busy")
    for meta in (peer, local):
        if "integration" not in meta:
            return {}
        if type(meta["integration"]) is not int or meta["integration"] != 1:
            raise ValueError("incompatible integration")
    runtime = base / "runtime"
    info = runtime.lstat()
    if not stat.S_ISDIR(info.st_mode) or getattr(info, "st_file_attributes", 0) & 1024:
        raise ValueError("unsafe runtime")
    result = {}
    for name in ("memory", "stop_extract", "dotnet_extract", "hook"):
        path = runtime / (name + ".py")
        raw = checked_bytes(path)
        if hashlib.sha256(raw).hexdigest() != peer["files"][path.relative_to(home).as_posix()]:
            raise ValueError("integration checksum mismatch")
        result[name] = (path, raw)
    return result


@contextmanager
def engine(event="cli"):
    verified = sources()
    if not verified:
        yield None
        return
    # Compile the exact bytes just verified. Never import from the project, a
    # peer search path or an unverified bytecode cache.
    previous = {}
    try:
        for name, (path, raw) in verified.items():
            if event == "cli" and name != "memory":
                continue
            if event != "Stop" and name == "dotnet_extract":
                continue
            previous[name] = sys.modules.get(name)
            module = ModuleType(name)
            module.__file__ = str(path)
            sys.modules[name] = module
            exec(compile(raw, str(path), "exec"), module.__dict__)
        yield sys.modules["memory" if event == "cli" else "hook"]
    finally:
        for name, old in previous.items():
            if old is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = old
