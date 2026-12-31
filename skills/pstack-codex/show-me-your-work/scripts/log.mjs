import fs from 'node:fs';
import path from 'node:path';
const [p,...cells]=process.argv.slice(2);
const header='ts\tphase\tdecision\twhy\tevidence\tresult';
const clean=s=>s.replace(/[\t\n\r\0]/gu,' ').replace(/^(\s*[=+@-])/u,"'$1");
try {
 if(!p || cells.length!==5) throw Error('Usage: node log.mjs file.tsv phase decision why evidence result');
 fs.mkdirSync(path.dirname(path.resolve(p)),{recursive:true});
 if(fs.existsSync(p)&&(!fs.lstatSync(p).isFile()||fs.lstatSync(p).nlink!==1)) throw Error('Not a regular standalone file');
 const lock=p+'.lock',fd=fs.openSync(lock,'wx');
 try{
 const old=fs.existsSync(p)?fs.readFileSync(p,'utf8'):'';
 if(old && (old.split(/\r?\n/,1)[0]!==header||!old.endsWith('\n'))) throw Error('Wrong TSV header or incomplete row');
 const row=[new Date().toISOString(),...cells.map(clean)].join('\t');
 fs.appendFileSync(p,(old?'':header+'\n')+row+'\n','utf8');
 console.log(row);
 }finally{fs.closeSync(fd);fs.unlinkSync(lock)}
}catch(e){console.error(e.message);process.exitCode=2}
