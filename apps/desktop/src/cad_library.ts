import index from './cad_library_index.json';
import {readCadManifest,checkManifestStep,checkManifestGeometry} from './cad_manifest';
import {inspectStep,loadReference} from './cad_reference';
import type {CadManifest} from './cad_manifest';
import type {CadIndexRow} from './cad_library_match';
export const cadIndex:CadIndexRow[]=index.records;
export type LocalCadEntry={manifestFile:File;manifest:CadManifest;manifestSha:string;glbFile:File;stepFile:File|null;registered:CadIndexRow|null};
export type LocalCadLibrary={entries:LocalCadEntry[];rejected:string[]};
async function hash(file:File){
 if(!crypto?.subtle)throw Error('SHA-256 недоступен');
 return [...new Uint8Array(await crypto.subtle.digest('SHA-256',await file.arrayBuffer()))].map(x=>x.toString(16).padStart(2,'0')).join('');
}
export async function collectLocalCad(files:File[]):Promise<LocalCadLibrary>{
 if(files.length>256||files.reduce((n,f)=>n+f.size,0)>64*1024*1024)throw Error('Лимит библиотеки: 256 файлов, 64 МиБ');
 const relevant=files.filter(f=>/\.(cad\.json|step|stp|glb)$/i.test(f.name));
 const map=new Map<string,File>();
 for(const f of relevant){
   if(map.has(f.name))throw Error('Неоднозначное имя файла: '+f.name+'; выберите одну папку библиотеки');
   map.set(f.name,f);
 }
 const entries:LocalCadEntry[]=[],rejected:string[]=[];
 for(const f of relevant.filter(x=>/\.cad\.json$/i.test(x.name))){
   try{
     const manifest=await readCadManifest(f),manifestSha=await hash(f);
     const known=cadIndex.find(x=>x.manifest===f.name);
     if(known&&known.manifest_sha256!==manifestSha)throw Error('CAD JSON из реестра изменён');
     if(known&&(known.author!==manifest.provenance.author||known.license!==manifest.provenance.license))throw Error('Автор или лицензия не совпали с реестром');
     const glbFile=map.get(manifest.glb.name),stepFile=manifest.step?map.get(manifest.step.name)??null:null;
     if(!glbFile||manifest.step&&!stepFile)throw Error('Нет полного комплекта локальных файлов');
     if(glbFile.size!==manifest.glb.bytes||manifest.step&&stepFile?.size!==manifest.step.bytes)throw Error('Размер файла отличается от CAD JSON');
     entries.push({manifestFile:f,manifest,manifestSha,glbFile,stepFile,registered:known??null});
   }catch(e){rejected.push(f.name+': '+(e instanceof Error?e.message:String(e)));}
 }
 if(!entries.length&&!rejected.length)rejected.push('Не найдены файлы *.cad.json. Распакуйте пакет и выберите папку models.');
 return {entries,rejected};
}

/** The slot, batch audit and offline CLI use this SAME byte/mesh gate. */
export async function verifyLocalCad(entry:LocalCadEntry,localRights:boolean){
 if(!localRights)throw Error('Не подтверждено право локальной проверки');
 const m=entry.manifest,p={...m.provenance,localRights:true};
 const st=entry.stepFile?await inspectStep(entry.stepFile):null;
 if(st)checkManifestStep(m,st);
 const model=await loadReference(entry.glbFile,p,st);
 checkManifestGeometry(m,model.file,model.geometry,st);
 return model;
}
