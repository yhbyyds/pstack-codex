"""Local change-scoped acceptance planner and explicitly selected test runner."""
import argparse, collections, fnmatch, hashlib, json, os, re, stat, subprocess, sys, threading, time
from pathlib import Path, PureWindowsPath

SKIP = set(".git .hg .svn .venv venv node_modules __pycache__ bin obj dist build target vendor .next .cache".split())
PY = re.compile(r"(?:test_.+|.+_test|test)\.py$")
JS = re.compile(r".+\.(?:spec|test)\.[cm]?js$")
ROOT_MAP = ".agents/verification.json"

def plain(p):
    s = p.lstat()
    if stat.S_ISLNK(s.st_mode) or getattr(s,"st_file_attributes",0)&0x400:
        raise ValueError("link")
    return s

def root_path(name):
    p=Path(name)
    if str(p).startswith(("\\\\","//")) or ".." in p.parts or (p.drive and not p.is_absolute()):
        raise ValueError("bad root")
    p=p.absolute()
    for d in (*reversed(p.parents),p):
        if not stat.S_ISDIR(plain(d).st_mode):
            raise ValueError("not directory")
    if p==p.parent:
        raise ValueError("drive root")
    return p

def within(root,name,missing=False):
    w=PureWindowsPath(name)
    if w.anchor or not w.parts or len(name)>768:
        raise ValueError("relative path expected")
    p=root
    for a in w.parts:
        if a in (".","..") or a.endswith((" ",".")) or os.path.isreserved(a) or re.search(r'[:*?"<>|\x00-\x1f]',a):
            raise ValueError("invalid component")
        p=p/a
        try:
            plain(p)
        except FileNotFoundError:
            if not missing:
                raise
    return p

def regular(p,cap):
    s=plain(p)
    if not stat.S_ISREG(s.st_mode) or s.st_size>cap:
        raise ValueError("not bounded file")
    with p.open("rb") as f:
        b=f.read(cap+1)
    if len(b)!=s.st_size:
        raise ValueError("changed while reading")
    return b

def fingerprint(p):
    return hashlib.sha256(regular(p,8*1024*1024)).hexdigest()

def discover(root,gaps):
    queue=collections.deque([(root,0)])
    left=5000
    while queue:
        base,depth=queue.popleft()
        try:
            with os.scandir(base) as scan:
                for item in scan:
                    left-=1
                    if left<0:
                        gaps.add("scan-limit")
                        return
                    if item.name.casefold() in SKIP or item.name.startswith("."):
                        continue
                    p=Path(item.path)
                    try:
                        if getattr(item.stat(follow_symlinks=False),"st_file_attributes",0)&0x400:
                            continue
                        if item.is_dir(follow_symlinks=False):
                            if depth<7:
                                queue.append((p,depth+1))
                            else:
                                gaps.add("depth-limit")
                        elif item.is_file(follow_symlinks=False):
                            yield p.relative_to(root).as_posix()
                    except OSError:
                        gaps.add("unreadable")
        except OSError:
            gaps.add("unreadable")

def feature_map(root,changed,gaps):
    selected=[]
    tests=set()
    try:
        raw=regular(within(root,ROOT_MAP),65536)
    except FileNotFoundError:
        return selected,tests
    obj=json.loads(raw.decode("utf-8-sig"))
    rows=obj["features"]
    if not isinstance(rows,list) or len(rows)>80:
        raise ValueError("map-size")
    for row in rows:
        if not isinstance(row,dict) or not set(row)<=set(("name","paths","tests","checks")):
            raise ValueError("map-format")
        if not re.fullmatch(r"[\w ./-]{1,60}",row["name"]):
            raise ValueError("name")
        for field in ("paths","tests","checks"):
            group=row.get(field,[])
            if not isinstance(group,list) or len(group)>12 or not all(isinstance(t,str) and 0<len(t)<=160 and t.isprintable() for t in group):
                raise ValueError("list")
        if not row["paths"] or not row.get("checks"):
            raise ValueError("empty-feature")
        if changed and not any(fnmatch.fnmatchcase(n.lower(),g.lower()) for g in row["paths"] for n in changed):
            continue
        selected.append(dict(name=row["name"],checks=row["checks"][:4]))
        if len(row["checks"])>4:
            gaps.add("checks-truncated")
        for rel in row.get("tests",[]):
            p=within(root,rel,True)
            if p.is_file():
                tests.add(p.relative_to(root).as_posix())
            else:
                gaps.add("mapped-test-missing")
    return selected,tests

def words(n):
    return set(re.findall(r"[a-z0-9一-鿿]+",Path(n).stem.casefold()))-{"test","tests","spec","src"}

def plan(root,names):
    changed=[within(root,v,True).relative_to(root).as_posix() for v in names]
    gaps=set()
    try:
        features,mapped=feature_map(root,changed,gaps)
    except (ValueError,OSError,TypeError,KeyError,RecursionError):
        features,mapped=[],set()
        gaps.add("invalid-feature-map")
    files=list(discover(root,gaps))
    hints=set()
    found=set(mapped)
    for n in set(files+changed):
        p=Path(n)
        if PY.fullmatch(p.name) or JS.fullmatch(p.name):
            if n in files:
                found.add(n)
        if p.suffix.lower() in {".csproj",".sln",".fsproj",".slnx",".cs"}:
            hints.add("dotnet: build + relevant tests; no host inference")
        if p.name=="package.json" or p.suffix.lower() in {".tsx",".jsx",".vue",".html",".svelte",".css"}:
            hints.add("web if applicable: real user path + rendered state + reload")
        if p.suffix.lower() in {".dwg",".dxf"} or re.search("autocad|photovoltaic|acdbmgd",n,re.I):
            hints.add("CAD: loaded DLL + drawing copy + save/reopen + host evidence")
        if p.suffix.lower() in {".csproj",".sln",".fsproj",".slnx"} and "test" in n.lower():
            found.add(n)
    tokens=set().union(*(words(n) for n in changed))
    def priority(n):
        return (n in mapped,n in changed,len(tokens & words(n)))
    ranked=sorted(sorted(found),key=priority,reverse=True)
    if not ranked:
        gaps.add("no-tests-detected")
    elif changed and not any(priority(ranked[0])):
        gaps.add("unmapped-fallback")
    if len(ranked)>10 or len(features)>5:
        gaps.add("truncated")
    return dict(status="PLAN",tests=ranked[:10],features=features[:5],requires=sorted(hints),gaps=sorted(gaps))

# Preload the runner before exposing the trusted project on sys.path. Only load one test file.
CHILD=r"""
import os, importlib.util, sys, unittest
from pathlib import Path
# -B suppresses writes but not reads of timestamp-valid stale .pyc files.
sys.pycache_prefix=str(Path.cwd()/(".pstack-fresh-"+os.urandom(16).hex()))
p=Path(sys.argv[1])
sys.path[:0]=[str(Path.cwd()),str(p.parent)]
spec=importlib.util.spec_from_file_location("_pstack_case",p)
m=importlib.util.module_from_spec(spec)
sys.modules[spec.name]=m
spec.loader.exec_module(m)
r=unittest.TextTestRunner().run(unittest.defaultTestLoader.loadTestsFromModule(m))
print('PSTACK_SUMMARY', r.testsRun,len(r.skipped)+len(r.expectedFailures),file=sys.stderr)
sys.exit(0 if r.wasSuccessful() else 1)
"""

def node_path(root):
    bundled=Path(__file__).resolve().parents[3]/"pstack-codex"/"rt"/"node"
    for folder in [str(bundled),*os.get_exec_path()]:
        d=Path(folder)
        if not d.is_absolute() or str(d).startswith("\\\\"):
            continue
        p=d/("node.exe" if os.name=="nt" else "node")
        try:
            if p.is_file() and not p.resolve().is_relative_to(root.resolve()):
                return str(p)
        except OSError:
            continue
    raise ValueError("node-unavailable")

def prepare(root,n):
    p=within(root,n)
    if PY.fullmatch(p.name):
        argv=[sys.executable,"-I","-S","-B","-X","utf8","-c",CHILD,str(p)]
        engine="unittest"
    elif JS.fullmatch(p.name):
        if any(c in str(p) for c in "[]{}!"):
            raise ValueError("glob")
        argv=[node_path(root),"--test","--experimental-test-isolation=none","--test-reporter=tap","--",str(p)]
        engine="node:test"
    else:
        raise ValueError("unsupported")
    return p,argv,dict(file=p.relative_to(root).as_posix(),engine=engine,sha256=fingerprint(p),status="UNKNOWN",tests=0,exit=None)

def invoke(root,argv,timeout):
    env=os.environ.copy()
    for k in ("NODE_OPTIONS","NODE_PATH","NODE_V8_COVERAGE","NODE_COMPILE_CACHE","NODE_TEST_CONTEXT"):
        env.pop(k,None)
    env["NODE_DISABLE_COMPILE_CACHE"]="1"
    tail=bytearray()
    h=hashlib.sha256()
    directive=False
    def drain(stream):
        nonlocal directive
        with stream:
            for b in iter(lambda:stream.read1(32768),b""):
                h.update(b)
                tail.extend(b)
                if not directive and re.search(rb"^[ \t]*(?:not )?ok [0-9]+[^\r\n]*# (?:SKIP|TODO)\b",tail,re.I|re.M):
                    directive=True
                del tail[:-65536]
    proc=subprocess.Popen(argv,cwd=root,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,env=env)
    reader=threading.Thread(target=drain,args=(proc.stdout,),daemon=True)
    reader.start()
    expired=False
    try:
        proc.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        expired=True
        proc.kill()
        proc.wait()
    reader.join(1)
    if reader.is_alive():
        expired=True
    return proc.returncode,expired,tail.decode("utf8","replace"),h.hexdigest(),directive

def run_one(root,item,timeout):
    p,argv,r=item
    start=time.monotonic()
    if fingerprint(within(root,r["file"]))!=r["sha256"]:
        return dict(r,reason="test-changed")
    code,expired,out,h,directive=invoke(root,argv,timeout)
    r.update(exit=code,output_sha256=h,ms=round(1000*(time.monotonic()-start)))
    if expired:
        return dict(r,reason="timeout-or-open-pipe")
    if fingerprint(within(root,r["file"]))!=r["sha256"]:
        return dict(r,reason="test-changed")
    count=ignored=0
    if r["engine"]=="unittest":
        m=re.search(r"PSTACK_SUMMARY (\d+) (\d+)\s*\Z",out)
        if m:
            count,ignored=map(int,m.groups())
    else:
        stats=dict(re.findall(r"^# (pass|fail|skipped|cancelled|todo|tests) (\d+)\s*$",out,re.M))
        if len(stats)==6:
            count=int(stats["tests"])
            ignored=sum(int(stats[k]) for k in ("skipped","cancelled","todo"))
            # Node can count an empty file as one successful subtest named after its path.
            if count==1 and "# Subtest: "+str(p) in out.replace("\\\\","\\"):
                count=0
            if not code and (int(stats["fail"]) or int(stats["pass"])+ignored!=count):
                return dict(r,reason="inconsistent-summary")
        if directive:
            ignored=max(ignored,1)
    r.update(tests=count,ignored=ignored)
    if code:
        return dict(r,status="FAIL",reason="nonzero")
    if count<=0 or ignored:
        return dict(r,reason="no-summary-or-zero-tests" if not count else "incomplete")
    return dict(r,status="PASS")

def cli():
    a=argparse.ArgumentParser(allow_abbrev=False)
    a.add_argument("action",choices=("plan","run"))
    a.add_argument("paths",nargs="*")
    a.add_argument("--root",default=".")
    a.add_argument("--timeout",type=float,default=30)
    args=a.parse_intermixed_args()
    try:
        root=root_path(args.root)
        if args.action=="plan":
            return plan(root,args.paths)
        if not 1<=len(args.paths)<=12 or not 0.05<=args.timeout<=300:
            return dict(status="UNKNOWN",reason="invalid-count-or-timeout")
        items=[prepare(root,n) for n in dict.fromkeys(args.paths)]
        results=[]
        for item in items:
            result=run_one(root,item,args.timeout)
            results.append(result)
            if result["status"]!="PASS":
                break
        return dict(status=results[-1]["status"],results=results,not_run=len(items)-len(results))
    except (OSError,ValueError,RuntimeError) as exc:
        reason=str(exc) if str(exc) in ("unsupported","node-unavailable","glob","link") else "invalid-or-inaccessible-path"
        return dict(status="UNKNOWN",reason=reason)

if __name__=="__main__":
    outcome=cli()
    print(json.dumps(outcome,ensure_ascii=False,separators=(",",":")))
    sys.exit({"PLAN":0,"PASS":0,"FAIL":1,"UNKNOWN":2}[outcome["status"]])


