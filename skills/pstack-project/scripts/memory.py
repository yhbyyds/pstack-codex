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

MANIFESTS=("pyproject.toml","package.json","Cargo.toml","go.mod","pom.xml","project.godot","CMakeLists.txt","build.gradle","build.gradle.kts","setup.py","composer.json","pubspec.yaml")
BIND=b"pstack dedicated project v1\n"
SHARED="shared workspace; explicit project required"

def bucket(store,p):
    # Identical key to brain-v1: neither directory names alone nor a copied marker grant access.
    st=p.stat()
    unique=f"{os.path.normcase(str(p))}\0{st.st_dev}:{st.st_ino}"
    return store/"pstack-codex"/"brain-v1"/hashlib.sha256(unique.encode()).hexdigest()

def valid_binding(folder):
    path=folder/"dedicated-v1"
    info=check(path)
    if not info:
        return False
    if (not stat.S_ISREG(info.st_mode) or info.st_nlink!=1 or info.st_size!=len(BIND)
            or path.read_bytes()!=BIND):
        raise ValueError("invalid binding")
    return True

def bind(path):
    with locked(path):
        if valid_binding(path.parent):
            return {"changed":False}
        flag=path.with_name("dedicated-v1")
        with flag.open("xb") as f:
            f.write(BIND)
        return {"changed":True}

def shared(p,umbrella):
    return p==umbrella or (p.parent==umbrella and re.fullmatch(r"\d{4}-\d{2}-\d{2}",p.name))

def has_manifest(p):
    for name in MANIFESTS:
        info=check(p/name)
        if info and stat.S_ISREG(info.st_mode):
            return True
    return False

def container(p,umbrella):
    home=umbrella.parent.parent
    return (p==home or p==Path(p.anchor) or shared(p,umbrella)
            or p.parent==home and p.name.casefold() in ("documents","desktop","downloads","onedrive","appdata"))

def candidates(here,umbrella):
    for p in (here,*here.parents):
        if container(p,umbrella):
            break
        yield p

def discover(here,store,umbrella):
    chain=[]
    for p in candidates(here,umbrella):
        if check(p/".git"):
            return p
        chain.append(p)
    # Only an explicitly registered owner can subsume nested manifests inside its version trees.
    # Check existing exact legacy partitions before a new automatic mapping.
    nearest=None
    legacy=False
    for p in chain:
        folder=bucket(store,p)
        if check(folder):
            local(folder)
            if valid_binding(folder):
                if p==here or (nearest is None and not legacy) or here.relative_to(p).parts[0].casefold() in ("work","outputs","versions","releases"):
                    return p
                break
            if p==here and check(folder/"lessons.md") and not here.is_relative_to(umbrella):
                legacy=True
        if nearest is None and has_manifest(p):
            nearest=p
    if legacy:
        return here
    if nearest:
        return nearest
    if here.is_relative_to(umbrella):
        raise ValueError(SHARED)
    return here

def target(root,at=None,binding=False):
    if any(v is not None and not str(v).strip() for v in (root,at)):
        raise ValueError("bad project root")
    here=local(Path(root or at)) if root or at else local(Path.cwd())
    if not here.is_dir():
        raise ValueError("bad project root")
    home=Path.home()
    # Redirected Windows document roots have the same sharing boundary as Documents.
    if here!=home and here.is_relative_to(home):
        first=here.relative_to(home).parts[0]
        if first.casefold()=="onedrive" or first.casefold().startswith("onedrive - "):
            home=home/first
    umbrella=home/"Documents"/"Codex"
    store=local(Path(os.environ.get("CODEX_HOME") or Path.home()/".codex"))
    if container(here,umbrella):
        # Old explicit date-root Git partitions remain addressable, never automatically inferred.
        if not (root and not binding and here.parent==umbrella and check(here/".git")):
            raise ValueError(SHARED)
    if binding:
        if not root or here!=local(Path.cwd()):
            raise ValueError("binding requires current root")
        if any(check(p/".git") for p in candidates(here,umbrella)):
            raise ValueError("git boundary")
    if (here in (Path.home(),Path(here.anchor)) or here.is_relative_to(store)
            or store.is_relative_to(here)):
        raise ValueError("not a distinct project")
    if not root:
        here=discover(here,store,umbrella)
    if store.is_relative_to(here):
        raise ValueError("not a distinct project")
    return local(bucket(store,here))/"lessons.md"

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
    # Both project and evolution skills enter the same local engine when joined.
    home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
    if os.path.lexists(home / "pstack-evolution/install.json"):
        import runpy
        bridge = local(Path(__file__).absolute().with_name("evolution.py"))
        if bridge.stat().st_nlink != 1:
            raise ValueError("unsupported link")
        with runpy.run_path(str(bridge))["engine"]() as peer:
            if peer is not None:
                return peer.main()
    class SafeParser(argparse.ArgumentParser):
        def error(self,message):
            self.exit(2,'{"error":"invalid command or argument"}\n')
    ap=SafeParser()
    sub=ap.add_subparsers(dest="cmd",required=True)
    for cmd in ("save","list","recall","forget","prune","audit","bind"):
        p=sub.add_parser(cmd)
        group=p.add_mutually_exclusive_group()
        group.add_argument("--root",help="exact independent project root")
        if cmd != "bind":
            group.add_argument("--at",help="discover from this absolute working directory")
        if cmd in ("save","forget"):
            p.add_argument("topic")
        if cmd=="save":
            p.add_argument("lesson")
            p.add_argument("--source",required=True)
            p.add_argument("--days",type=int,default=180)
            p.add_argument("--verified", action="store_true",
                           help="Record a tested fix as a basic note when Evolution is absent")
            p.add_argument("--share", nargs=3, metavar=("DOMAIN", "TOPIC", "CLAIM"),
                           help="Requires Evolution for promotion. Basic notes remain project-local.")
        if cmd=="recall":
            p.add_argument("keywords",nargs="*")
            p.add_argument("--limit",type=int,choices=[1,2,3],default=2)
    a=ap.parse_args()
    try:
        path=target(a.root,getattr(a,"at",None),a.cmd=="bind")
    except ValueError as exc:
        if a.cmd=="recall" and str(exc)==SHARED:
            return {"hits":[],"scope":"projectless"}
        raise
    if a.cmd=="bind":
        return bind(path)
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
        if a.share and not a.verified:
            raise ValueError("unverified")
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
        reply = {"changed":result!=rows,"count":len(result)}
        if a.cmd == "save" and a.share:
            reply["sharing"] = "local_only"
        return reply

if __name__=="__main__":
    try:
        print(json.dumps(main(),ensure_ascii=False))
    except (OSError,ValueError,TypeError,KeyError,RecursionError) as e:
        # Codes only: never echo a path, command, summary, or exception message.
        code={
            "feedback evidence":"need_explicit_pass_or_fail", "unverified":"require_failed_then_passed",
            "native decision":"native_priority", "stale":"stale_or_out_of_scope",
            "same proof":"duplicate_evidence", "retired":"retired", "conflict":"conflict",
            SHARED:"project_required", "not a distinct project":"invalid_root",
            "bad project root":"invalid_root","absolute local path required":"invalid_root",
            "unsupported link":"unsafe_path","not a local drive":"invalid_root",
            "invalid binding":"invalid_binding","bad field":"invalid_summary",
            "unsafe or oversized summary":"invalid_summary","bad topic":"invalid_topic",
            "days out of range":"invalid_expiry","busy":"busy",
            "changed concurrently":"busy","full; audit first":"vault_full",
            "binding requires current root":"invalid_binding_root","git boundary":"git_boundary",
        }.get(str(e),"permission_denied" if isinstance(e,PermissionError) else
              "storage_error" if isinstance(e,OSError) else "invalid_vault")
        print(json.dumps({"error":"not saved or unavailable","kind":type(e).__name__,"code":code}))
        sys.exit(2)
