// Batch verification, NOT an engineering or legal certificate.
import {cadIndex,verifyLocalCad} from './cad_library';
import type {LocalCadLibrary} from './cad_library';
import type {CadReference} from './cad_reference';
export type RenderFrame={yaw:number;pitch:number;width:number;height:number;foreground_pixels:number;foreground_fraction:number;submitted_triangles:number;baseline_rgba:number[];baseline_uniform:true};
export type CadAuditRow={asset_id:string|null;manifest:string;manifest_sha256:string;author:string;license:string;accuracy:string;
 glb_sha256:string;step_sha256:string|null;geometry_status:'pass'|'fail';render_status:'pass'|'fail'|'not_run';
 bounds_mm:number[]|null;parts:number|null;vertices:number|null;triangles:number|null;frames:RenderFrame[];error:string|null};
export type CadAuditOptions={localRights:boolean;render?:(model:CadReference)=>RenderFrame[];shouldContinue?:()=>boolean;progress?:(done:number,total:number)=>void};
const errorMessage=(e:unknown)=>e instanceof Error?e.message:String(e);
export async function auditLocalCad(library:LocalCadLibrary,options:CadAuditOptions){
 if(!options.localRights)throw Error('Не подтверждено право локальной проверки библиотеки');
 const rows:CadAuditRow[]=[];
 for(const entry of library.entries){
   if(options.shouldContinue&&!options.shouldContinue())break;
   const m=entry.manifest;
   const row:CadAuditRow={asset_id:entry.registered?.id??null,manifest:entry.manifestFile.name,manifest_sha256:entry.manifestSha,author:m.provenance.author,license:m.provenance.license,accuracy:m.provenance.accuracy,
    glb_sha256:m.glb.sha256,step_sha256:m.step?.sha256??null,geometry_status:'fail',render_status:'not_run',
    bounds_mm:null,parts:null,vertices:null,triangles:null,frames:[],error:null};
   try{
     const model=await verifyLocalCad(entry,true),g=model.geometry;
     row.geometry_status='pass';row.bounds_mm=g.sizeMm;row.parts=g.parts.length;row.vertices=g.vertices;row.triangles=g.triangles;
     if(options.render){
       try{row.frames=options.render(model);row.render_status='pass';}
       catch(e){row.render_status='fail';row.error=errorMessage(e);}
     }
   }catch(e){row.error=errorMessage(e);}
   rows.push(row);options.progress?.(rows.length,library.entries.length);
 }
 const complete=rows.length===library.entries.length;
 const verified=rows.filter(x=>x.geometry_status==='pass'),rendered=verified.filter(x=>x.render_status==='pass');
 const registeredIds=new Set(verified.flatMap(x=>x.asset_id?[x.asset_id]:[]));
 const renderedIds=new Set(rendered.flatMap(x=>x.asset_id?[x.asset_id]:[]));
 return {schema:'tribolab-cad-library-audit/1',complete,filesets:library.entries.length,processed:rows.length,
   geometry_pass:verified.length,render_pass:rendered.length,render_requested:!!options.render,
   registered_expected:cadIndex.length,registered_geometry_pass:registeredIds.size,registered_render_pass:renderedIds.size,
   missing_or_failed_registered_ids:cadIndex.filter(x=>!registeredIds.has(x.id)).map(x=>x.id),
   rejected:[...library.rejected],rows,
   full_registry_geometry_pass:complete&&registeredIds.size===cadIndex.length&&library.rejected.length===0&&verified.length===rows.length,
   full_registry_render_pass:complete&&!!options.render&&renderedIds.size===cadIndex.length&&library.rejected.length===0&&rendered.length===rows.length,
   human_visual_review:false,physical_windows_acceptance:false,legal_approval:false,geometry_verified_for_oem:false,free_volume_calculated:false,production_approved:false};
}
export type CadLibraryAudit=Awaited<ReturnType<typeof auditLocalCad>>;
