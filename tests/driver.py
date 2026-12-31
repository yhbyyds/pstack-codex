from accept import *
import threading,http.server
class Client:
 def __init__(self,lab):
  self.lab=lab
  self.pending=[]
  self.k=0
  self.t=time.perf_counter()
  self.p=subprocess.Popen([shutil.which('codex.exe'),'app-server','--stdio'],env=dict(env(lab),PATH=os.environ['SystemRoot']+'\\System32;'+os.environ['SystemRoot']+'\\System32\\WindowsPowerShell\\v1.0'),cwd=lab/'project',stdin=-1,stdout=-1,stderr=subprocess.DEVNULL,encoding='utf8')
  self.timer=threading.Timer(260,self.p.kill);self.timer.start()
  self.call('initialize',clientInfo=dict(name='pstack_smoke',version='1'),capabilities=dict(experimentalApi=True))
  self.send(dict(method='initialized'))
 def close(self):
  if self.p.poll() is None:
   self.p.stdin.close()
   try:self.p.wait(timeout=6)
   except subprocess.TimeoutExpired:self.p.terminate();self.p.wait(timeout=5)
  self.timer.cancel()
 def send(self,x):print(json.dumps(x,ensure_ascii=False),file=self.p.stdin,flush=True)
 def read(self):
  s=self.p.stdout.readline()
  if not s:raise RuntimeError('host closed')
  return json.loads(s)
 def call(self,m,**kw):
  self.k+=1
  self.send(dict(id=self.k,method=m,params=kw))
  while True:
   x=self.read()
   if x.get('id')==self.k and not x.get('method'):
    if 'error' in x:raise RuntimeError(str(x['error'])[:260])
    return x['result']
   self.pending.append(x)
 def hooks(self):return self.call('hooks/list',cwds=[str(self.lab/'project')])['data'][0]
class Response(http.server.BaseHTTPRequestHandler):
 def log_message(self,*args):pass
 def do_POST(self):
  if not self.path.endswith('/responses'):
   self.send_error(404);return
  raw=self.rfile.read(int(self.headers.get('content-length',0)))
  self.server.requests.append(raw)
  rid='resp_'+str(time.time_ns());msg='msg_'+rid
  item=dict(id=msg,type="message",role="assistant",phase="final_answer",status="completed",content=[dict(type="output_text",text='15',annotations=[])])
  events=[dict(type='response.created',response=dict(id=rid,status='in_progress')),dict(type='response.output_item.added',output_index=0,item=dict(item,content=[],status='in_progress')),dict(type='response.output_text.delta',item_id=msg,content_index=0,output_index=0,delta='15'),dict(type='response.output_item.done',output_index=0,item=item),dict(type='response.completed',response=dict(id=rid,output=[item],status='completed',usage=dict(input_tokens=1,output_tokens=1,total_tokens=2)))]
  body=''.join('event: '+e['type']+'\ndata: '+json.dumps(e)+'\n\n' for e in events).encode()
  self.send_response(200);self.send_header('Content-Type','text/event-stream');self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
