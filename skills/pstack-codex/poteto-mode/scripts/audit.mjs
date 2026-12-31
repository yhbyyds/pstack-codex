import fs from 'node:fs';
import path from 'node:path';
import {spawnSync} from 'node:child_process';
import {parseArgs} from 'node:util';
const {values,positionals}=parseArgs({args:process.argv.slice(3),allowPositionals:true,options:{base:{type:'string',short:'b'},sizes:{type:'boolean'},prs:{type:'string'}}});
if(positionals.length>1) throw Error('One repository only');
const repo=path.resolve(positionals[0]||'.');
function git(cwd,...args){
 const r=spawnSync('git',['--no-optional-locks','-C',cwd,'-c','core.fsmonitor=false',...args],{encoding:'utf8',maxBuffer:33554432,windowsHide:true,timeout:20000,env:{...process.env,GIT_TERMINAL_PROMPT:'0',GIT_NO_LAZY_FETCH:'1'}});
 if(r.error)throw r.error;
 return {ok:r.status===0,out:r.stdout,code:r.status}
}
const run=(...args)=>git(repo,...args);
const raw=run('worktree','list','--porcelain','-z');
if(!raw.ok)throw Error('Cannot list Git worktrees');
const prs=values.prs?JSON.parse(fs.readFileSync(values.prs,'utf8')):[];
if(!Array.isArray(prs))throw Error('Expected an array of PR records');
const base=(values.base?[values.base]:['origin/HEAD','origin/main','origin/master','main','master']).find(b=>b && !b.startsWith('-')&&run('rev-parse','--verify','--quiet','--end-of-options',b+'^{commit}').ok);
if(!base) throw Error('Pass an existing --base ref');
const baseSha=run('rev-parse','--verify','--end-of-options',base+'^{commit}').out.trim();
function size(dir){
 let total=0;
 for(const ent of fs.readdirSync(dir,{withFileTypes:true})){
 const p=path.join(dir,ent.name);
 if(ent.isSymbolicLink()) continue;
 if(ent.isDirectory()) total+=size(p);
 if(ent.isFile()) total+=fs.lstatSync(p).size;
 }
 return total;
}
const rows=raw.out.split('\0\0').filter(Boolean).map((block,i)=>{
 const d=Object.fromEntries(block.split('\0').filter(Boolean).map(line=>{const n=line.indexOf(' ');return n<0?[line,true]:[line.slice(0,n),line.slice(n+1)]}));
 const wt=d.worktree, head=d.HEAD,branch=d.branch?.replace(/^refs\/heads\//,'')||null;
 const valid=!!head && fs.existsSync(wt)&&!fs.lstatSync(wt).isSymbolicLink()&&git(wt,'rev-parse','HEAD').out.trim()===head;
 const status=valid?git(wt,'status','--porcelain=v1','-z','--ignored=matching','--untracked-files=normal'):null;
 const state={tracked:0,untracked:0,ignored:0};
 const items=status?.out.split('\0').filter(Boolean)||[];
 for(let n=0;n<items.length;n++){
 const code=items[n].slice(0,2);
 state[code==='??'?'untracked':code==='!!'?'ignored':'tracked']++;
 if(/[RC]/.test(code)) n++;
 }
 const anc=valid?run('merge-base','--is-ancestor',head,baseSha).code:null;
 const merged=anc===0?true:anc===1?false:null;
 const pr=branch?prs.find(p=>(p.headRefName||p.head)===branch):null;
 const remote=branch?run('rev-parse','--verify','--quiet','refs/remotes/origin/'+branch).out.trim():null;
 const ts=valid?Number(git(wt,'log','-1','--format=%ct').out.trim()):0;
 const bucket=i===0?'hold-main':d.locked!==undefined?'hold-locked':!status?.ok?'hold-unknown':state.tracked||state.untracked||state.ignored?'hold-local':/^(open|draft)$/i.test(pr?.state||'')?'hold-open-pr':merged||pr?.state?.toUpperCase()==='MERGED'?'verify-use':'review';
 let bytes=null;if(valid&&values.sizes){try{bytes=size(wt)}catch{}}
 return {path:wt,head,branch,bytes,ageDays:ts?Math.floor((Date.now()/1000-ts)/86400):null,merged,state,remote:!branch?'detached':!remote?'unknown':remote===head?'same':'different',pr:pr?.state||'unknown',bucket};
});
console.log(JSON.stringify({base,baseSha,localOnly:true,usage:'Verify pinned/active sessions separately. No deletion authorized.',rows:rows.sort((a,b)=>(b.bytes||0)-(a.bytes||0))},null,2));
