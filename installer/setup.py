"""pstack-codex Windows offline installer. Per user; no service, PATH edit or trust transfer."""
from pathlib import Path,PurePosixPath
import sys,os,hashlib,json,tomllib,uuid,datetime,re,stat,tempfile
PKG=Path(__file__).resolve().parent
REL='pstack-win-1'
START='<!-- pstack-windows:managed:1 -->'
END='<!-- /pstack-windows:managed:1 -->'
HOOKS=[('UserPromptSubmit','agents_watch.py',4),('UserPromptSubmit','skills_watch.py',6),('Stop','memory_watch.py',5)]
def fail(s):raise ValueError(s)
def need(ok,s):
 if not ok:fail(s)
def digest(data):return hashlib.sha256(data).hexdigest()
def pairs(items):
 d=dict(items);need(len(d)==len(items),'JSON 中有重复键，已停止。');return d
def parse(raw):
 return json.loads(raw.decode('utf-8-sig'),object_pairs_hook=pairs,parse_constant=lambda x:fail('JSON 非法常量'))
def encode(obj):
 return (json.dumps(obj,ensure_ascii=False,indent=2)+'\n').encode()
def quote(p):return "'"+str(p).replace("'","''")+"'"
def safe(p):
 for q in (*reversed(p.parents),p):
  try:s=q.lstat()
  except FileNotFoundError:break
  need(not (getattr(s,'st_file_attributes',0)&0x400 or stat.S_ISLNK(s.st_mode)),'拒绝链接或重解析点：'+str(q))
  if q!=p:need(stat.S_ISDIR(s.st_mode),'上级路径不是目录：'+str(q))
  elif not stat.S_ISDIR(s.st_mode):need(stat.S_ISREG(s.st_mode) and s.st_nlink==1,'不支持硬链接或特殊文件：'+str(q))
 return p
def read(p):
 safe(p)
 if not p.exists():return None
 need(p.is_file(),'应为文件：'+str(p));return p.read_bytes()
def verify_source():
 raw=(PKG/'manifest.json').read_bytes();m=parse(raw)
 need(m.get('id')==REL,'清单版本不匹配。')
 files=m['files']
 need(set(files)=={p.relative_to(PKG).as_posix() for p in (PKG/'payload').rglob('*') if p.is_file()}|{'rules.md','setup.py','Install.cmd','Check.cmd','Uninstall.cmd','Upgrade.cmd','Rollback.cmd','VENDOR.txt','README.md'},'解压不完整或包含意外文件。')
 for k,v in files.items():
  need('..' not in PurePosixPath(k).parts and ':' not in k and '\\' not in k and not k.startswith('/'),'清单路径不安全。')
  p=PKG/k
  need(not p.is_symlink() and digest(p.read_bytes())==v,'文件校验失败：'+k)
 return files,digest(raw),m["version"]
def home():
 raw=os.environ.get('CODEX_HOME') or str(Path.home()/'.codex')
 p=Path(raw)
 need(p.is_absolute() and '..' not in p.parts and not str(p).startswith('\\\\') and len(p.parts)>1,'仅支持本机绝对路径的 CODEX_HOME。')
 need(not any(x in raw for x in '\n\r“”‘’\x00'),'路径中有不安全字符。')
 safe(p);need(not p.exists() or p.is_dir(),'目标不是目录。')
 need(not PKG.is_relative_to(p) and not p.is_relative_to(PKG),'请把安装包解压到 Codex 配置目录以外。')
 return p
def render(home,files):
 root=home/'pstack-codex'
 py=root/'rt/py/python.exe';node=root/'rt/node/node.exe'
 out={}
 for k in files:
  if not k.startswith('payload/'):continue
  rel=k.removeprefix('payload/')
  need(rel.startswith(('skills/pstack-codex/','skills/pstack-project/','agents/pstack_','pstack-codex/')),'非发行路径')
  src=PKG/k;dst=home/rel
  need(len(str(dst))<250,'安装路径过长，请改用较短的 CODEX_HOME。')
  b=src.read_bytes()
  if rel.endswith('.md'):
   b=b.replace(b'@@PYTHON_PS@@',quote(py).encode()).replace(b'@@NODE_PS@@',quote(node).encode())
  out[dst]=b
 spec={}
 for event,name,duration in HOOKS:
  cmd='& '+quote(py)+' -I -S -B -X utf8 '+quote(root/name)
  spec.setdefault(event,[]).append(dict(type='command',command=cmd,timeout=duration))
 rules=(PKG/'rules.md').read_text('utf-8-sig').strip()
 block=START+'\n'+rules+'\n'+END
 return out,spec,block
def config_preflight(h):
 cfg=read(h/'config.toml')
 t={} if cfg is None else tomllib.loads(cfg.decode('utf-8-sig'))
 for part in [t,*t.get('profiles',{}).values()]:
  if not isinstance(part,dict):continue
  if part.get('features',{}).get('hooks') is False:fail('现有配置显式关闭 hooks，未擅自打开。')
  if {'pstack_worker','pstack_comment_reviewer'} & set(part.get('agents',{})):fail('已有同名代理配置，已停止。')
  if any(name in str({k:v for k,v in part.get('hooks',{}).items() if k!='state'}).lower() for _,name,_ in HOOKS):fail('已有 pstack 内联钩子，已停止。')
 if read(h/'AGENTS.override.md'):fail('全局 AGENTS.override.md 可能遮盖分流规则，已停止。')
def merge_rules(raw,block,adding):
 data=raw or b''
 content=data.decode('utf-8-sig')
 if adding:
  need('pstack-codex:auto:' not in content and START not in content and END not in content,'已存在 pstack 规则，拒绝覆盖。')
  nl='\r\n' if '\r\n' in content else '\n'
  return data+(('' if not content else nl+nl)+block+nl).replace('\r\n','\n').replace('\n',nl).encode()
 norm=content.replace('\r\n','\n')
 need(norm.count(block)==1 and norm.count(START)==1 and norm.count(END)==1,'安装的规则块已变更，请先人工核对。')
 i=content.index(START);j=content.index(END)+len(END)
 if content[j:].startswith('\r\n'):j+=2
 elif content[j:].startswith('\n'):j+=1
 return (b'\xef\xbb\xbf' if data.startswith(b'\xef\xbb\xbf') else b'')+(content[:i]+content[j:]).encode()
def merge_hooks(raw,spec,adding):
 obj=parse(raw) if raw is not None else {}
 need(isinstance(obj,dict) and isinstance(obj.setdefault('hooks',{}),dict),'hooks.json 结构不兼容。')
 groups=obj['hooks']
 for ev,items in spec.items():
  arr=groups.setdefault(ev,[])
  need(isinstance(arr,list) and all(isinstance(t,dict) and isinstance(t.get('hooks'),list) for t in arr),'现有钩子分组不兼容。')
  group={'hooks':items}
  if adding:
   need(not any(it['command'].lower() in str(arr).lower() for it in items),'检测到重复命令。')
   need(not any(n in str(arr).lower() for _,n,_ in HOOKS),'已存在同名钩子，拒绝重复注册。')
   arr.append(group)
  else:
   need(arr.count(group)==1,'安装的钩子已变更，拒绝覆盖。')
   arr.remove(group)
   if not arr:del groups[ev]
 return encode(obj)
def stamp():
 return REL+'-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:10]
def same(p,b):
 if b is None:return not p.exists()
 return p.is_file() and p.stat().st_size==len(b) and digest(p.read_bytes())==digest(b)
def replace(p,b):
 safe(p)
 if b is None:p.unlink();return
 fd,n=tempfile.mkstemp(prefix='.pstk-',dir=p.parent)
 try:
  with os.fdopen(fd,'wb') as f:f.write(b);f.flush();os.fsync(f.fileno())
  os.replace(n,p)
 finally:Path(n).unlink(missing_ok=True)

RECEIPT = "pstack-codex/.pstack-win-v1.json"
PENDING = "pstack-codex/setup-pending.json"
LAST = "pstack-codex/setup-state.json"
PEER = "pstack-evolution/install.json"
BRIDGE = "skills/pstack-project/scripts/evolution.py"
# Original 1.0.1 and 1.0.2 receipts recorded only the manifest digest.
# Pin the complete pre-render payload hash so upgraded skills cannot hide local edits.
LEGACY = {
    "0d17c4dc1f060a024cd6264754010f97fd3fe0f3a480d6f7835d7b6301932cda":
    "c23020e108bdc6b5b62d7f55b91cfeb43b15cd1717f9cbc312a836ca6359e0e5",
    "8f1c58f21739bf0a8eaf72cb20392e0105b6ff9c660adbd8513f0719176bba54":
    "8eb5644fd967d44d723d7cb8d1707707c3f784bbfb8d78627a14cac56a55fe70",
}
LEGACY_RULES = "a148e56b451d110a8dab9e1eef8867ce7a89d7b96700b00bb0444229944a551e"


def fingerprint(data):
    return digest(data) if data is not None else None


def relative(home, path):
    return path.relative_to(home).as_posix()


def backup_folder(home, key):
    need(re.fullmatch(r"pstack-win-1-\d{8}-\d{6}-[0-9a-f]{10}", key), "Invalid backup key")
    return safe(home / "backups" / key)


def peer_enabled(home):
    raw = read(home / PEER)
    if raw is None:
        return False
    rec = parse(raw)
    if "integration" not in rec:
        return False
    need(type(rec["integration"]) is int and rec["integration"] == 1 and len(raw) <= 2_000_000,
         "Incompatible pstack-evolution")
    files = rec["files"]
    need({"pstack-evolution/runtime/hook.py", "pstack-evolution/runtime/memory.py",
          "pstack-evolution/rt/python.exe", "skills/pstack-evolution/SKILL.md"} <= files.keys(),
         "Incomplete pstack-evolution receipt")
    for name, expected in files.items():
        need(name == "skills/pstack-evolution/SKILL.md"
             or re.fullmatch(r"pstack-evolution/(rt|runtime)/[a-zA-Z0-9_.-]+", name),
             "Invalid pstack-evolution path")
        data = read(home / name)
        need(data is not None and digest(data) == expected, "Changed peer file: " + name)
    return True


def peer_groups(home, raw, action):
    obj = parse(raw) if raw is not None else {}
    root = home / "pstack-evolution"
    cmd = "& " + quote(root / "rt/python.exe") + " -I -S -B -X utf8 " + quote(root / "runtime/hook.py")
    group = {"hooks": [{"type": "command", "command": cmd, "timeout": 8}]}
    groups = obj.setdefault("hooks", {})
    for event in ("UserPromptSubmit", "Stop"):
        items = groups.setdefault(event, [])
        if action == "remove":
            need(items.count(group) == 1, "Changed or missing evolution hook")
            items.remove(group)
        need(not any("pstack-evolution/runtime/hook.py" in str(item.get("command", "")).lower().replace("\\", "/")
                     for row in items for item in row["hooks"]), "Unexpected evolution hook")
        if action == "restore":
            items.append(group)
        if not items:
            del groups[event]
    return encode(obj)


def original_hooks(home, raw, reduced):
    # Prefer the exact pre-install bytes only when no unrelated registrations would change.
    peer = parse(read(home / PEER))
    if digest(raw) == peer["registered"]:
        old = bytes.fromhex(peer["original"]) if peer["original"] is not None else None
        if equivalent(old, reduced):
            return old
    return reduced


def equivalent(left, right):
    def normalized(data):
        obj = {} if data is None else parse(data)
        if obj.get("hooks") == {}:
            del obj["hooks"]
        return obj
    return normalized(left) == normalized(right)


def verify_legacy(home, old, rec, rules):
    files = {}
    root = home / "pstack-codex/rt"
    py = quote(root / "py/python.exe").encode()
    node = quote(root / "node/node.exe").encode()
    for path, data in old.items():
        name = relative(home, path)
        if name == BRIDGE:
            need(data is None, "Occupied bridge path")
            continue
        need(data is not None, "Missing legacy file: " + name)
        if name.endswith(".md"):
            data = data.replace(py, b"@@PYTHON_PS@@").replace(node, b"@@NODE_PS@@")
        files[name] = digest(data)
    need(digest(json.dumps(files, sort_keys=True).encode()) == LEGACY.get(rec["release"]),
         "Unknown or modified legacy installation")
    text = rules.decode("utf-8-sig").replace("\r\n", "\n")
    block = text[text.index(START):text.index(END) + len(END)]
    need(digest(block.encode()) == LEGACY_RULES, "Legacy rule block edited")
    return block


def original_doc(home, rec, name):
    if "original" in rec:
        value = rec["original"][name]
        return None if value is None else bytes.fromhex(value)
    expected = rec["docs"][name]["before"]
    data = read(backup_folder(home, rec["backup"]) / name) if expected else None
    need(fingerprint(data) == expected, "Original backup changed: " + name)
    return data


def prune_empty(home, paths):
    folders = {p for path in paths for p in path.parents if p.is_relative_to(home)
               and len(p.relative_to(home).parts) >= 2}
    for folder in sorted(folders, key=lambda p: -len(p.parts)):
        try:
            safe(folder).rmdir()
        except OSError:
            pass


def apply(home, plan, completed):
    for path, (before, after) in plan.items():
        need(same(safe(path), before), "Concurrent edit: " + str(path))
        if before == after:
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        replace(path, after)
        completed.append(path)
        need(same(safe(path), after), "Write failed: " + str(path))


def transact(h, plan, backup):
    pending = h / PENDING
    state = h / LAST
    previous = read(state)
    if previous is not None:
        backup_folder(h, parse(previous)["last"])
    safe(backup).mkdir(parents=True)
    entries = {}
    for path, (before, after) in plan.items():
        name = relative(h, path)
        need(same(safe(path), before), "Concurrent edit: " + name)
        entries[name] = [fingerprint(before), fingerprint(after)]
        if before != after and before is not None:
            saved = safe(backup / name)
            saved.parent.mkdir(parents=True, exist_ok=True)
            replace(saved, before)
            need(same(saved, before), "Backup verification failed")
    journal = encode({"files": entries, "peer": fingerprint(read(h / PEER)),
                      "previous": None if previous is None else previous.hex()})
    replace(backup / "index.json", journal)
    pending.parent.mkdir(parents=True, exist_ok=True)
    replace(pending, encode({"key": backup.name, "digest": digest(journal)}))
    completed = []
    try:
        apply(h, plan, completed)
        replace(state, encode({"last": backup.name, "digest": digest(journal)}))
        pending.unlink()
    except BaseException:
        for path in reversed(completed):
            before, after = plan[path]
            need(same(safe(path), after), "External edit, preserve backup " + str(backup))
            replace(path, before)
        if read(state) != previous:
            replace(state, previous)
        pending.unlink()
        prune_empty(h, completed)
        raise
    prune_empty(h, [p for p in completed if plan[p][1] is None])


def rollback(home, allowed, pending):
    reference = parse(pending or read(home / LAST) or b"{}")
    backup = backup_folder(home, reference.get("key" if pending else "last", ""))
    raw = read(backup / "index.json")
    need(fingerprint(raw) == reference["digest"], "Backup index changed")
    index = parse(raw)
    need(index["peer"] == fingerprint(read(home / PEER)), "Peer changed. Undo its change first.")
    plan = {}
    for name, (before, after) in index["files"].items():
        path = home / name
        need(path in allowed and name == relative(home, path), "Unexpected backup file")
        data = read(path)
        if pending and fingerprint(data) == before:
            continue
        need(fingerprint(data) == after, "File changed since backup: " + name)
        restored = data if before == after else (read(backup / name) if before else None)
        need(fingerprint(restored) == before, "Backup changed: " + name)
        plan[path] = data, restored
    if pending:
        apply(home, plan, [])
        previous = index["previous"]
        if previous is not None or (home / LAST).exists():
            replace(home / LAST, bytes.fromhex(previous) if previous is not None else None)
        (home / PENDING).unlink()
        prune_empty(home, [p for p in plan if plan[p][1] is None])
    else:
        transact(home, plan, backup_folder(home, stamp()))
    print("Recovered interrupted setup" if pending else "Rollback complete")


def manage(h, action):
    files, release, version = verify_source()
    payload, spec, block = render(h, files)
    receipt = h / RECEIPT
    rules = h / "AGENTS.md"
    hooks = h / "hooks.json"
    pending = read(h / PENDING)
    peer = peer_enabled(h)
    if action == "rollback":
        rollback(h, set(payload) | {receipt, rules, hooks}, pending)
        return
    need(pending is None, "Interrupted setup. Run Rollback.cmd")
    if action != "uninstall":
        config_preflight(h)
    existing = read(receipt)
    old_rules = read(rules)
    old_hooks = read(hooks)
    old = {path: read(path) for path in payload}
    if existing is None:
        need(action == "install", "No managed installation")
        for folder in ("skills/pstack-codex", "skills/pstack-project", "pstack-codex/rt"):
            need(not safe(h / folder).exists(), "Occupied folder: " + folder)
        need(all(v is None for v in old.values()), "Existing component")
        original_rules = old_rules
        original = old_hooks
        if peer:
            original = original_hooks(h, old_hooks, peer_groups(h, old_hooks, "remove"))
        new_rules = merge_rules(old_rules, block, True)
        new_hooks = merge_hooks(original, spec, True)
    else:
        rec = parse(existing)
        legacy = rec["release"] in LEGACY
        if legacy:
            need(action == "upgrade", "Run Upgrade.cmd first")
            previous_block = verify_legacy(h, old, rec, old_rules)
        else:
            need(rec.get("integration") == 1, "Unknown installation")
            previous_block = rec["rules"]
            expected = {relative(h, p): fingerprint(v) for p, v in old.items()}
            need(rec["files"] == expected, "Changed or missing installed component")
        reduced_rules = merge_rules(old_rules, previous_block, False)
        reduced_hooks = merge_hooks(old_hooks, spec, False)
        if peer and not legacy:
            peer_groups(h, old_hooks, "check")
        original_rules = original_doc(h, rec, rules.name)
        original = original_doc(h, rec, hooks.name)
        if action == "uninstall":
            if digest(old_rules) == rec["registered"]:
                reduced_rules = original_rules
            if peer:
                reduced_hooks = peer_groups(h, reduced_hooks, "restore")
            if equivalent(original, reduced_hooks):
                reduced_hooks = original
            plan = {hooks: (old_hooks, reduced_hooks), rules: (old_rules, reduced_rules)}
            plan.update({path: (data, None) for path, data in old.items()})
            plan[receipt] = existing, None
            transact(h, plan, backup_folder(h, stamp()))
            print("Uninstalled. Kept local data and backups.")
            return
        if rec["release"] == release:
            print("Verified", version, "integrated" if peer else "standalone")
            return
        need(action == "upgrade", "Use Upgrade.cmd")
        if not legacy:
            need(tuple(map(int, version.split("."))) > tuple(map(int, rec["version"].split("."))),
                 "Use a newer upgrade package")
        new_hooks = peer_groups(h, old_hooks, "remove") if peer and legacy else old_hooks
        nl = b"\r\n" if b"\r\n" in old_rules else b"\n"
        new_rules = old_rules.replace(previous_block.encode().replace(b"\n", nl),
                                      block.encode().replace(b"\n", nl), 1)
        merge_rules(new_rules, block, False)
        if legacy and digest(old_rules) != rec["docs"][rules.name]["after"] or (
                not legacy and digest(old_rules) != rec["registered"]):
            original_rules = reduced_rules
    # A legacy installation may have backed up Evolution's standalone
    # registrations. Keep the original user bytes for either removal order.
    peer_data = read(h / PEER)
    if original and peer_data is not None:
        peer_meta = parse(peer_data)
        if "original" in peer_meta:
            prior = bytes.fromhex(peer_meta["original"]) if peer_meta["original"] is not None else None
            if equivalent(original, peer_groups(h, prior, "restore")):
                original = prior
    rec = dict(integration=1, version=version, release=release, rules=block,
               files={relative(h, p): digest(v) for p, v in payload.items()},
               original={rules.name: original_rules.hex() if original_rules is not None else None,
                         hooks.name: original.hex() if original is not None else None},
               registered=digest(new_rules))
    plan = {path: (old[path], data) for path, data in payload.items()}
    plan[rules] = old_rules, new_rules
    plan[hooks] = old_hooks, new_hooks
    record = encode(rec)
    need(len(record) <= 2_000_000, "Combined installation receipt too large")
    plan[receipt] = existing, record
    transact(h, plan, backup_folder(h, stamp()))
    print("Installed", version, "integrated" if peer else "standalone")


def main(action):
    import msvcrt
    need(action in ("install", "check", "upgrade", "uninstall", "rollback"), "Unknown action")
    h = home()
    print("CODEX_HOME", h)
    lock = safe(h / "pstack-evolution/setup.lock")
    lock.parent.mkdir(parents=True, exist_ok=True)
    with lock.open("a+b") as stream:
        stream.seek(0)
        msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
        state = parse(read(h / "pstack-evolution/setup-state.json") or b"{}")
        need(not state.get("pending"), "Run pstack-evolution Rollback.cmd first")
        manage(h, action)
    print("Restart Codex and verify trust in /hooks.")


if __name__ == "__main__":
    try:
        main(sys.argv[1])
    except Exception as exc:
        print("Setup stopped:", type(exc).__name__, str(exc)[:400], file=sys.stderr)
        sys.exit(1)
