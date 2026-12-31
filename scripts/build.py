"""Build a new offline Windows x64 kit. No network unless --fetch is specified."""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import tempfile
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parents[1]
VERSION = (ROOT / "VERSION").read_text("ascii").strip()
LOCK = json.loads((ROOT / "scripts/vendor.lock.json").read_text("utf8"))
DIST = ROOT / "dist"


def require(test, reason):
    if not test:
        raise SystemExit(reason)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fetch_runtime(cache, fetch):
    require(set(LOCK) == {"python314.zip", "yaml.zip", "node.exe"}, "Unexpected runtime set")
    for name, pin in LOCK.items():
        path = cache / name
        if not path.exists() and fetch:
            cache.mkdir(parents=True, exist_ok=True)
            url = pin["url"]
            require(url.startswith(("https://www.python.org/", "https://files.pythonhosted.org/",
                                    "https://nodejs.org/")), "Invalid runtime origin")
            print("Fetching", name, flush=True)
            with tempfile.TemporaryDirectory(dir=cache) as folder:
                part = Path(folder) / name
                with urllib.request.urlopen(url, timeout=180) as response, part.open("xb") as out:
                    shutil.copyfileobj(response, out)
                require(digest(part) == pin["sha256"], "Download checksum mismatch: " + name)
                part.rename(path)
        require(path.is_file() and digest(path) == pin["sha256"],
                f"Missing or corrupt {name} in {cache}. See docs/BUILD.md.")


def copy(src, dst):
    require(src.is_file() and not src.is_symlink() and src.resolve().is_relative_to(ROOT),
            f"Not a regular source: {src}")
    dst.parent.mkdir(parents=True, exist_ok=True)
    require(not dst.exists(), "Duplicate output " + str(dst))
    shutil.copyfile(src, dst)


def extract(path, dest):
    with zipfile.ZipFile(path) as z:
        for item in z.infolist():
            rel = PurePosixPath(item.filename)
            require(not rel.is_absolute() and '..' not in rel.parts and
                    not any(c in item.filename for c in (':', '\\')), "Unsafe archive entry")
            target = dest / rel
            require(not target.exists(), "Duplicate runtime entry")
            if not item.is_dir():
                target.parent.mkdir(parents=True, exist_ok=True)
                with z.open(item) as src, target.open("xb") as out:
                    shutil.copyfileobj(src, out)


def assemble(dest, cache):
    payload = dest / "payload"
    files = (ROOT / "scripts/payload.txt").read_text("utf8").splitlines()
    require(len(files) == len(set(files)), "Duplicate payload files")
    for file in files:
        rel = PurePosixPath(file)
        require(rel.parts[0] in ("agents", "skills", "hooks", "installer") and
                not (".." in rel.parts or "\\" in file or ":" in file), "Unexpected input " + file)
        target = {"agents": payload / "agents", "skills": payload / "skills",
                  "hooks": payload / "pstack-codex", "installer": dest}[rel.parts[0]]
        copy(ROOT / rel, target.joinpath(*rel.parts[1:]))
    rt = payload / "pstack-codex/rt"
    extract(cache / "python314.zip", rt / "py")
    extract(cache / "yaml.zip", rt / "py/Lib/site-packages")
    (rt / "node").mkdir()
    shutil.copyfile(cache / "node.exe", rt / "node/node.exe")
    copy(ROOT / "licenses/NODE-LICENSE.txt", rt / "node/NODE-LICENSE.txt")
    for name in ["OPENSSL.txt", "LIBYAML.txt"]:
        copy(ROOT / "licenses" / name, rt / "licenses" / name)
    for name in ["LICENSE", "THIRD_PARTY_NOTICES.md"]:
        copy(ROOT / name, rt / "licenses" / name)
    require(len(list(payload.rglob("SKILL.md"))) == 62, "Missing skills")
    manifest = {p.relative_to(dest).as_posix(): digest(p) for p in sorted(dest.rglob("*")) if p.is_file()}
    text = json.dumps({"id": "pstack-win-1", "version": VERSION, "files": manifest},
                      indent=1, sort_keys=True) + "\n"
    (dest / "manifest.json").write_bytes(text.encode())


def archive(kit, path):
    with zipfile.ZipFile(path, "x") as z:
        for p in sorted(kit.rglob("*")):
            if p.is_file():
                i = zipfile.ZipInfo("PStack/" + p.relative_to(kit).as_posix(), (2026, 1, 1, 0, 0, 0))
                i.create_system, i.external_attr = 0, 32
                z.writestr(i, p.read_bytes(), compress_type=zipfile.ZIP_DEFLATED, compresslevel=6)
    with zipfile.ZipFile(path) as z:
        require(z.testzip() is None, "Archive integrity error")
    checksum = digest(path) + "  " + path.name + "\n"
    path.with_suffix(".sha256").write_bytes(checksum.encode("ascii"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=ROOT / ".vendor")
    parser.add_argument("--fetch", action="store_true", help="download missing pinned files")
    options = parser.parse_args()
    cache = options.cache.resolve()
    require(re.fullmatch(r'\d+\.\d+\.\d+', VERSION), "Invalid version")
    require(not DIST.exists(), "dist exists. Move it out of this checkout before rebuilding.")
    fetch_runtime(cache, options.fetch)
    with tempfile.TemporaryDirectory(dir=ROOT, prefix=".building-") as tmp:
        out = Path(tmp) / "dist"
        kit = out / "PStack"
        assemble(kit, cache)
        path = out / f"pstack-codex-{VERSION}-windows-x64.zip"
        archive(kit, path)
        out.rename(DIST)
        print(DIST / path.name)


if __name__ == "__main__":
    main()
