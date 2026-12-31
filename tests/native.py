from accept import *
import contextlib,http.server,threading
from driver import Response,Client
p=lab()
click(p)
h=p/'home'
cfg=h/'config.toml'
s=http.server.HTTPServer(('127.0.0.1',0),Response)
s.requests=[]
threading.Thread(target=s.serve_forever,daemon=True).start()
text=f"""model_provider = "fixture"
model = "gpt-5.4"
[model_providers.fixture]
name = "fixture"
base_url = "http://127.0.0.1:{s.server_port}/v1"
wire_api = "responses"
requires_openai_auth = false
request_max_retries = 0
stream_max_retries = 0
[analytics]
enabled = false
[features]
plugins = false
"""
cfg.write_text(text,'utf8')
with contextlib.closing(Client(p)) as c:
 result=c.hooks()
 assert not result['errors'] and len(result['hooks'])==3
 print('Before approval', [i['trustStatus'] for i in result['hooks']])
 for i,x in enumerate(result['hooks']):
  assert x['sourcePath']==str(h/'hooks.json') and x['handlerType']=='command' and x['command'].endswith(('agents_watch.py','skills_watch.py','memory_watch.py')[i]+"'")
  assert x['key']==str(h/'hooks.json')+[':user_prompt_submit:0:0',':user_prompt_submit:0:1',':stop:0:0'][i]
  assert x['trustStatus']=='untrusted'
  text+=f'\n[hooks.state.{json.dumps(x["key"])}]\ntrusted_hash="{x["currentHash"]}"\n'
cfg.write_text(text,'utf8')
with contextlib.closing(Client(p)) as c:
 assert all(x['trustStatus']=='trusted' for x in c.hooks()['hooks'])
 x=c.call('thread/start',cwd=str(p/'project'),sandbox='read-only',approvalPolicy='never',ephemeral=True,config={'web_search':'disabled','memories.use_memories':False})
 assert x['modelProvider']=='fixture'
 (p/'project/AGENTS.md').write_text('test example')
 doc=p/'project/.agents/skills/orbit-probe/SKILL.md';doc.parent.mkdir(parents=True)
 doc.write_text('---\nname: orbit-probe\ndescription: example\n---\ntext')
 c.call('turn/start',threadId=x['thread']['id'],input=[{'type':'text','text':'orbit-probe','text_elements':[]}])
 runs=[]
 while True:
  y=c.pending.pop(0) if c.pending else c.read()
  if y.get('method')=='hook/completed':
   r=y['params']['run']
   print(r['eventName'],r['status'],r['durationMs'],str(r.get('entries'))[:125])
   runs.append(r['status'])
  if y.get('method')=='turn/completed':
   assert y['params']['turn']['status']=='completed'
   break
 assert runs==['completed']*3 and len(s.requests)==1
 body=json.dumps(json.loads(s.requests[0])['input'],ensure_ascii=False)
 assert '首次核对或项目规则有变' in body and '本轮专业技能候选' in body
 print('PASS: actual context + 3 commands')
s.shutdown();s.server_close()
