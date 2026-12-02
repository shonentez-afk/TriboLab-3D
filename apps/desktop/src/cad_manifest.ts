// Unsigned local evidence, NOT proof of CAD identity or legal authorization.
// Only verified bytes/decoded bounds are asserted by the viewer.
import type {CadFile,CadGeometry,CadProvenance} from './cad_reference';
type Vec=[number,number,number];
type Bounds=[Vec,Vec];
export type CadManifest={
 schema:'tribolab-step-preview/1'|'tribolab-cad-asset/1';
 provenance:CadProvenance;glb:CadFile;step:CadFile|null;sourceClass:string;
 boundsMm:Vec;parts:number;triangles:number;vertices:number|null;
 meshBounds:Bounds|null;converter:string|null;axes:string;sourceFile:string|null;
 archiveSha:string|null;
};
function need(v:unknown,msg:string):asserts v{if(!v)throw Error(msg);}
function obj(v:unknown){need(v&&typeof v==='object'&&!Array.isArray(v),'Некорректная структура CAD JSON');return v as Record<string,unknown>;}
function str(v:unknown,max=1000){need(typeof v==='string'&&v.trim().length>0&&v.length<=max,'Недопустимое текстовое поле CAD JSON');return v;}
function count(v:unknown,min:number,max:number){need(typeof v==='number'&&Number.isInteger(v)&&v>=min&&v<=max,'Недопустимое числовое поле CAD JSON');return v;}
function sha(v:unknown){const s=str(v,64);need(/^[a-f0-9]{64}$/.test(s),'Некорректный SHA-256 в CAD JSON');return s;}
function file(v:unknown,extensions:RegExp):CadFile{const o=obj(v),name=str(o.name,255);need(!/[\\/:]/.test(name)&&extensions.test(name),'Некорректное имя файла CAD JSON');return {name,bytes:count(o.bytes,1,16*1024*1024),sha256:sha(o.sha256)};}
function vec(v:unknown,positive=false):Vec{need(Array.isArray(v)&&v.length===3&&v.every(n=>typeof n==='number'&&Number.isFinite(n)&&Math.abs(n)<=1e6&&(!positive||n>=0)),'Некорректные габариты CAD JSON');return [v[0],v[1],v[2]];}
function bounds(v:unknown):Bounds{need(Array.isArray(v)&&v.length===2,'Некорректные границы CAD JSON');const a=vec(v[0]),b=vec(v[1]);need(a.every((n,i)=>n<=b[i]),'Перепутаны границы CAD JSON');return [a,b];}
function close(a:number[],b:number[],tol:number){return a.length===b.length&&a.every((n,i)=>Math.abs(n-b[i])<=tol);}
function extent(b:Bounds):Vec{return [b[1][0]-b[0][0],b[1][1]-b[0][1],b[1][2]-b[0][2]];}
function sameFile(a:CadFile,b:CadFile){return a.name===b.name&&a.bytes===b.bytes&&a.sha256===b.sha256;}
export async function readCadManifest(f:File):Promise<CadManifest>{
 need(/\.json$/i.test(f.name)&&f.size>0&&f.size<=64*1024,'Выберите локальный CAD JSON до 64 КиБ');
 const o=obj(JSON.parse(await f.text()));
 need(o.schema==='tribolab-step-preview/1'||o.schema==='tribolab-cad-asset/1','Неподдерживаемая схема CAD JSON');
 need(o.geometry_verified_for_oem===false&&o.free_volume_calculated===false&&o.production_approved===false,'CAD JSON не может утверждать OEM, свободный объём или норму');
 const license=str(o.license,32),accuracy=str(o.accuracy,32);
 need(['CC0-1.0','CC-BY-4.0','local-only'].includes(license)&&['envelope','reference','unknown'].includes(accuracy),'Неизвестный класс или лицензия CAD JSON');
 const glb=file(o.glb,/\.glb$/i);
 const p:CadProvenance={source:str(o.source),author:str(o.author,300),license,accuracy,expectedSha:glb.sha256,localRights:false};
 if(o.schema==='tribolab-cad-asset/1'){
   need(o.units==='metres'&&o.axes==='glTF Y-up'&&o.original_bytes===true,'Не подтверждён формат исходной справочной модели');
   return {schema:o.schema,provenance:p,glb,step:null,sourceClass:str(o.model_kind,300),boundsMm:vec(o.bounds_mm,true),
    parts:count(o.mesh_parts,1,128),triangles:count(o.mesh_triangles,1,500000),vertices:count(o.mesh_vertices,1,500000),
    meshBounds:null,converter:null,axes:'glTF Y-up; ось вала неизвестна',sourceFile:str(o.archive_file,300),archiveSha:sha(o.archive_sha256)};
 }
 const step=file(o.step,/\.(step|stp)$/i),c=obj(o.converter),v=obj(o.checks);
 need(o.local_rights_declared===true,'В метаданных нет декларации локального преобразования');
 need(c.glb_units==='metres'&&c.glb_axes==='Y-up'&&v.transfer_target_unit==='mm','Не подтверждены единицы STEP/GLB');
 const axes=str(c.source_up_axis_declared,12);
 need((axes==='z-up'&&c.coordinate_transform==='(x,z,-y)/1000')||(axes==='y-up'&&c.coordinate_transform==='(x,y,z)/1000'),'Неподдерживаемое преобразование осей');
 const def=c.deflection_mm,tol=v.bounds_tolerance_mm;
 need(typeof def==='number'&&Number.isFinite(def)&&def>=.01&&def<=1&&typeof tol==='number'&&Number.isFinite(tol)&&Math.abs(tol-(2*def+.001))<1e-8,'Некорректный допуск преобразования');
 need(c.angular_deflection_rad===.3&&v.brep_valid===true&&v.bounds_within_tolerance===true,'Нет заявленной проверки B-rep или границ');
 count(v.roots,1,128);count(v.faces,1,20000);
 const original=bounds(v.brep_bounds_mm),expected=bounds(v.expected_glb_bounds_mm),mesh=bounds(v.mesh_bounds_mm);
 const mapped:Bounds=axes==='z-up'?[[original[0][0],original[0][2],-original[1][1]],[original[1][0],original[1][2],-original[0][1]]]:original;
 need(mapped.every((a,i)=>close(a,expected[i],1e-6))&&mesh.every((a,i)=>close(a,expected[i],tol)),'Несогласованные границы B-rep/GLB');
 const dims=vec(v.mesh_size_mm,true);
 need(close(dims,extent(mesh),.001),'Несогласованные габариты GLB в CAD JSON');
 return {schema:o.schema,provenance:p,glb,step,sourceClass:accuracy==='envelope'?'Габаритная модель':'Справочная модель',
  boundsMm:dims,parts:count(v.solids,1,128),triangles:count(v.mesh_triangles,1,500000),vertices:count(v.mesh_vertices,1,500000),
  meshBounds:mesh,converter:str(c.package,100)+' '+str(c.version,100),axes:axes+' → glTF Y-up; ось вала неизвестна',sourceFile:null,archiveSha:null};
}
export function checkManifestStep(m:CadManifest,step:CadFile){
 need(m.step&&sameFile(m.step,step),'STEP не совпадает с именем, размером или SHA-256 CAD JSON');
}
export function checkManifestGeometry(m:CadManifest,file:CadFile,g:CadGeometry,step:CadFile|null){
 need(sameFile(m.glb,file),'GLB не совпадает с именем, размером или SHA-256 CAD JSON');
 if(m.step){need(step,'Сначала откройте исходный STEP из CAD JSON');checkManifestStep(m,step);}
 else need(!step,'У исходной GLB-модели нет заявленного STEP');
 need(g.parts.length===m.parts&&g.vertices===m.vertices&&g.triangles===m.triangles,'Число деталей, вершин или треугольников не совпадает с CAD JSON');
 need(close(g.sizeMm,m.boundsMm,.005),'Измеренные габариты GLB не совпадают с CAD JSON');
 if(m.meshBounds)need(close(g.min.map(n=>n*1000),m.meshBounds[0],.005)&&close(g.max.map(n=>n*1000),m.meshBounds[1],.005),'Измеренные границы GLB не совпадают с CAD JSON');
}
