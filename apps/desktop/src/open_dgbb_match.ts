// Standalone visual identity only. No geometry-derived calculation inputs.
export type OpenDgbbModel={
 id:string;series:string;reference_designation:string;reference_brand?:string;
 d_mm:number;D_mm:number;B_mm:number;dimensions_source:string;
 bearing_type:string;closure:string;bore:string;geometry_class:string;
 manufacturer_geometry:boolean;supports_free_volume:boolean;ball_count:number;
 files:{glb:string;step?:string;FCStd?:string};sha256:{glb:string};
};
export type OpenDgbbQuery={
 assembly:boolean;designation:string;brand:string;family:string;closure:string;
 bore:string;widthKind:string;d:number|null;D:number|null;B:number|null;
};
export type OpenDgbbViewMode='all'|'no_outer'|'cage';
export const openDgbbType='deep_groove_ball_single_row';
export const normalize=(s:unknown)=>typeof s==='string'?s.trim().toUpperCase().replace(/\s*\/\s*/g,'/').replace(/\s+/g,' '):'';
const finiteEqual=(a:unknown,b:number)=>typeof a==='number'&&Number.isFinite(a)&&a>0&&a===b;
export function selectOpenDgbb(models:readonly OpenDgbbModel[],q:OpenDgbbQuery|null):OpenDgbbModel|null{
 if(!q||q.assembly||q.closure!=='open'||q.family!==openDgbbType||q.bore!=='cylindrical'||q.widthKind!=='B')return null;
 const matches=models.filter(m=>m.bearing_type===openDgbbType&&m.closure==='open'&&m.bore==='cylindrical'&&
  m.geometry_class==='catalog_dimensioned_reconstruction'&&m.manufacturer_geometry===false&&m.supports_free_volume===false&&
  normalize(m.reference_designation)===normalize(q.designation)&&
  (!m.reference_brand||normalize(m.reference_brand)===normalize(q.brand))&&
  finiteEqual(q.d,m.d_mm)&&finiteEqual(q.D,m.D_mm)&&finiteEqual(q.B,m.B_mm));
 return matches.length===1?matches[0]:null;
}
export function localDgbbPath(model:OpenDgbbModel){
 const path=model.files.glb;
 if(!/^glb\/(?:60|62|63)\/DGBB-[A-Z0-9-]+\.glb$/.test(path)||path!==('glb/'+model.series+'/'+model.id+'.glb')||!/^[a-f0-9]{64}$/.test(model.sha256.glb))throw Error('Недопустимая запись каталога GLB');
 return 'open-dgbb/'+path;
}
const isCage=(name:string)=>['CageFront','CageRear','CageSolid'].includes(name);
export function partVisible(name:string,mode:OpenDgbbViewMode):boolean{
 return mode==='all'||mode==='no_outer'&&name!=='OuterRing'||mode==='cage'&&isCage(name);
}
export function validateDgbbParts(m:OpenDgbbModel,names:readonly string[],sizeMm:readonly number[]){
 const cage=m.reference_brand?['CageSolid']:['CageFront','CageRear'];
 const balls=names.filter(n=>/^Ball_\d+$/.test(n));
 const allowed=new Set(['OuterRing','InnerRing',...balls,...cage]);
 if(new Set(names).size!==names.length||names.length!==allowed.size||balls.length!==m.ball_count||
    names.some(n=>!allowed.has(n))||['OuterRing','InnerRing',...cage].some(n=>!names.includes(n)))throw Error('Неполный или неверный состав деталей GLB');
 // External bounds are a display QA check, never a cavity / clearance model.
 if(sizeMm.length!==3||sizeMm.some((v,i)=>!Number.isFinite(v)||Math.abs(v-[m.D_mm,m.D_mm,m.B_mm][i])>.05))throw Error('Габариты геометрии не совпадают с записью каталога');
}
