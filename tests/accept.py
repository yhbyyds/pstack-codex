from pathlib import Path
import os,json,tempfile,subprocess,sys,hashlib,time,shutil,uuid,tomllib
if not __debug__ or os.name!='nt':
 raise SystemExit('Use a regular Windows Python interpreter without -O.')
base=Path(__file__).resolve().parents[1]
kit=base/'dist/PStack'
if not (kit/'manifest.json').is_file():raise SystemExit('Run scripts/build.py first.')
workspace=tempfile.TemporaryDirectory(prefix='pstack-test-')
def lab():
 p=Path(tempfile.mkdtemp(dir=workspace.name,prefix='T 空 '))
 for d in ('home','project/.git','profile','tmp'):(p/d).mkdir(parents=True)
 return p
def env(p):
 e={k:v for k,v in os.environ.items() if not any(z in k.upper() for z in ['CODEX','OPENAI','KEY','PASSWORD','TOKEN','CREDENTIAL','SECRET','NODE','PROXY','PYTHON'])}
 e.update(USERPROFILE=str(p/'profile'),HOME=str(p/'profile'),CODEX_HOME=str(p/'home'),TEMP=str(p/'tmp'),TMP=str(p/'tmp'),PSTACK_NO_PAUSE='1',NO_PROXY='127.0.0.1,localhost')
 for k in ['APPDATA','LOCALAPPDATA']:
  (p/'profile'/k).mkdir(exist_ok=True);e[k]=str(p/'profile'/k)
 return e
def run(p,cmd,code=0,stdin=None,nopath=False):
 e=env(p)
 if nopath:e['PATH']=os.environ['SystemRoot']+'\\System32'
 r=subprocess.run(cmd,cwd=p/'project',env=e,input=stdin,capture_output=True,timeout=95)
 msg=(r.stdout+r.stderr).decode('utf8','replace')
 assert r.returncode==code and (code or not r.stderr),(r.returncode,msg[:500])
 return msg
def click(p,name='Install',rc=0):
 t=time.monotonic()
 s=run(p,[os.environ['COMSPEC'],'/d','/c',str(kit/(name+'.cmd'))],rc,nopath=True)
 print(name,rc,round(time.monotonic()-t,1),s.splitlines()[-1][:66])
def test():
 p=lab();home=p/'home'
 rules=home/'AGENTS.md';hooks=home/'hooks.json';cfg=home/'config.toml'
 original=b'\xef\xbb\xbf# Keep my original rules\r\n';rules.write_bytes(original)
 other={'hooks':{'SessionStart':[{'hooks':[{'type':'command','command':'echo fixture'}]}]}}
 hooks.write_bytes(json.dumps(other).encode());cfg.write_bytes(b'[analytics]\nenabled=false\n')
 click(p);click(p);click(p,'Check')
 assert rules.read_bytes().startswith(original) and rules.read_text('utf8').count('<!-- pstack-codex:auto:v1 -->')==1
 assert cfg.read_bytes()==b'[analytics]\nenabled=false\n'
 assert len(list((home/'skills').rglob('SKILL.md')))==62
 assert all(tomllib.loads(f.read_text('utf8')).get('name') for f in (home/'agents').glob('*.toml'))
 spec=json.loads(hooks.read_bytes())['hooks']
 assert spec['SessionStart']==other['hooks']['SessionStart'] and len(spec['Stop'])==len(spec['UserPromptSubmit'])==1
 rt=home/'pstack-codex/rt';node=rt/'node/node.exe'
 py=[rt/'py/python.exe','-I','-S','-B','-X','utf8']
 def obj(cmd,code=0):return json.loads(run(p,cmd,code=code,nopath=True))
 cli=[node,home/'skills/pstack-codex/poteto-mode/scripts/pstack.mjs']
 assert len(obj(cli+['list']))==22
 assert obj(cli+['profile'])['effective']['workers']==3
 assert obj(cli+['route','只读分析一个问题'])['playbook']=='investigation'
 print('routes/profile pass')
 sc=home/'skills/pstack-project/scripts'
 memory=py+[sc/'memory.py']
 assert obj(memory+['save','orbit','Normalize fixture units before comparison','--source','unit regression'])['changed']
 assert obj(memory+['recall','orbit'])['hits']
 print('isolated memory pass')
 for name,content in [('test_add.py','import unittest\nclass Test(unittest.TestCase):\n def test_one(self):self.assertEqual(2+3,5)\n'),('sum.test.mjs',"import test from 'node:test';import assert from 'node:assert';test('math',()=>assert.equal(2+3,5));")]:
  (p/'project'/name).write_text(content,'utf8')
  result=obj(py+[sc/'verify.py','run',name])
  assert result['status']=='PASS',result
  print('verified',name)
 def hook(name,data):
  return json.loads(run(p,py+[home/'pstack-codex'/name],stdin=json.dumps(data).encode(),nopath=True))
 sid,tid=str(uuid.uuid4()),str(uuid.uuid4())
 e=dict(session_id=sid,turn_id=tid,cwd=str(p/'project'),hook_event_name='UserPromptSubmit',prompt='orbit-probe')
 ag=p/'project/AGENTS.md';ag.write_text('rule A','utf8')
 assert hook('agents_watch.py',e) and not hook('agents_watch.py',e)
 ag.write_text('rule B','utf8');assert hook('agents_watch.py',e)
 doc=p/'project/.agents/skills/orbit-probe/SKILL.md'
 doc.parent.mkdir(parents=True);doc.write_text('---\nname: orbit-probe\ndescription: Test fixture\n---\nbody','utf8')
 assert 'orbit-probe' in str(hook('skills_watch.py',e))
 doc.unlink();assert '旧技能版本已失效' in str(hook('skills_watch.py',e)) and not hook('skills_watch.py',e)
 path=home/'sessions/2026/12/30'/f'rollout-2026-12-30T12-40-22-{sid}.jsonl'
 path.parent.mkdir(parents=True)
 def cmd(t,out='',rc=0):return dict(type='CommandExecution',command=[t],aggregated_output=out,exit_code=rc,cwd=(p/'project').as_uri())
 seq=[dict(type='UserMessage',text='fix issue'),cmd('python memory.py recall shipping','{"hits": []}'),cmd('python test_a.py','FAILED (failures=1)',1),cmd('Set-Content a.py 2'),cmd('python test_a.py','Ran 4 tests in 0.01s\nOK')]
 events=[dict(type='event_msg',payload=dict(type='task_started',turn_id=tid))]+[dict(type='event_msg',payload=dict(type='item_completed',thread_id=sid,turn_id=tid,item=i)) for i in seq]
 path.write_text(''.join(json.dumps(x,separators=(',',':'))+'\n' for x in events),'utf8')
 d=dict(e,hook_event_name='Stop',permission_mode='default',stop_hook_active=False,transcript_path=str(path),last_assistant_message='已修复，实测通过')
 assert hook('memory_watch.py',d)['decision']=='block' and not hook('memory_watch.py',d)
 print('watch tests pass')
 click(p,'Uninstall')
 assert rules.read_bytes()==original and hooks.read_bytes()==json.dumps(other).encode()
 assert not node.exists() and not (home/'skills/pstack-codex').exists()
 assert list((home/'pstack-codex/brain-v1').rglob('lessons.md'))
 print('restore/pass')
 click(p)
 with rules.open('a',encoding='utf8') as f:f.write('\nkept later\n')
 data=json.loads(hooks.read_bytes());data['hooks']['SessionEnd']=data['hooks']['SessionStart'];hooks.write_text(json.dumps(data),'utf8')
 click(p,'Uninstall')
 assert 'kept later' in rules.read_text('utf8') and json.loads(hooks.read_bytes())['hooks'].keys()=={'SessionStart','SessionEnd'}
 print('local edits preserved')
 for filename,value in [('hooks.json','{malformed'),('AGENTS.md','<!-- pstack-codex:auto:v1 -->'),('agents/pstack_worker.toml','other')]:
  q=lab();f=q/'home'/filename;f.parent.mkdir(exist_ok=True)
  f.write_text(value,'utf8');click(q,rc=1);assert f.read_text('utf8')==value and not (q/'home/pstack-codex').exists()
 q=lab();empty=q/'home/skills/pstack-project';empty.mkdir(parents=True)
 click(q,rc=1);assert empty.is_dir() and not list(empty.iterdir())
 print('conflicts pass')
if __name__=='__main__':test()

