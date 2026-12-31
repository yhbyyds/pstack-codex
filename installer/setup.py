"""pstack-codex Windows offline installer. Per user; no service, PATH edit or trust transfer."""
from pathlib import Path,PurePosixPath
import sys,os,hashlib,json,tomllib,uuid,datetime,subprocess,re,stat,shutil,tempfile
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
 need(set(files)=={p.relative_to(PKG).as_posix() for p in (PKG/'payload').rglob('*') if p.is_file()}|{'rules.md','setup.py','Install.cmd','Check.cmd','Uninstall.cmd','VENDOR.txt','README.md'},'解压不完整或包含意外文件。')
 for k,v in files.items():
  need('..' not in PurePosixPath(k).parts and ':' not in k and '\\' not in k and not k.startswith('/'),'清单路径不安全。')
  p=PKG/k
  need(not p.is_symlink() and digest(p.read_bytes())==v,'文件校验失败：'+k)
 return files,digest(raw)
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
  if any(name in str(part.get('hooks',{})).lower() for _,name,_ in HOOKS):fail('已有 pstack 内联钩子，已停止。')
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
def transact(h,plan,backup):
 # Only files explicitly listed here are changed. Uninstall moves owned files into its private backup.
 made=[];done=[]
 def mkdir(d):
  safe(d)
  for part in [*reversed(d.parents),d]:
   if not part.exists():part.mkdir();made.append(part)
 try:
  mkdir(backup)
  for p,(before,after) in plan.items():
   safe(p);need(same(p,before),'文件并发变更，停止：'+str(p))
   if before is not None and after is not None:
    saved=backup/p.relative_to(h);mkdir(saved.parent)
    shutil.copy2(p,saved);need(same(saved,before),'备份校验失败。')
  for p,(before,after) in plan.items():
   mkdir(p.parent);safe(p);need(same(p,before),'文件并发变更：'+str(p))
   if after is None:
    dst=backup/p.relative_to(h);mkdir(dst.parent)
    os.rename(p,dst)
   else:replace(p,after)
   done.append(p)
   need(same(p,after),'写入校验失败：'+str(p))
 except BaseException:
  incomplete=[]
  for p in reversed(done):
   before,after=plan[p]
   try:
    if not same(p,after):raise RuntimeError()
    if after is None:os.rename(backup/p.relative_to(h),p)
    else:replace(p,before)
   except Exception:incomplete.append(p)
  for d in reversed(made):
   try:d.rmdir()
   except OSError:pass
  if incomplete:fail('回滚不完整；请保留备份并检查：'+str(backup))
  raise
def main(action):
 need(os.name=='nt' and action in ('install','check','uninstall'),'Usage: Install.cmd / Check.cmd / Uninstall.cmd')
 files,release=verify_source()
 h=home();print('Codex 目录：',h)
 payload,spec,block=render(h,files)
 receipt=h/'pstack-codex'/'.pstack-win-v1.json'
 rules=h/'AGENTS.md';hooks=h/'hooks.json';docs=[rules,hooks]
 old={d:read(d) for d in docs}
 existing=read(receipt)
 if existing is None:
  need(action=='install','没有找到本安装包的安装记录。')
  config_preflight(h)
  for folder in [h/'skills/pstack-codex',h/'skills/pstack-project']:
   safe(folder);need(not folder.exists(),'已存在同名技能目录，保留原版：'+str(folder))
  for p in payload:
   safe(p);need(not p.exists(),'已有同名文件，请勿覆盖现有版本：'+str(p))
  need(not (h/'pstack-codex/rt').exists(),'运行时目录已存在，请先检查。')
  new={rules:merge_rules(old[rules],block,True),hooks:merge_hooks(old[hooks],spec,True)}
  b=stamp();backup=h/'backups'/b
  rec=dict(release=release,backup=b,docs={d.name:dict(before=digest(old[d]) if old[d] is not None else None,after=digest(new[d])) for d in docs})
  plan={p:(None,x) for p,x in payload.items()}
  for d in docs:plan[d]=(old[d],new[d])
  plan[receipt]=(None,encode(rec))
  transact(h,plan,backup)
  print('安装成功：62 个 Skills、2 个角色、3 条命令钩子。原有文件备份：',backup)
 else:
  rec=parse(existing)
  need(rec['release']==release and re.fullmatch(r'pstack-win-1-\d{8}-\d{6}-[0-9a-f]{10}',rec['backup']),'安装记录不匹配，拒绝覆盖其他版本。')
  for p,v in payload.items():
   safe(p);need(same(p,v),'已安装组件有变动，请先核对：'+str(p))
  reduced={rules:merge_rules(old[rules],block,False),hooks:merge_hooks(old[hooks],spec,False)}
  if action=='uninstall':
   plan={}
   for doc in docs:
    meta=rec['docs'][doc.name];out=reduced[doc]
    if digest(old[doc])==meta['after']:
     out=read(h/'backups'/rec['backup']/doc.name) if meta['before'] else None
     need((digest(out) if out is not None else None)==meta['before'],'原文件备份缺失或损坏。')
    plan[doc]=(old[doc],out)
   plan.update({p:(v,None) for p,v in payload.items()});plan[receipt]=(existing,None)
   b=h/'backups'/stamp()
   transact(h,plan,b)
   for p in sorted({d for f in payload for d in f.parents if d.is_relative_to(h) and len(d.relative_to(h).parts)>=2},key=lambda x:-len(x.parts)):
    try:p.rmdir()
    except OSError:pass
   print('已卸载。保留本机记忆、索引和备份。移出的组件在：',b)
   return
  config_preflight(h)
  print('检查通过：文件与安装包一致，规则与三条命令已注册，未重复写入。')
 print('请重新打开 Codex。在 Codex CLI 的 /hooks 中核对并信任这三条钩子，再开新对话。')
 print('文件检查不代表已经授权。未修改 config.toml、账户、PATH 或系统服务。')
if __name__=='__main__':
 try:main(sys.argv[1] if len(sys.argv)==2 else '')
 except Exception as e:
  print('未完成：',type(e).__name__,str(e)[:400],file=sys.stderr)
  sys.exit(1)
