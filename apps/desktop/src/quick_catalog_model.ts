import type {Bearing,Grease,Param,Assembly,Catalog,ReferenceRow,ShellGadusMeta} from './types';
import {bearingReference} from './node_context';
export const blankGrease=():Grease=>({name:'',nlgi:null,penetration:null,penetration_min:null,penetration_max:null,penetration_standard:'',density:null,base_oil:'',thickener:'',nu40:null,nu100:null,t_min:null,t_max:null,reference:''});
export function oilCategory(oil:string):'Минеральное'|'Синтетическое'|null{
 if(oil==='Минеральное')return 'Минеральное';
 if(oil==='Синтетическое'||oil==='Синтетическое PAO')return 'Синтетическое';
 return null;
}
export function greaseInputs(g:Grease|null):Record<string,Param>{return {density:g?.density??null,base_oil:g?oilCategory(g.base_oil):null}}
export function effectiveGrease(g:Grease|null,shared:Record<string,Param>):Grease|null{
 if(!g)return null;
 const density=typeof shared.density==='number'?shared.density:null;
 const oil=typeof shared.base_oil==='string'?shared.base_oil:null;
 const old=oilCategory(g.base_oil);
 const densityChanged=density!==g.density,oilChanged=oil!==old;
 const base_oil=oilChanged?(oil??''):g.base_oil;
 const suffix=[densityChanged?'Плотность изменена вручную, не подтверждена прежним TDS.':'',oilChanged?'Категория базового масла изменена вручную.':''].filter(Boolean).join(' ');
 return {...g,density,base_oil,reference:suffix?g.reference.slice(0,Math.max(0,999-suffix.length))+' '+suffix:g.reference};
}
const ranges:Record<string,[number,number]>={'000':[445,475],'00':[400,430],'0':[355,385],'1':[310,340],'2':[265,295],'3':[220,250],'4':[175,205],'5':[130,160],'6':[85,115]};
export function greaseIssue(g:Grease):string|null{
 if(!g.name.trim()||g.name.length>100)return 'Укажите марку (до 100 знаков).';
 if(!g.reference.trim()||g.reference.length>1000)return 'Укажите источник или явное описание ручных данных (до 1000 знаков).';
 if(g.base_oil.length>150||g.thickener.length>150||(g.penetration_standard??'').length>150)return 'Слишком длинное текстовое поле.';
 const bounded=(v:number|null|undefined,lo:number,hi:number)=>v==null||Number.isFinite(v)&&v>=lo&&v<=hi;
 if(g.density!=null&&(!Number.isFinite(g.density)||g.density<=.01||g.density>10))return 'Плотность вне числовых границ карточки.';
 if([g.nu40,g.nu100].some(v=>v!=null&&(!Number.isFinite(v)||v<=0||v>1e6)))return 'Вязкость вне числовых границ карточки.';
 if(!bounded(g.t_min,-100,500)||!bounded(g.t_max,-100,500)||g.t_min!=null&&g.t_max!=null&&g.t_min>g.t_max)return 'Проверьте диапазон температур.';
 const pen=[g.penetration,g.penetration_min,g.penetration_max];
 if(pen.some(v=>!bounded(v,0,1000)))return 'Проверьте пенетрацию.';
 if((g.penetration_min==null)!==(g.penetration_max==null)||g.penetration_min!=null&&g.penetration_max!=null&&(g.penetration_min>g.penetration_max||!g.penetration_standard?.trim()))return 'Для паспортного диапазона нужны обе границы и условия испытания.';
 if(g.nlgi){
  if(!['000','00','0','1','2','3','4','5','6','1-2','2-3'].includes(g.nlgi))return 'Неизвестный класс NLGI.';
  const bands=g.nlgi.split('-').map(x=>ranges[x]);const lo=Math.min(...bands.map(x=>x[0])),hi=Math.max(...bands.map(x=>x[1]));
  if(pen.some(v=>!bounded(v,lo,hi)))return 'Пенетрация не соответствует указанному NLGI.';
 }
 return null;
}
// These exact built-in profiles are illustrative/research records, not trade
// grease designations. Leave them in the catalogue and research/calculation
// tools; they must not be presented as supplier products in passport A/B.
export function specialGreaseProfile(g:Pick<Grease,'name'>|null|undefined):'учебный образец'|'исследовательский профиль'|null{
 if(g?.name.trim()==='Учебный NLGI 2')return 'учебный образец';
 if(g?.name.trim()==='WES 2026 — профиль NLGI 1')return 'исследовательский профиль';
 return null;
}
export function materialRows(catalog:Catalog|null|undefined):{id:string;profile:Grease;label:string;meta?:ShellGadusMeta}[]{
 return [...(catalog?.grease??[]).map((g,i)=>({id:'builtin:'+i,profile:g,label:'Встроенная карточка',meta:catalog?.shell_gadus_meta?.[g.name]})),...(catalog?.revisions??[]).filter(r=>r.kind==='grease').map(r=>({id:r.id,profile:r.data as Grease,label:'Моя ревизия · '+r.created.slice(0,10)}))];
}
export function userReferenceRows(catalog:Catalog|null|undefined):ReferenceRow[]{
 const out:ReferenceRow[]=[];
 for(const r of catalog?.revisions??[]){
  if(r.kind==='bearing'){
   const v=r.data as Bearing,ref=bearingReference(v);if(!ref)continue;
   out.push({id:'user:'+r.id,kind:'bearing',manufacturer:'Мой справочник',designation:v.designation,family:v.family,width_kind:v.width_kind,
    dimensions_mm:{bore_mm:ref.bore_mm,outer_mm:ref.outer_mm,width_mm:ref.width_mm},construction:v.construction,metal_cage:v.metal_cage??undefined,
    source_url:'',source_locator:v.reference,source_level:'user_revision',note:'Сохранённая пользовательская ревизия '+r.created.slice(0,10)+'. Не проверка OEM.'});
  }else if(r.kind==='assembly'){
   const v=r.data as Assembly;if(v.family==='bare'||!v.designation.trim())continue;
   out.push({id:'user:'+r.id,kind:'housing',manufacturer:'Мой справочник',designation:v.designation,family:v.family,dimensions_mm:{},
    source_url:'',source_locator:v.reference,source_level:'user_revision',note:'Сохранённая пользовательская ревизия '+r.created.slice(0,10)+'. Посадка, маршрут и полости требуют отдельной проверки.',user_assembly:v});
  }
 }
 return out;
}
export function userBoundBearing(a:Assembly):ReferenceRow|null{
 const b=a.bearing_ref;if(!b)return null;
 const v:Bearing={...b,width_kind:b.family==='tapered'?'T':b.family==='thrust'?'H':'B',construction:'unknown',serviceable:null,side:null,ring:null,metal_cage:null,housing_applicable:null,single_row_deep_groove:null,reference:a.reference||'Связь из пользовательской ревизии узла'};
 if(!bearingReference(v))return null;
 return {id:'bound:'+a.designation+':'+b.designation,kind:'bearing',manufacturer:'Из сохранённого узла',designation:b.designation,family:b.family,width_kind:v.width_kind,dimensions_mm:{bore_mm:b.bore_mm,outer_mm:b.outer_mm,width_mm:b.width_mm},source_url:'',source_locator:v.reference,source_level:'user_revision',note:'Связанная геометрия; применимость монтажа не подтверждена.'};
}
