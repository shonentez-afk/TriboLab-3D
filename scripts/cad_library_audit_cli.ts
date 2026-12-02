// Built as an optional standalone local QA tool from the actual application
// parser. Never requests a network resource or uploads CAD geometry.
import {readFile,readdir,stat,writeFile} from 'node:fs/promises';
import {basename,join,resolve} from 'node:path';
import {collectLocalCad} from '../apps/desktop/src/cad_library';
import {auditLocalCad} from '../apps/desktop/src/cad_library_audit';
declare const __TRIBOLAB_SOURCE_SHA__:string;
const MAX=64*1024*1024;
async function main(){
 const [folder,output,...flags]=process.argv.slice(2);
 if(!folder||!output||!flags.includes('--confirm-local-rights')||flags.some(f=>!['--confirm-local-rights','--require-full-registry'].includes(f)))throw Error('Usage: node cad-audit.mjs MODELS_DIR OUTPUT.json --confirm-local-rights [--require-full-registry]');
 const files:File[]=[];let total=0,visited=0;
 async function walk(dir:string,depth:number){
   if(depth>8)throw Error('Directory nesting exceeds 8');
   for(const entry of await readdir(dir,{withFileTypes:true})){
     if(++visited>1024)throw Error('Directory entry budget exceeded');
     const p=join(dir,entry.name);
     if(entry.isSymbolicLink())throw Error('Symbolic links are not accepted: '+entry.name);
     if(entry.isDirectory()){await walk(p,depth+1);continue;}
     if(!entry.isFile()||!/\.(cad\.json|step|stp|glb)$/i.test(entry.name))continue;
     const info=await stat(p);total+=info.size;
     if(files.length>=256||total>MAX||info.size>16*1024*1024)throw Error('File/count/size budget exceeded');
     const data=await readFile(p);
     if(data.length!==info.size)throw Error('File changed during read: '+entry.name);
     files.push(new File([data],basename(p)));
   }
 }
 await walk(resolve(folder),0);
 const library=await collectLocalCad(files),report=await auditLocalCad(library,{localRights:true});
 const evidence={source_commit:__TRIBOLAB_SOURCE_SHA__,mode:'offline_shared_application_parser',...report};
 await writeFile(resolve(output),JSON.stringify(evidence,null,2)+'\n',{flag:'wx'});
 console.log(JSON.stringify({source_commit:evidence.source_commit,filesets:report.filesets,geometry_pass:report.geometry_pass,registered_geometry_pass:report.registered_geometry_pass,registered_expected:report.registered_expected,rejected:report.rejected.length,render_requested:false}));
 if(!report.complete||!report.filesets||report.rejected.length||report.geometry_pass!==report.filesets||(flags.includes('--require-full-registry')&&!report.full_registry_geometry_pass))process.exitCode=1;
}
main().catch(e=>{console.error(e instanceof Error?e.message:String(e));process.exitCode=1;});
