"""pstack-codex Memory Watch. Stop guard; never execute/log transcript data."""
import sys
import time
LIMIT = 1024 * 1024
SIGNALS = ('修复|修好|修正|解决|改为|已改|fixed|resolved|corrected', '通过|全过|复测|测试|验证|passed|green')

def certainly_idle(raw):
    # Only reject when a mandatory literal is absent even from the entire envelope.
    # Escapes, alternative encodings and the extra Unicode equivalents of re.I must take the full path.
    if b'\\u' in raw or b'\x00' in raw or not raw.startswith(b'{'):
        return False
    text=raw.decode('utf-8')
    if any(c in text for c in 'İıſK'):
        return False
    lower=text.lower()
    if all(any(term in lower for term in group.split('|')) for group in SIGNALS):
        return False
    # Explicit diagnostic sessions must still enter the normal instrumentation.
    if sys.platform!='win32' or '\\' not in __file__:
        return False
    import nt
    base = __file__.rsplit('\\', 1)[0]
    try:
        nt.lstat(base + r'\..\pstack-evolution\install.json')
        # Structured test evidence can be decisive even with a terse reply.
        return False
    except FileNotFoundError:
        pass
    with nt.scandir(base) as entries:
        return not any(f.name.lower().startswith('.watch-') and f.name.lower().endswith('.bench') for f in entries)

if __name__=='__main__':
    try:
        RAW=sys.stdin.buffer.read(LIMIT)
    except Exception:
        RAW=b''
    try:
        idle=certainly_idle(RAW)
    except Exception:
        idle=False
    if idle:
        print('{}')
        sys.exit(0)

import os
import json
import re

START = time.perf_counter()
BASE = os.path.dirname(os.path.abspath(__file__))

UUID = re.compile(r'[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}')
REASON = ('Memory Watch：仅核对刚完成的原任务是否漏记。遵守原要求、项目约束及禁记/只读/敏感限制；'
          '仅当同一项目已复现并修复、同例通过、有可复用且不重复的新经验，按 pstack-project 规程最多保存一条并核实。'
          '不改项目、不重跑测试、不扩权，不确定就跳过。仅简述结果。')
VETO = re.compile(r'只读|只分析|不要改|不改文件|临时任务|禁记|不留痕|敏感|(?:不|禁|勿|无需|别|无|跳过|禁止).{0,14}(?:记忆|记住|记录|保存|存储|落盘|写入|留存|总结|经验|pstack)|read.only|(?:never|not|no|don.t|skip|disable|without|avoid|forbid).{0,30}(?:save|memor|stor|persist|record|remember|pstack|lesson)',re.I)
TEST = re.compile(r'(?<![\w./:-])(?:[\w.:/-]+/)?(?:[\w.-]+\.(?:test|spec)\.[cm]?js|(?:test[\w.-]*|[\w.-]+_test|checks)\.py)(?![\w.-])',re.I)

def in_place(cmd,cwd):
    from urllib.parse import unquote
    here=unquote(cwd).removeprefix('file:///').replace('\\','/').lower().rstrip('/')
    if re.search(r'(?:^|[;\n ])(?:set-location|push-location|cd|chdir)\s',cmd):
        return False
    for value in re.findall(r'''--(?:root|at)(?:=|\s+)("[^"]+"|'[^']+'|[^\s;]+)''',cmd):
        v=value.strip('"\'').replace('\\','/').rstrip('/')
        if v in ('.','$pwd','$pwd.path',here):
            continue
        if v=='$root' and re.search(r'\$root\s*=\s*(?:\(get-location\)\.path|\$pwd(?:\.path)?)\s*[;\n]',cmd):
            continue
        return False
    return bool(here)

def regular(path, directory=False):
    import stat
    s=os.lstat(path)
    if stat.S_ISLNK(s.st_mode) or getattr(s,'st_file_attributes',0)&1024:
        raise ValueError()
    if not (stat.S_ISDIR(s.st_mode) if directory else stat.S_ISREG(s.st_mode) and s.st_nlink==1):
        raise ValueError()
    return s

def events(path,sid,tid):
    from pathlib import Path
    home=Path(BASE).parent
    root=home/'sessions'
    if path.startswith('\\\\?\\') and len(path)>6 and path[5]==':':
        path=path[4:]
    p=Path(path)
    if p.parent==home/'archived_sessions' and not p.exists():
        date=re.fullmatch(r'rollout-(\d{4})-(\d\d)-(\d\d)T[0-9._-]+-'+re.escape(sid)+r'\.jsonl',p.name)
        if not date:
            return
        p=root.joinpath(*date.groups(),p.name)
    parts=p.relative_to(root).parts
    if len(parts)!=4 or not re.fullmatch(r'[0-9]{4}/[0-9]{2}/[0-9]{2}', '/'.join(parts[:3])):
        return
    if not re.fullmatch(r'rollout-[0-9T._-]{10,40}-'+re.escape(sid)+r'\.jsonl',p.name):
        return
    for folder in (home,root,*reversed(p.parents[:3])):
        regular(folder,True)
    s=regular(p)
    with p.open('rb') as f:
        if not os.path.samestat(s,os.fstat(f.fileno())):
            return
        f.seek(max(0,s.st_size-LIMIT))
        data=f.read(LIMIT)
    marker=tid.encode()
    rows=[]
    for line in reversed(data.split(b'\n')):
        if b'"event_msg"' not in line[:200]:
            continue
        if marker not in line[:650] and b'"task_started"' not in line[:300]:
            continue
        obj=json.loads(line)
        if obj.get('type')!='event_msg':
            continue
        payload=obj['payload']
        if payload.get('type')=='task_started':
            if payload.get('turn_id')==tid:
                yield from reversed(rows)
            return
        if payload.get('type')=='item_completed' and payload.get('turn_id')==tid and payload.get('thread_id')==sid:
            item=payload['item']
            if item.get('type') in ('CommandExecution','UserMessage','FunctionCallOutput','FileChange'):
                rows.append(item)

def classify(rows):
    failed=set()
    passed=False
    intent=False
    edited=False
    user=False
    place=None
    for i in rows:
        kind=i['type']
        if kind=='UserMessage' or (kind=='FunctionCallOutput' and i.get('name') in ('create_thread','send_message_to_thread')):
            user=True
            if VETO.search(json.dumps(i,ensure_ascii=False)):
                return 'disabled'
            continue
        if kind=='FileChange':
            passed=False
            edited=bool(failed) and i.get('status')=='completed'
            continue
        if kind!='CommandExecution':
            continue
        cmd=' '.join(i['command']).lower()
        out=i.get('aggregated_output') or ''
        memory='memory.py' in cmd
        if memory and (re.search(r'\b(save|forget|prune)\b',cmd) or '"changed":' in out):
            return 'handled' if i.get('exit_code')==0 and '"changed":' in out else 'attempted'
        recall=memory and re.search(r'\brecall\b',cmd) and '"hits":' in out
        write=bool(re.search(r'\b(set-content|copy-item|writealltext|write_text|write_bytes|copyfile|apply_patch|move-item|out-file)\b',cmd))
        tests=set(TEST.findall(cmd.replace('\\','/')))
        tests.update(re.findall(r'-m\s+unittest\s+(?:-[a-z]+\s+)*([\w.]+)',cmd))
        test=tests and re.search(r'python|py\.exe|(?:^|\s)py\s|verify\.py|unittest|--test|\$py|\$v\b',cmd)
        if not (write or recall or test):
            continue
        cwd=i.get('cwd')
        if not cwd or (place and place!=cwd) or not in_place(cmd,cwd):
            return 'ambiguous'
        place=cwd
        if recall and i.get('exit_code')==0:
            intent=True
        if write:
            passed=False
            edited=bool(failed) and i.get('exit_code')==0
        if not test:
            continue
        red=bool(re.search(r'FAILED \(.*(?:failures|errors)=[1-9]|[1-9]\d* failed\b|^# fail [1-9]',out,re.M))
        green=bool(re.search(r'Ran [1-9]\d* tests? in [^\r\n]+\s+OK\s*(?:\r?\n|$)|[1-9]\d* passed\b',out))
        node=dict(re.findall(r'^# (tests|pass|fail|skipped|cancelled|todo) (\d+)\s*$',out,re.M))
        if node and node.get('tests')==node.get('pass') and node.get('pass','0')!='0' and node.get('fail')=='0':
            green=True
        for line in out.splitlines():
            if not line.startswith('{"status"') or '"results"' not in line:
                continue
            report=json.loads(line)
            tests_seen=report.get('results') or []
            if report.get('status')=='FAIL' and tests_seen:
                red=True
            elif report.get('status')=='PASS' and tests_seen and report.get('not_run')==0 and all(
                x.get('status')=='PASS' and x.get('exit')==0 and x.get('tests',0)>0 and not x.get('ignored') for x in tests_seen):
                green=True
        if red:
            failed=tests
            passed=edited=False
        elif i.get('exit_code')!=0 or re.search(r'(?:[1-9]\d* skipped|skipped=[1-9]|^# (skipped|todo|cancelled) [1-9]|"status":"UNKNOWN")',out,re.M):
            passed=False
        elif green and edited and tests & failed:
            passed=True
    if not user or not intent or not passed or not edited:
        return 'insufficient'
    return 'review'

def once(sid,tid):
    import sqlite3
    import hashlib
    name=os.path.join(BASE,'memory-watch.guard')
    for p in (name,name+'-journal',name+'-wal',name+'-shm'):
        if os.path.lexists(p):
            regular(p)
    db=sqlite3.connect(name,timeout=.08)
    try:
        with db:
            db.execute('create table if not exists seen(k blob primary key, ts integer not null)')
            now=int(time.time())
            db.execute('delete from seen where ts < ?', (now-7*86400,))
            return db.execute('insert or ignore into seen values(?,?)',(hashlib.sha256((sid+tid).encode()).digest(),now)).rowcount==1
    finally:
        db.close()

def check(d):
    sid=d.get('session_id','')
    tid=d.get('turn_id','')
    if d.get('hook_event_name')!='Stop' or not UUID.fullmatch(sid) or not UUID.fullmatch(tid):
        return 'invalid'
    if d.get('stop_hook_active') is not False or d.get('permission_mode')=='plan':
        return 'guard'
    msg=d.get('last_assistant_message') or ''
    if not isinstance(msg,str) or len(msg)>32768 or not re.search(SIGNALS[0],msg,re.I) or not re.search(SIGNALS[1],msg,re.I):
        return 'idle'
    if VETO.search(msg) or re.search(r'未修复|未解决|未通过|尚未|未验证|unresolved',msg,re.I):
        return 'skip'
    if not d.get('transcript_path'):
        return 'no-evidence'
    action=classify(events(d['transcript_path'],sid,tid))
    if action=='review' and not once(sid,tid):
        return 'repeat'
    return action

def measure(d,action):
    # A local, pre-created, single-session performance sink only. Absent in normal use.
    sid=d.get('session_id','')
    if not UUID.fullmatch(sid):
        return
    path=os.path.join(BASE,'.watch-'+sid+'.bench')
    if not os.path.isfile(path):
        return
    s=regular(path)
    if s.st_size>=4096 or abs(time.time()-s.st_mtime)>3600:
        return
    with open(path,'r+b') as f:
        if not os.path.samestat(s,os.fstat(f.fileno())):
            return
        f.seek(0,2)
        f.write(('%s %.3f\n'%(action,(time.perf_counter()-START)*1000)).encode('ascii'))

def capture(d):
    if (d.get("hook_event_name") != "Stop" or d.get("stop_hook_active") is not False
            or not d.get("transcript_path") or d.get("permission_mode") == "plan"):
        return None
    from pathlib import Path
    home = Path(BASE).parent
    if not os.path.lexists(home / "pstack-evolution/install.json"):
        return None
    import runpy
    bridge = home / "skills/pstack-project/scripts/evolution.py"
    for folder in reversed(bridge.parents):
        regular(folder, directory=True)
    regular(bridge)
    with runpy.run_path(str(bridge))["engine"]("Stop") as peer:
        if peer is None:
            return None
        cwd = Path(d["cwd"])
        if not cwd.is_absolute() or str(cwd).startswith("\\"):
            return None
        result = peer.stop(d, cwd)
    if not result:
        return None
    if result.get("state") in ("duplicate", "conflict", "retired", "skipped"):
        return result["state"]
    if result.get("merged"):
        return "merged"
    if result.get("state") == "active" and result.get("ref") and result.get("changed") is True:
        return "stored"
    return "unchanged"


def main():
    d={}
    action='unknown'
    try:
        d=json.loads(RAW if __name__=='__main__' else sys.stdin.buffer.read(LIMIT))
        try:
            action = capture(d)
        except (Exception, SystemExit):
            action = None
        if action is None:
            action = check(d)
    except Exception as e:
        action="unavailable-"+type(e).__name__
    try:
        measure(d,action)
    except Exception:
        pass
    print(json.dumps({'decision':'block','reason':REASON} if action=='review' else {}))

if __name__=='__main__':
    main()

