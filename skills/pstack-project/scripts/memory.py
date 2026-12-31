"""Small per-project notebook. Only explicit summaries are stored, never prompts."""
import argparse
import contextlib
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys
import tempfile
import time
import unicodedata

MAX_ROWS = 96
HEADER = "# pstack-project v1\n\n"
SENSITIVE = re.compile(
    r"(?i)(?:password|passwd|pwd|api[-_ ]?key|access[-_ ]?key|private[-_ ]?key|secret|token|cookie|authorization|bearer|密钥|密码|令牌|凭据|机密|口令|验证码|私钥|[a-z]+://|sk-[a-z0-9_-]{10}|gh[pousr]_|github_pat_|AKIA[A-Z0-9]{12}|[a-z0-9+/_=-]{42,}|[\w.+-]+@[\w.-]+\.\w+|[a-z]:[\\/]|\\\\|/Users/|/home/|(?:\d[ -]?){11,})")
TOPIC = re.compile(r"[\w一-鿿][\w一-鿿 .-]{0,55}")
TODAY = dt.datetime.now(dt.timezone.utc).date()

def check(p):
    try:
        info = p.lstat()
    except FileNotFoundError:
        return None
    if stat.S_ISLNK(info.st_mode) or getattr(info,"st_file_attributes",0) & 0x400:
        raise ValueError("unsupported link")
    return info

def local(p):
    if not p.is_absolute() or str(p).startswith("\\\\") or ".." in p.parts:
        raise ValueError("absolute local path required")
    if os.name=="nt":
        import ctypes
        if ctypes.windll.kernel32.GetDriveTypeW(str(p.anchor)) not in (2,3,6):
            raise ValueError("not a local drive")
    for a in [*reversed(p.parents),p]:
        check(a)
    return p

def target(root):
    here = local(Path(root)) if root else local(Path.cwd())
    if not here.is_dir():
        raise ValueError("bad project root")
    umbrella=Path.home()/"Documents"/"Codex"
    if not root:
        for a in (here,*here.parents):
            if a==umbrella:
                raise ValueError("shared workspace; explicit project required")
            if check(a/".git"):
                here=a
                break
    store=local(Path(os.environ.get("CODEX_HOME") or Path.home()/".codex"))
    if here in (Path.home(),umbrella,store,Path(here.anchor)) or here.is_relative_to(store) or store.is_relative_to(here):
        raise ValueError("not a distinct project")
    st=here.stat()
    unique=f"{os.path.normcase(str(here))}\0{st.st_dev}:{st.st_ino}"
    scope=hashlib.sha256(unique.encode()).hexdigest()
    folder=local(store/"pstack-codex"/"brain-v1"/scope)
    return folder/"lessons.md"

def clean(value,limit):
    if not isinstance(value,str):
        raise ValueError("bad field")
    s=unicodedata.normalize("NFKC",value).strip()
    if (not s or len(s)>limit or any(unicodedata.category(c).startswith("C") for c in s)
        or SENSITIVE.search(s) or any(x in s for x in ("<",">","~~~","![","]("))):
        raise ValueError("unsafe or oversized summary")
    return s

def topic(value):
    name=clean(value,56)
    if not TOPIC.fullmatch(name):
        raise ValueError("bad topic")
    return name.casefold()

def read(path):
    info=check(path)
    if not info:
        return {},b""
    if not stat.S_ISREG(info.st_mode) or info.st_nlink!=1 or info.st_size>262144:
        raise ValueError("unsupported vault")
    data=path.read_bytes()
    text=data.decode("utf8")
    if not text.startswith(HEADER):
        raise ValueError("bad header")
    rows={}
    for line in text[len(HEADER):].splitlines():
        if not line.startswith("- "):
            raise ValueError("bad record")
        rec=json.loads(line[2:])
        if not isinstance(rec,dict) or set(rec)!={"topic","lesson","source","updated","until"}:
            raise ValueError("bad fields")
        k=topic(rec["topic"])
        if k in rows or len(rows)>=MAX_ROWS:
            raise ValueError("bad index")
        clean(rec["lesson"],180)
        clean(rec["source"],90)
        for col in ("updated","until"):
            dt.date.fromisoformat(rec[col])
        rows[k]=rec
    return rows,data

@contextlib.contextmanager
def locked(path):
    path.parent.mkdir(parents=True,exist_ok=True)
    name=local(path.with_name("writer.lock"))
    info=check(name)
    if info and (info.st_nlink!=1 or not stat.S_ISREG(info.st_mode)):
        raise ValueError("bad lock")
    with open(name,"a+b") as f:
        if os.name=="nt":
            import msvcrt
            for _ in range(100):
                try:
                    f.seek(0)
                    msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
                    break
                except OSError:
                    time.sleep(.03)
            else:
                raise ValueError("busy")
        else:
            import fcntl
            fcntl.flock(f,fcntl.LOCK_EX)
        yield

def commit(path,before,rows):
    buf=(HEADER+"".join("- "+json.dumps(r,ensure_ascii=False)+"\n" for r in rows.values())).encode()
    if before==buf or (not before and not rows):
        return
    with tempfile.NamedTemporaryFile(dir=path.parent,suffix=".work",delete=False) as f:
        tmp=Path(f.name)
    try:
        if before:
            tmp.write_bytes(before)
        with tmp.open("wb") as f:
            f.write(buf)
            f.flush()
            os.fsync(f.fileno())
        if read(tmp)[0]!=rows or read(path)[1]!=before:
            raise ValueError("changed concurrently")
        for attempt in range(8):
            try:
                os.replace(tmp,path)
                break
            except PermissionError:
                if attempt==7:
                    raise
                time.sleep(.03)
    finally:
        tmp.unlink(missing_ok=True)

def terms(s):
    tokens=set(re.findall(r"[a-z0-9]{2,}",s.casefold()))-{"the","and","test","tests","this","with","project","py"}
    for part in re.findall("[一-鿿]{2,}",s):
        tokens.update(part[i:i+2] for i in range(len(part)-1))
    return tokens

def query(rows,words,limit):
    text=unicodedata.normalize("NFKC"," ".join(words)[:320]).casefold()
    need=terms(text)
    ranking=[]
    for name,r in rows.items():
        if r["until"]<=TODAY.isoformat():
            continue
        score=(20 if re.search(r"(?<![a-z0-9])"+re.escape(name)+r"(?![a-z0-9])",text) else 0)+5*len(terms(name)&need)+len(terms(r["lesson"]+" "+r["source"])&need)
        if not text or score:
            ranking.append((score,r["updated"],name))
    return [rows[n] for _,_,n in sorted(ranking,reverse=True)[:limit]]

def main():
    class SafeParser(argparse.ArgumentParser):
        def error(self,message):
            self.exit(2,'{"error":"invalid command or argument"}\n')
    ap=SafeParser()
    sub=ap.add_subparsers(dest="cmd",required=True)
    for cmd in ("save","list","recall","forget","prune","audit"):
        p=sub.add_parser(cmd)
        p.add_argument("--root",help="explicit absolute project root")
        if cmd in ("save","forget"):
            p.add_argument("topic")
        if cmd=="save":
            p.add_argument("lesson")
            p.add_argument("--source",required=True)
            p.add_argument("--days",type=int,default=180)
        if cmd=="recall":
            p.add_argument("keywords",nargs="*")
            p.add_argument("--limit",type=int,choices=[1,2,3],default=2)
    a=ap.parse_args()
    try:
        path=target(a.root)
    except ValueError as exc:
        if a.cmd=="recall" and str(exc).startswith("shared workspace"):
            return {"hits":[],"scope":"projectless"}
        raise
    if a.cmd in ("recall","list","audit"):
        rows,_=read(path)
        if a.cmd=="recall":
            return {"hits":query(rows,a.keywords,a.limit)}
        if a.cmd=="list":
            return {"items":list(rows.values())}
        duplicates={}
        for k,r in rows.items():
            duplicates.setdefault(r["lesson"].casefold(),[]).append(k)
        return {"total":len(rows),"expired":[k for k,r in rows.items() if r["until"]<=TODAY.isoformat()],
                "duplicates":[v for v in duplicates.values() if len(v)>1]}
    if a.cmd=="save":
        if not 1<=a.days<=730:
            raise ValueError("days out of range")
        k=topic(a.topic)
        row=dict(topic=clean(a.topic,56),lesson=clean(a.lesson,180),source=clean(a.source,90),
                 updated=TODAY.isoformat(),until=(TODAY+dt.timedelta(days=a.days)).isoformat())
    elif a.cmd=="forget":
        k=topic(a.topic)
    if a.cmd!="save" and not check(path):
        return {"changed":False}
    with locked(path):
        rows,before=read(path)
        result=rows.copy()
        if a.cmd=="save":
            if k not in rows and len(rows)>=MAX_ROWS:
                raise ValueError("full; audit first")
            result[k]=row
        elif a.cmd=="forget":
            result.pop(k,None)
        else:
            result={k:v for k,v in rows.items() if v["until"]>TODAY.isoformat()}
        if result!=rows:
            commit(path,before,result)
        return {"changed":result!=rows,"count":len(result)}

if __name__=="__main__":
    try:
        print(json.dumps(main(),ensure_ascii=False))
    except (OSError,ValueError,TypeError,KeyError,RecursionError) as e:
        print(json.dumps({"error":"not saved or unavailable; check scope, sensitive content, vault and field limits","kind":type(e).__name__}))
        sys.exit(2)
