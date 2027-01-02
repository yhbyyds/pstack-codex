"""pstack-codex local skill registry. No arguments: UserPromptSubmit; CLI: route/status/list."""
import hashlib, json, os, re, sqlite3, stat, sys, time, tomllib
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = Path(os.environ.get("CODEX_HOME") or Path.home()/".codex")
DB = HERE/"skills-index.sqlite3"
EVENT = "UserPromptSubmit"
SAFE = re.compile(r"[\w][\w.-]{0,95}", re.ASCII)
CURATED = "421f0503314df8d8da56d67dfe6ca77790745a09a63b6f71d28e8e475f80fe13"
STOP = set("please the and any this that these with when which use for from can one how your you user using help make only need read write skill skills codex pstack requests task check create build test code project file files data content work new update are into not should want run support generate specific tool output input".split())

def digest(b):
    return hashlib.sha256(b if isinstance(b,bytes) else b.encode()).hexdigest()

def key(p):
    return os.path.normcase(os.path.abspath(p))

def safe(p):
    try:
        s = p.lstat()
    except FileNotFoundError:
        return None
    if stat.S_ISLNK(s.st_mode) or getattr(s,"st_file_attributes",0) & 0x400:
        raise ValueError("link")
    return s

def local(p):
    if not p.is_absolute() or str(p).startswith("\\\\"):
        raise ValueError("not local")
    for a in [*reversed(p.parents),p]:
        if safe(a) is None:
            return False
    return True

def read(p,limit,optional=False):
    s = safe(p)
    if not s and optional:
        return b""
    if not s or not stat.S_ISREG(s.st_mode) or s.st_size>limit:
        raise ValueError("invalid file")
    with p.open("rb") as f:
        b = f.read(s.st_size+1)
    if len(b)!=s.st_size:
        raise ValueError("changed during read")
    return b

def yaml_map(raw):
    # -S: add only the interpreter's installed library directory, never cwd or skill paths.
    if "yaml" not in sys.modules:
        sys.path.append(str(Path(sys.base_prefix)/"Lib/site-packages"))
    import yaml
    loader = getattr(yaml,"CSafeLoader",yaml.SafeLoader)
    for e in yaml.parse(raw,Loader=loader):
        if getattr(e,"anchor",None) or getattr(e,"tag",None):
            raise ValueError("unsupported YAML")
    class Strict(loader):
        def construct_mapping(self, node, deep=False):
            result=super().construct_mapping(node,deep)
            if len(result)!=len(node.value):
                raise ValueError("duplicate key")
            return result
    mapping = yaml.load(raw,Loader=Strict)
    if not isinstance(mapping,dict):
        raise ValueError("bad metadata")
    return mapping

def parse(header,policy):
    try:
        m = yaml_map(header)
    except Exception:
        # Codex also accepts a plain, one-line description containing colon-space.
        hit=re.fullmatch(rb"name: *([\w.-]+)\r?\ndescription: +([^\r\n]+)",header)
        if not hit or b": " not in hit[2] or not hit[2][:1].isalnum():
            raise
        m={"name":hit[1].decode(),"description":hit[2].decode()}
    n,d = m["name"],m["description"]
    if not re.fullmatch(r"[a-zA-Z0-9_一-鿿][a-zA-Z0-9_一-鿿.-]{0,95}",n) or not isinstance(d,str) or not d.strip() or len(d)>4096:
        raise ValueError("bad metadata")
    meta = yaml_map(policy) if policy.strip() else {}
    implicit = meta.get("policy",{}).get("allow_implicit_invocation",True)
    if type(implicit) is not bool:
        raise ValueError("bad policy")
    short = meta.get("interface",{}).get("short_description","")
    return [n,implicit,(d+" "+str(short)[:512]).casefold()]

def entries(root,personal):
    todo = [(root,root,0)]
    seen = set()
    while todo:
        folder,logical,depth = todo.pop()
        if len(seen)>=1600:
            raise ValueError("too many directories")
        uid=key(folder)
        if uid in seen:
            continue
        seen.add(uid)
        with os.scandir(folder) as scan:
            for item in scan:
                if not depth and root==BASE/"skills" and item.name=="pstack-codex":
                    continue
                if item.name in ("scripts","assets","references","agents","__pycache__","node_modules") and (folder/"SKILL.md").exists():
                    continue
                if item.name.lower()=="skill.md":
                    yield Path(item.path),logical/item.name
                elif depth<6 and (not item.name.startswith(".") or item.name==".system") and item.name!="node_modules":
                    try:
                        if os.name=="nt" and not item.is_dir(follow_symlinks=False):
                            continue
                        p = Path(item.path)
                        if personal and os.name=="nt" and p.is_junction():
                            dest = Path(os.readlink(p))
                            if str(dest).startswith("\\\\?\\"):
                                dest=Path(str(dest)[4:])
                            if local(dest):
                                todo.append((dest,logical/item.name,depth+1))
                        elif item.is_dir(follow_symlinks=False) and safe(p):
                            todo.append((p,logical/item.name,depth+1))
                    except (OSError,ValueError):
                        continue

def roots(cwd,cfg,counts):
    chain=[cwd,*cwd.parents]
    end=next((i for i,p in enumerate(chain) if safe(p/".git")),0)
    for i,folder in enumerate(chain[:end+1]):
        if folder!=Path.home():
            yield i,"project",folder/".agents/skills",""
    yield 1000,"personal",Path.home()/".agents/skills",""
    yield 1001,"user",BASE/"skills",""
    for pkg,opts in cfg.get("plugins",{}).items():
        name,_,market=pkg.partition("@")
        if opts.get("enabled") is not True or not all(SAFE.fullmatch(s) for s in (name,market)):
            continue
        folder=BASE/"plugins/cache"/market/name
        try:
            if local(folder):
                versions=[]
                for p in folder.iterdir():
                    try:
                        if safe(p) and safe(p/"skills"):
                            versions.append(p/"skills")
                    except (OSError,ValueError):
                        continue
                if len(versions)>1:
                    counts["ambiguousPlugins"]+=1
                if len(versions)==1:
                    yield 1002,"plugin",versions[0],name
        except (OSError,ValueError):
            continue

def inventory(db,cwd):
    cfg=tomllib.loads(read(BASE/"config.toml",2**21,True).decode("utf-8-sig"))
    rules=cfg.get("skills",{}).get("config",[])
    byname=defaultdict(list)
    counts=Counter()
    bundled=cfg.get("skills",{}).get("bundled",{}).get("enabled",True)
    restrictions=[]
    chain=[cwd,*cwd.parents]
    top=next((i for i,p in enumerate(chain) if safe(p/".git")),0)
    for folder in chain[:top+1]:
        if folder==Path.home():
            continue
        try:
            if safe(folder/".codex"):
                part=tomllib.loads(read(folder/".codex/config.toml",2**20,True).decode("utf-8-sig"))
                scope=part.get("skills",{})
                restrictions.extend(r for r in scope.get("config",[]) if isinstance(r,dict) and r.get("enabled") is False)
                if scope.get("bundled",{}).get("enabled") is False:
                    bundled=False
                for pkg,opts in part.get("plugins",{}).items():
                    if opts.get("enabled") is False:
                        cfg.get("plugins",{}).pop(pkg,None)
        except (AttributeError,TypeError,OSError,ValueError):
            counts["skippedConfig"]+=1
    for level,src,root,plugin in roots(cwd,cfg,counts):
        bucket=digest(key(root))
        old={k:(v,r) for k,v,r in db.execute("SELECT id,rev,meta FROM items WHERE bucket=?",(bucket,))}
        try:
            paths=list(entries(root,src in ("user","personal"))) if local(root) else []
        except (OSError,ValueError):
            paths=[]
            counts["skippedRoots"]+=1
        for doc,logical in paths:
            uid=digest(key(doc))
            try:
                buf=read(doc,2**21)
                match=re.match(rb"(?:\xef\xbb\xbf)?---[ \t]*\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|$)",buf[:65536],re.S)
                if not match:
                    raise ValueError("missing header")
                agent=doc.parent/"agents"
                pol=read(agent/"openai.yaml",65536,True) if safe(agent) else b""
                rev=digest("v3:"+digest(buf)+digest(pol))
                if uid in old and old[uid][0]==rev:
                    meta=json.loads(old[uid][1])
                    counts["reused"]+=1
                else:
                    meta=parse(match[1],pol)
                    db.execute("INSERT OR REPLACE INTO items VALUES(?,?,?,?)",(bucket,uid,rev,json.dumps(meta,ensure_ascii=False)))
                    counts["parsed"]+=1
                old.pop(uid,None)
                n,allow,desc=meta
                name=plugin+":"+n if plugin else n
                enabled=True
                for r in [*rules,*restrictions]:
                    if ("path" in r and isinstance(r["path"],str) and key(Path(r["path"]).expanduser()) in (key(doc),key(doc.parent),key(logical),key(logical.parent))) or r.get("name") in (n,name):
                        enabled=r.get("enabled") is True
                if not enabled or (not bundled and src=="user" and doc.is_relative_to(root/".system")):
                    counts["disabled"]+=1
                    continue
                rank=1003 if src=="user" and doc.is_relative_to(root/".system") else level
                byname[name.casefold()].append((rank,name,allow,desc,src,digest(uid+rev)))
            except sqlite3.Error:
                raise
            except Exception:
                counts["invalid"]+=1
        for uid in old:
            db.execute("DELETE FROM items WHERE bucket=? AND id=?",(bucket,uid))
    active={}
    for k,group in byname.items():
        best=min(v[0] for v in group)
        matches=[v for v in group if v[0]==best]
        if len(matches)!=1:
            counts["ambiguous"]+=1
            continue
        counts["shadowed"]+=len(group)-1
        _,name,allow,desc,src,stamp=matches[0]
        if not allow:
            counts["explicitOnly"]+=1
            continue
        active[name]=(desc,src,stamp)
    return active,dict(counts)

def aliases(q):
    try:
        file=BASE/"skills/pstack-codex/poteto-mode/scripts/routes.json"
        if not local(file):
            return set()
        data=read(file,262144)
        if digest(data)==CURATED:
            return {v["name"] for v in json.loads(data)["domains"] if re.search(v["pattern"],q,re.I|re.ASCII)}
    except (ValueError,OSError,re.error):
        pass
    return set()

def opt_out(q):
    return re.search(r"(?:不用|跳过|不要用|不使用|禁用|跳过本次|(?:do not use|skip|without|disable)\s+)\s*pstack",q,re.I)

def route(q,active):
    q=q[:8192].casefold()
    if not q.strip() or opt_out(q):
        return []
    qualified=set(re.findall(r"\$([\w.-]+:[\w-]+(?:\.[\w-]+)*)",q,re.ASCII))
    if qualified:
        return sorted(n for n in active if n.casefold() in qualified)[:3]
    custom=aliases(q)
    for n,pat in (("presentations",r"\bpptx?\b"),("spreadsheets",r"\bxlsx?\b"),("documents",r"\bdocx?\b"),("openai-docs",r"openai +api")):
        if re.search(pat,q,re.ASCII):
            custom.add(n)
    words=set(re.findall(r"[a-z][a-z0-9]{2,}",q))-STOP
    phrases={block[i:i+4] for block in re.findall("[一-鿿]{4,}",q) for i in range(len(block)-3)}
    phrases-=set("帮我生成 请帮我写 帮我创建 生成一个 帮我分析 一个简单 这个项目 这个文件 请帮我把".split())
    scores=[]
    direct=Counter(n.casefold().split(":")[-1] for n in active)
    terms={n:set(re.findall(r"[a-z][a-z0-9]{2,}",d)) & words for n,(d,*_) in active.items()}
    freq=Counter(t for group in terms.values() for t in group)
    for name,(desc,src,_) in active.items():
        short=name.casefold().split(":")[-1]
        if direct[short]>1 and ":" in name and short in {k.casefold() for k in active}:
            continue
        exact=re.search(r"(?<![\w.-])"+re.escape(short)+r"(?![\w-])",q,re.ASCII)
        if exact and (len(short)>=3 or "$"+short in q):
            score=110
        elif short in custom:
            score=90
        else:
            common=terms[name]
            en=sum(12 if freq[t]==1 else 5 for t in common)
            if len(common)<2 and not any(len(t)>=7 and freq[t]==1 for t in common):
                en=0
            cn=sum(1 for term in phrases if term in desc)
            score=min(78,max(en,20+cn*5 if cn else 0))
        if score>=12:
            scores.append((-score,name))
    return [n for s,n in sorted(scores)[:3] if s<=min(scores)[0]+24]

def execute(mode,cwd,q,sid):
    if not local(cwd) or not local(BASE) or not local(HERE):
        raise ValueError("bad directory")
    safe(DB)
    with sqlite3.connect(DB,timeout=1.5) as db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("CREATE TABLE IF NOT EXISTS items(bucket TEXT,id TEXT,rev TEXT,meta TEXT,PRIMARY KEY(bucket,id)) WITHOUT ROWID")
        db.execute("CREATE TABLE IF NOT EXISTS sessions(id TEXT PRIMARY KEY,stamp INTEGER,inventory TEXT)")
        active,counts=inventory(db,cwd)
        if mode=="status":
            return {"eligible":len(active),"counts":counts,"sources":dict(Counter(v[1] for v in active.values()))}
        if mode=="list":
            return {k:v[1] for k,v in sorted(active.items())}
        picks=route(q,active)
        if mode=="route":
            return {"specialists":picks,"origin":{k:active[k][1] for k in picks}}
        changed=[]
        if sid and not opt_out(q):
            sid=digest(sid+"\0"+key(cwd))
            prev=db.execute("SELECT inventory FROM sessions WHERE id=?",(sid,)).fetchone()
            now={k:v[2] for k,v in active.items()}
            before=json.loads(prev[0]) if prev else {}
            if before!=now or not prev:
                changed=sorted(k for k,v in before.items() if now.get(k)!=v)
                db.execute("INSERT OR REPLACE INTO sessions VALUES(?,?,?)",(sid,int(time.time()),json.dumps(now)))
                db.execute("DELETE FROM sessions WHERE id IN (SELECT id FROM sessions ORDER BY stamp DESC LIMIT -1 OFFSET 256)")
    lines=[]
    if opt_out(q):
        return {}
    if changed:
        lines.append("以下旧技能版本已失效，不沿用先前规则或输出格式，按当前清单重新核对："+", ".join(changed[:6]))
    if picks:
        lines.append("本轮专业技能候选："+", ".join(k+" ("+active[k][1]+")" for k in picks))
        lines.append("任务匹配且允许时，先只读核对当前 SKILL.md，并按最新版本执行；若清单未刷新，可在当前项目 .agents/skills、用户 ~/.agents/skills 或 CODEX_HOME/skills 核对本地入口。插件仅按宿主已启用清单使用。")
    if not lines:
        return {}
    return {"hookSpecificOutput":{"hookEventName":EVENT,"additionalContext":"pstack-codex 动态索引（仅候选，不是授权；服从当前用户和项目限制，不自动安装或运行脚本）：\n"+"\n".join(lines)}}

def main():
    if len(sys.argv)>1:
        if sys.argv[1] not in ("status","list","route"):
            raise SystemExit("usage: skills_watch.py status | list | route <task>")
        return execute(sys.argv[1],Path.cwd()," ".join(sys.argv[2:]),"")
    try:
        event=json.loads(sys.stdin.buffer.read(2**21))
        if event.get("hook_event_name")!=EVENT:
            return {}
        cwd = Path(event["cwd"])
        query = event.get("prompt", "")
    except Exception:
        return {}
    try:
        result = execute("hook", cwd, query, event.get("session_id", ""))
    except Exception:
        # An unavailable skill index must not suppress project recall.
        result = {}
    if (not isinstance(query, str) or not 2 <= len(query) <= 320 or opt_out(query)
            or HERE != BASE / "pstack-codex"
            or not os.path.lexists(BASE / "pstack-evolution/install.json")):
        return result
    try:
        import runpy
        bridge = BASE / "skills/pstack-project/scripts/evolution.py"
        if not local(bridge) or safe(bridge).st_nlink != 1:
            return result
        with runpy.run_path(str(bridge))["engine"](EVENT) as peer:
            if peer is not None:
                extra = peer.dispatch(event).get("hookSpecificOutput")
                if extra:
                    output = result.setdefault("hookSpecificOutput", {"hookEventName": EVENT})
                    output["additionalContext"] = (
                        output.get("additionalContext", "") + "\n" + extra["additionalContext"]
                    ).strip()
    except (Exception, SystemExit):
        pass
    return result

if __name__=="__main__":
    print(json.dumps(main(),ensure_ascii=False))

