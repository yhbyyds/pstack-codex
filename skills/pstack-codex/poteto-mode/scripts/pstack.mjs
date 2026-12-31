import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import {randomUUID} from 'node:crypto';
const here=import.meta.dirname;
const home=process.env.CODEX_HOME || path.join(os.homedir(),'.codex');
const profile=path.join(home,'pstack-codex','profile.json');
const {routes,domains}=JSON.parse(fs.readFileSync(path.join(here,'routes.json'),'utf8'));
const read=p=>JSON.parse(fs.readFileSync(p,'utf8'));
const print=x=>console.log(JSON.stringify(x,null,2));
function check(x,msg){if(!x) throw new Error(msg)}
const defaults={workers:3,minutes:30,iterations:8,style:'balanced',roles:{}};
const obj=x=>x!==null && typeof x==='object' && !Array.isArray(x);
function validate(p){
 check(obj(p)&&Object.keys(p).every(k=>Object.hasOwn(defaults,k)),'Unknown setting or invalid profile');
 for(const [k,n] of [['workers',4],['minutes',180],['iterations',50]])
  check(Number.isInteger(p[k])&&p[k]>=1&&p[k]<=n,k+' must be 1..'+n);
 check(['balanced','light','rigorous'].includes(p.style)&&obj(p.roles),'Invalid style or roles');
 for(const [role,items] of Object.entries(p.roles)){
  check(['implementation','review','prose','verification'].includes(role)&&Array.isArray(items)&&items.length>=1&&items.length<=4&&items.every(i=>typeof i==='string'&&/^[a-z0-9][a-z0-9._:-]{0,79}$/i.test(i)),'Invalid role or model');
 }
 return p;
}
function current(){return fs.existsSync(profile)?validate(read(profile)):defaults}
function configure(raw){
 const changes=JSON.parse(raw);check(obj(changes),'settings must be an object');
 const old=current(); const next=validate({...old,...changes});
 const dir=path.dirname(profile);
 fs.mkdirSync(dir,{recursive:true});
 check(!fs.lstatSync(dir).isSymbolicLink(),'Profile directory is a link');
 const nonce=randomUUID(),tmp=profile+'.'+nonce+'.tmp',backup=fs.existsSync(profile)?profile+'.'+nonce+'.bak':null;
 const lock=profile+'.lock',fd=fs.openSync(lock,'wx');
 try{
  check(JSON.stringify(current())===JSON.stringify(old),'Profile changed; retry');
  if(backup){check(!fs.lstatSync(profile).isSymbolicLink(),'Profile is a link');fs.copyFileSync(profile,backup,fs.constants.COPYFILE_EXCL)}
  fs.writeFileSync(tmp,JSON.stringify(next,null,2)+'\n',{flag:'wx',mode:0o600});fs.renameSync(tmp,profile);
  print({profile,backup,effective:current()});
 }finally{fs.closeSync(fd);fs.unlinkSync(lock)}
}
function match(rows,s){return rows.filter(x=>new RegExp(x.pattern,'iu').test(s))}
function route(s){
 check(s.trim(),'Missing task');
 const intent=s.replace(/(?:技能目录|参考资料|参考目录|文档目录|配置文件|基准图|测试夹具|输入数据|输入文件|源数据|原样本)(?:保持|是|必须|为)?只读/gu,'')
  .replace(/(?:不要|不需要|无需|禁止|不)(?:自动)?(?:创建|开|提交|发起|合并|推送)(?:任何)?\s*(?:pr\b|pull request|分支)/giu,'')
  .replace(/(?:do not|don't|never)\s+(?:create|open|merge|submit)\s+(?:a |the )?pr\b/giu,'');
 const hits=match(routes,intent);
 let chosen=hits[0]?.name||'investigation';
 if(/只读|只分析|仅分析|不改代码|不修改代码|不要改|read.only|do not (?:change|edit)/i.test(intent)&&!['trace-forensics','runtime-forensics','multi-phase-plan','pause-safely','session-pickup','babysit','worktree-cleanup','visual-parity','eval'].includes(chosen)) chosen='investigation';
 const explicit=[...s.matchAll(/\$([a-z0-9-]+)/gi)].map(x=>x[1].toLowerCase()).filter(n=>fs.existsSync(path.join(here,'..','..',n,'SKILL.md')));
 const playbook=path.join(here,'..','playbooks',chosen+'.md');
 check(fs.existsSync(playbook),'Missing playbook');
 return {playbook:chosen,file:playbook,other:hits.map(x=>x.name).filter(n=>n!==chosen),explicit,specialists:match(domains,intent).map(x=>x.name).filter(x=>x!=='skill-creator'||['authoring-a-skill','eval'].includes(chosen)),hintOnly:true};
}
const [cmd,...args]=process.argv.slice(2);
try{
 switch(cmd){
 case 'configure':check(args.length===1,'configure requires a JSON object');configure(args[0]);break;
 case 'profile':print({profile,effective:current()});break;
 case 'route':print(route(args.join(' ')));break;
 case 'doctor':{
 const tools={};
 const dirs=(process.env.PATH||'').split(path.delimiter).filter(Boolean);
 for(const name of ['git','gh','node','pwsh','py','ffmpeg','mise','java','lean','lake']){
  const file=process.platform==='win32'?name+'.exe':name;
  tools[name]=dirs.some(d=>fs.existsSync(path.join(d,file)));
 }
 const roots=[path.join(home,'skills'),path.join(os.homedir(),'.agents','skills'),path.resolve('.agents','skills')];
 const seen=domains.filter(x=>roots.some(d=>[d,path.join(d,'.system')].some(r=>fs.existsSync(path.join(r,x.name,'SKILL.md'))))).map(x=>x.name);
 print({version:'1.0.1',node:process.version,platform:process.platform,tools,playbooks:routes.length,localSpecialists:seen,profile:current(),note:'PATH and folder discovery only; use the live catalog for plugins and entitlements.'});break;
 }
 case 'list':print(routes.map(({name,title})=>({name,title})));break;
 case 'audit':await import('./audit.mjs');break;
 default:throw new Error('Usage: node pstack.mjs route <task> | list | doctor | profile | configure <json> | audit [repo] [--base ref] [--sizes] [--prs file.json]');
 }
}catch(e){console.error(e.message);process.exitCode=2}
