import {main} from './cli.ts';
try{
 const args=process.argv.slice(2);
 if(!args.some(a=>/^--timeout(?:=|$)/.test(a))) args.push('--timeout','300');
 if(args.some((a,i)=>a==='--timeout'&&Number(args[i+1])===0||a.startsWith('--timeout=')&&Number(a.split('=')[1])===0)) throw Error('Use a positive bounded timeout');
 process.exitCode=await main(args);
}catch(e){console.error(e.message);process.exitCode=2}
