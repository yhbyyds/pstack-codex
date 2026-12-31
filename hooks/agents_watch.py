"""pstack-codex: effective project-instructions check for Codex UserPromptSubmit."""
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import stat
import sys
import time

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / "project-fingerprints.sqlite3"
EVENT = "UserPromptSubmit"
NAMES = ("AGENTS.override.md", "AGENTS.md")
BUDGET = 32768
LIMIT = 2 * 1024 * 1024

def digest(data):
    return hashlib.sha256(data).digest()

def info(p):
    try:
        s = p.lstat()
    except FileNotFoundError:
        return None
    if stat.S_ISLNK(s.st_mode) or getattr(s, "st_file_attributes", 0) & 0x400:
        raise OSError("reparse point")
    return s

def snapshot(cwd):
    if not cwd.is_absolute() or (os.name == "nt" and str(cwd).startswith("\\\\")):
        raise OSError("not a local working directory")
    # Check each ancestor before descending; never follow directory junctions.
    ancestors = [cwd, *cwd.parents]
    for folder in reversed(ancestors):
        s = info(folder)
        if not s or not stat.S_ISDIR(s.st_mode):
            raise OSError("invalid directory")
    top = next((i for i,d in enumerate(ancestors) if info(d / ".git")), 0)
    docs = []
    left = BUDGET
    for i in range(top, -1, -1):
        if not left:
            break
        for name in NAMES:
            p = ancestors[i] / name
            s = info(p)
            if s is None:
                continue
            if not stat.S_ISREG(s.st_mode):
                continue
            if s.st_size > LIMIT:
                raise OSError("oversized instructions")
            with p.open("rb") as f:
                data = f.read(LIMIT + 1)
            if len(data) > LIMIT:
                raise OSError("oversized instructions")
            text = data.decode("utf-8-sig")
            if not text.strip():
                continue
            # Hash full bytes to catch equal-size edits and changes within long files.
            docs.append((i, name, hashlib.sha256(data).hexdigest()))
            left = max(0, left - len(data))
            break
    return docs

def update(sid, cwd, docs):
    key = digest(("v1:" + sid).encode())
    value = digest(json.dumps([os.path.normcase(str(cwd)), docs], ensure_ascii=True).encode())
    if info(CACHE) is not None and not CACHE.is_file():
        raise OSError("not a cache")
    conn = sqlite3.connect(CACHE, timeout=0.30)
    try:
        with conn:
            conn.execute("CREATE TABLE IF NOT EXISTS seen(k BLOB PRIMARY KEY,v BLOB NOT NULL,present INTEGER NOT NULL,t INTEGER NOT NULL) WITHOUT ROWID")
            conn.execute("BEGIN IMMEDIATE")
            prev = conn.execute("SELECT v,present,t FROM seen WHERE k=?",(key,)).fetchone()
            day = int(time.time()//86400)
            if not prev or prev[0]!=value or prev[2]!=day:
                conn.execute("INSERT OR REPLACE INTO seen VALUES(?,?,?,?)",(key,value,int(bool(docs)),day))
                conn.execute("DELETE FROM seen WHERE t<?",(day-90,))
    finally:
        conn.close()
    if not prev:
        return bool(docs)
    return prev[0]!=value and bool(docs or prev[1])

def note(text):
    return {"hookSpecificOutput":{"hookEventName":EVENT,"additionalContext":text}}

def run(e):
    if e.get("hook_event_name") != EVENT:
        return {}
    sid, raw = e.get("session_id"), e.get("cwd")
    if not isinstance(sid,str) or not sid or not isinstance(raw,str) or not raw:
        return {}
    cwd=Path(raw)
    try:
        docs=snapshot(cwd)
        if not update(sid,cwd,docs):
            return {}
    except (OSError,ValueError,sqlite3.Error):
        return note("pstack 项目规则检测未完成。保留现有约束，本轮如涉及项目，先在授权范围内只读核实适用规则；不要扩大权限。")
    if not docs:
        return note("pstack：当前工作目录不再有之前的项目规则。本轮停用已删除的项目格式和项目约定，保留对话历史、用户明确要求、全局规则和所有上级约束；不要据此扩大权限。")
    refs = "、".join(("../"*i if i else "./")+name for i,name,_ in docs)
    if len(refs)>1200:
        refs="从项目根目录到当前工作目录的有效 AGENTS.override.md 或 AGENTS.md"
    # Never forward project prose or user-controlled path components as developer text.
    return note("pstack：首次核对或项目规则有变。回答或执行前，先用只读工具静默复读当前目录相对路径："+refs+"（按列出顺序；同层非空 override 优先）。按正常项目指令优先级采用最新有效规则，替换已过期的项目约定；保留上文及更高优先级约束，不扩大权限。仅核对规则，不因此启动复杂流程或向用户复述。")

if __name__ == "__main__":
    try:
        obj=json.loads(sys.stdin.buffer.read())
        result=run(obj) if isinstance(obj,dict) else {}
    except Exception:
        result={}
    sys.stdout.buffer.write(json.dumps(result,ensure_ascii=False,separators=(",",":")).encode("utf-8")+b"\n")
