// Read-only local report validation. Hash and arithmetic consistency do NOT
// establish authenticity, completeness of real CAD, or that OCCT ran.
export const BINDING_SCHEMA='tribolab-cavity-binding/1';
export const REPORT_SCHEMA='tribolab-cavity-report/1';
export const STEP_ORIGIN='STEP отчёт (локальный, не утверждён)';
export const MAX_CAVITY_REPORT=256*1024;
const MAX_STEP=16*1024*1024;
const ZONES=['bearing','housing'];
const KEYS=['schema','node','bearing_id','bearing','bearing_maker','housing_id','housing','housing_maker','housing_family','family','construction','metal_cage','width_kind','d','D','B','shaft','adapter','seal','seal_article','end_cover','cad_key','manual_brand'];
function require(ok,msg){if(!ok)throw Error(msg)}
function obj(v){require(v!==null&&typeof v==='object'&&!Array.isArray(v),'Некорректная структура отчёта');return v}
const owns=(v,k)=>Object.prototype.hasOwnProperty.call(v,k);
const nonnegative=v=>typeof v==='number'&&Number.isFinite(v)&&v>=0;
const positive=v=>nonnegative(v)&&v>0;
const text=(v,max)=>typeof v==='string'&&v.trim().length>0&&v.length<=max;
const sha=v=>typeof v==='string'&&/^[0-9a-f]{64}$/.test(v);
function checkedBinding(value,roles){
 const b=obj(value);
 require(Object.keys(b).length===KEYS.length&&KEYS.every(k=>owns(b,k))&&b.schema===BINDING_SCHEMA,'Неизвестная структура привязки узла');
 for(const k of KEYS)if(!['d','D','B','shaft'].includes(k))require(b[k]===null||typeof b[k]==='string'&&b[k].length<=300,'Некорректное поле привязки: '+k);
 require([b.d,b.D,b.B].every(v=>positive(v)&&v<=1000000)&&b.D>b.d,'Некорректные размеры привязки');
 require(text(b.bearing,300)&&b.construction==='open'&&b.width_kind==='B'&&['unknown','yes','no'].includes(b.metal_cage)&&['ball','angular','self_aligning','cylindrical','spherical','needle'].includes(b.family)&&typeof b.manual_brand==='string','Нужно именованное открытое исполнение и ширина B');
 if(b.node==='bare')require(b.housing_family==='bare'&&roles.length===1&&roles[0]==='bearing'&&['housing_id','housing','housing_maker','shaft','adapter','seal','seal_article','end_cover','cad_key'].every(k=>b[k]===null),'Отчёт отдельного подшипника не должен содержать корпус');
 else require(b.node==='split'&&b.housing_family==='split'&&b.family==='spherical'&&b.bearing_maker==='SKF'&&b.housing_maker==='SKF'&&['bearing_id','housing_id','housing','seal_article','cad_key'].every(k=>text(b[k],300))&&positive(b.shaft)&&b.shaft<=b.d&&b.seal==='contact'&&b.end_cover==='none','Для корпуса требуется точная поддерживаемая комплектация SKF');
 return Object.fromEntries(KEYS.map(k=>[k,b[k]]));
}
export function makeCavityBinding(c,bearingId,housingId,cadKey,metalCage,manualBrand){
 const bare=c.node==='bare';
 if(!bare&&(!cadKey||c.node!=='split'||!c.sealArticle))return null;
 const b={schema:BINDING_SCHEMA,node:c.node,bearing_id:bearingId,bearing:c.bearingName,bearing_maker:c.bearingManufacturer,housing_id:bare?null:housingId,housing:bare?null:c.housingName,housing_maker:bare?null:c.housingManufacturer,housing_family:bare?'bare':c.housingFamily,family:c.family,construction:c.construction,metal_cage:metalCage,width_kind:c.widthKind,d:c.d,D:c.D,B:c.B,shaft:bare?null:c.shaft??null,adapter:bare?null:c.adapter??null,seal:bare?null:c.seal??null,seal_article:bare?null:c.sealArticle??null,end_cover:bare?null:c.endCover??null,cad_key:bare?null:cadKey,manual_brand:bare&&!bearingId?manualBrand:''};
 try{return checkedBinding(b,bare?['bearing']:['bearing','housing'])}catch{return null}
}
export const bindingKey=b=>b?JSON.stringify(KEYS.map(k=>b[k])):'';
export const sameBinding=(a,b)=>!!a&&!!b&&bindingKey(a)===bindingKey(b);
export function cavityTemplate(binding){
 const item=file=>({file,sha256:'ЗАМЕНИТЬ_НА_SHA256'});
 return {schema:'tribolab-cavity-input/1',context:[binding.bearing_maker,binding.bearing,binding.housing,binding.shaft!==null?'вал '+binding.shaft+' мм':null,binding.adapter,binding.seal_article].filter(Boolean).join(' · ').slice(0,500),source:'',author:'',license:'local-only',local_rights:false,boundaries_confirmed:false,components_confirmed:false,common_coordinates_confirmed:false,calculator_binding:binding,occupants:item('occupants.step'),zones:{bearing:item('bearing.step'),...(binding.node==='split'?{housing:item('housing.step')}:{})}};
}
export function isStepOrigin(v){return typeof v==='string'&&(v.startsWith('Подшипник: '+STEP_ORIGIN)||v.startsWith('Корпус: '+STEP_ORIGIN))}
export function stripStepInputs(local,origins){
 const clean=(rows)=>Object.fromEntries(Object.entries(rows).map(([id,row])=>[id,Object.fromEntries(Object.entries(row).filter(([k])=>!isStepOrigin(origins[id]?.[k])))]));
 return {local:clean(local),origins:clean(origins)};
}
export function parseCavityReport(raw){
 const r=obj(raw),kernel=obj(r.kernel);
 require(r.schema===REPORT_SCHEMA&&r.algorithm==='closed B-rep envelopes minus sequential occupied solid union','Неизвестная версия отчёта полостей');
 require(kernel.package==='cadquery-ocp-novtk'&&kernel.version==='7.8.1.1.post1'&&kernel.transfer_unit==='mm'&&kernel.triangulation===false&&kernel.boolean_api==='BOPAlgo_BOP'&&kernel.warnings_rejected===true,'Не подтверждён формат отчёта STEP/OCP');
 require(['local_rights_declared','common_coordinates_declared','boundaries_declared','components_declared','physical_confirmation_required'].every(k=>r[k]===true)&&['geometry_verified_for_oem','production_approved','auto_apply_allowed'].every(k=>r[k]===false),'Некорректные декларации отчёта');
 require(text(r.context,500)&&text(r.source,1000)&&text(r.author,300)&&['CC0-1.0','CC-BY-4.0','local-only'].includes(r.license),'Не указан источник/контекст/право');
 const zonesRaw=obj(r.zones),roles=ZONES.filter(k=>owns(zonesRaw,k));
 require(roles.length>0&&Object.keys(zonesRaw).length===roles.length,'Неизвестные зоны отчёта');
 const input=obj(r.input_files),expected=['occupants',...roles];
 require(Object.keys(input).length===expected.length&&expected.every(k=>owns(input,k)),'Не совпадает состав STEP-файлов и зон');
 const names=new Set(),input_files={};
 for(const role of expected){
  const v=obj(input[role]);
  require(text(v.name,180)&&/^[^\\/:<>"|?*\x00-\x1f]+\.(?:step|stp)$/i.test(v.name)&&!names.has(v.name.toLowerCase()),'Некорректное или повторное имя STEP');
  names.add(v.name.toLowerCase());
  require(sha(v.sha256)&&Number.isSafeInteger(v.bytes)&&positive(v.bytes)&&v.bytes<=MAX_STEP&&Number.isSafeInteger(v.solids)&&positive(v.solids)&&v.solids<=128&&(role==='occupants'||v.solids===1)&&Number.isSafeInteger(v.roots)&&positive(v.roots)&&v.roots<=128,'Некорректные SHA/размер/число тел STEP');
  require(Array.isArray(v.bounds_mm)&&v.bounds_mm.length===6&&v.bounds_mm.every(x=>typeof x==='number'&&Number.isFinite(x)&&Math.abs(x)<=1000000)&&[0,1,2].every(i=>v.bounds_mm[i+3]>v.bounds_mm[i]),'Некорректные границы STEP');
  input_files[role]=v;
 }
 const zones={};
 for(const role of roles){
  const v=obj(zonesRaw[role]);
  const keys=['envelope_mm3','occupied_mm3','free_mm3','free_cm3','balance_tolerance_mm3','max_step_balance_error_mm3','final_balance_error_mm3','max_residual_intersection_mm3'];
  require(keys.every(k=>nonnegative(v[k]))&&positive(v.envelope_mm3)&&positive(v.occupied_mm3),'Некорректные объёмы зоны');
  const tol=Math.max(.001,v.envelope_mm3*1e-7),unitTol=Math.max(1e-9,Math.abs(v.free_cm3)*1e-12);
  require(v.occupied_mm3>tol&&v.balance_tolerance_mm3<=tol*(1+1e-12)&&v.balance_tolerance_mm3>0&&v.max_step_balance_error_mm3<=v.balance_tolerance_mm3&&v.final_balance_error_mm3<=v.balance_tolerance_mm3&&v.max_residual_intersection_mm3<=v.balance_tolerance_mm3,'Ошибка численного баланса STEP');
  require(Math.abs(v.envelope_mm3-v.occupied_mm3-v.free_mm3)<=v.balance_tolerance_mm3&&Math.abs(v.free_mm3/1000-v.free_cm3)<=unitTol,'Нарушен баланс или единицы объёма');
  require(Array.isArray(v.occupied_increment_mm3)&&v.occupied_increment_mm3.length===input_files.occupants.solids&&v.occupied_increment_mm3.every(nonnegative)&&Math.abs(v.occupied_increment_mm3.reduce((a,b)=>a+b,0)-v.occupied_mm3)<=v.balance_tolerance_mm3,'Не совпадает вычтенный объём деталей');
  zones[role]=v;
 }
 const expectedTotal=roles.reduce((sum,k)=>sum+zones[k].free_cm3,0);
 require(nonnegative(r.total_free_cm3)&&Math.abs(expectedTotal-r.total_free_cm3)<=Math.max(1e-9,expectedTotal*1e-12),'Не совпадает сумма полостей');
 require(nonnegative(r.zone_overlap_mm3)&&nonnegative(r.zone_overlap_tolerance_mm3),'Некорректное пересечение зон');
 const overlapLimit=roles.length===2?Math.max(.00001,Math.min(zones.bearing.envelope_mm3,zones.housing.envelope_mm3)*1e-9):0;
 require(r.zone_overlap_tolerance_mm3<=overlapLimit*(1+1e-12)&&r.zone_overlap_mm3<=r.zone_overlap_tolerance_mm3,'Полости пересекаются');
 const calculator_binding=r.calculator_binding==null?null:checkedBinding(r.calculator_binding,roles);
 return {schema:REPORT_SCHEMA,context:r.context,source:r.source,author:r.author,license:r.license,calculator_binding,input_files,zones,total_free_cm3:r.total_free_cm3,zone_overlap_mm3:r.zone_overlap_mm3,zone_overlap_tolerance_mm3:r.zone_overlap_tolerance_mm3};
}
export function cavityOrigin(report,reportSha,zone){
 const z=report.zones[zone];
 return (zone==='bearing'?'Подшипник: ':'Корпус: ')+STEP_ORIGIN+'; SHA-256 JSON '+reportSha+'; '+zone+' '+z.free_cm3+' см³; STEP '+report.input_files[zone].sha256+'; детали '+report.input_files.occupants.sha256+'; '+report.context.slice(0,120)+'.';
}
