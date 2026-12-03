import type {QuickCadChoice} from './cad_exact_identity';
import type {ReferenceRow,OEMKit} from './types';

// The selected catalogue combination is the sole source of mounting geometry.
// Never use the shaft diameter as the bearing bore, or infer a free volume.
export function cadNodeRows(c:QuickCadChoice):{bearing:ReferenceRow;housing:ReferenceRow|null}{
 const source=c.assets.find(a=>a.role==='mount')?.source??c.assets.find(a=>a.role==='bearing')!.source;
 const bearing:ReferenceRow={id:'quick-cad-bearing:'+c.key,kind:'bearing',manufacturer:c.manufacturer,designation:c.bearing,family:c.family,width_kind:c.width_kind,construction:c.construction,dimensions_mm:{bore_mm:c.bore_mm,outer_mm:c.outer_mm,width_mm:c.width_mm},source_url:source,source_locator:'Каталожная комбинация '+c.key,source_level:'manufacturer_pdf_text',note:'Габариты каталожного исполнения. Свободный объём, фактическое состояние и смазка неизвестны.'};
 const housing:ReferenceRow|null=c.kind==='bearing'?null:{id:'quick-cad:'+c.key,kind:'housing',manufacturer:c.manufacturer,designation:c.kind==='insert'?c.assembly!:c.housing!,family:c.housingFamily,dimensions_mm:{shaft_mm:c.shaft_mm!},insert_designation:c.bearing,...(c.adapter?{adapter:c.adapter}:{}),source_url:source,source_locator:'Каталожная комбинация '+c.key,source_level:'manufacturer_pdf_text',note:'Выбранное справочное исполнение; монтаж, маршрут и полости не подтверждены.'};
 return {bearing,housing};
}
export function selectedCadNode(choices:readonly QuickCadChoice[],bearing:ReferenceRow|null,housing:ReferenceRow|null):QuickCadChoice|null{
 if(!bearing||!housing||!housing.id.startsWith('quick-cad:'))return null;
 const c=choices.find(x=>'quick-cad:'+x.key===housing.id);if(!c)return null;
 const expected=cadNodeRows(c),eb=expected.bearing,eh=expected.housing;
 if(!eh)return null;
 const d=bearing.dimensions_mm;
 return bearing.id===eb.id&&bearing.manufacturer===eb.manufacturer&&bearing.designation===eb.designation&&bearing.family===eb.family&&bearing.construction===eb.construction&&bearing.width_kind===eb.width_kind&&d.bore_mm===c.bore_mm&&d.outer_mm===c.outer_mm&&d.width_mm===c.width_mm&&housing.manufacturer===eh.manufacturer&&housing.designation===eh.designation&&housing.family===eh.family&&housing.dimensions_mm.shaft_mm===c.shaft_mm&&(housing.adapter??null)===c.adapter?c:null;
}
export function kitNodeRows(k:OEMKit):{bearing:ReferenceRow;housing:ReferenceRow}{
 const b=k.bearing;
 const source=k.sources[0];
 return {bearing:{id:'quick-kit-bearing:'+k.id,kind:'bearing',manufacturer:k.manufacturer,designation:b.designation,family:b.family,width_kind:b.width_kind,construction:b.construction,dimensions_mm:Object.fromEntries(Object.entries({bore_mm:b.bore_mm,outer_mm:b.outer_mm,width_mm:b.width_mm}).filter((e):e is [string,number]=>typeof e[1]==='number')),source_url:source?.url??'',source_locator:b.reference,source_level:'manufacturer_pdf_text',note:'Точное каталожное исполнение; условия применения не подтверждены.'},housing:{id:'quick-kit:'+k.id,kind:'housing',manufacturer:k.manufacturer,designation:k.housing,family:k.family,dimensions_mm:{shaft_mm:k.shaft_mm},insert_designation:b.designation,...(k.adapter?{adapter:k.adapter}:{}),source_url:source?.url??'',source_locator:k.edition,source_level:'manufacturer_pdf_text',note:'Каталожный узел. Уплотнение, маршрут и объём не определены.'}};
}
export const nodeSearch=(s:string)=>s.toLocaleLowerCase('ru').replace(/[\s\-‐‑–—]+/gu,'');
export function cadChoicesForHousing(choices:readonly QuickCadChoice[],r:ReferenceRow){
 if(r.source_level==='user_revision'||r.kind==='bearing')return [];
 const manufacturer=nodeSearch(r.manufacturer);
 const shaft=r.dimensions_mm.shaft_mm??r.dimensions_mm.shaft_diameter_mm;
 return choices.filter(c=>c.kind!=='bearing'&&nodeSearch(c.manufacturer)===manufacturer&&[c.housing,c.assembly].some(n=>n&&nodeSearch(n)===nodeSearch(r.designation))&&(!r.insert_designation||nodeSearch(r.insert_designation)===nodeSearch(c.bearing))&&(shaft==null||shaft===c.shaft_mm)&&(!r.adapter||nodeSearch(r.adapter)===nodeSearch(c.adapter??'')));
}

/** Presentation groups, not interchangeability. A standard code is independent
 * of the catalogue author; preserve distinct dimensions and shaft/adapter/seal. */
export function referenceLabel(r:ReferenceRow){
 return r.source_level==='user_revision'?r.designation+' · моя карточка':r.designation;
}
export function cadGroupCode(c:QuickCadChoice){return c.kind==='bearing'?c.bearing:c.kind==='insert'?c.assembly!:c.housing!}
export function cadMountKey(c:QuickCadChoice){
 return JSON.stringify([c.kind,c.manufacturer,nodeSearch(c.housing??''),nodeSearch(c.assembly??''),nodeSearch(c.bearing),c.bore_mm,c.outer_mm,c.width_mm,c.width_kind,c.shaft_mm,c.adapter,c.construction]);
}
export function groupCadMounts(rows:readonly QuickCadChoice[]){
 const byMount=new Map<string,QuickCadChoice[]>();
 for(const c of rows){const key=cadMountKey(c);const a=byMount.get(key)??[];if(!a.some(x=>x.key===c.key))a.push(c);byMount.set(key,a)}
 return [...byMount.values()].map(v=>v.sort((a,b)=>Number(!!a.seal)-Number(!!b.seal)));
}
export function withoutSupersededPrior(rows:readonly ReferenceRow[],cad:readonly QuickCadChoice[],open:readonly ReferenceRow[]=[]){
 const covered=new Set<string>();
 for(const r of rows)if(r.source_level!=='prior_reference'&&r.source_level!=='user_revision')covered.add(nodeSearch(r.designation));
 for(const c of cad)for(const d of [c.housing,c.assembly,c.bearing])if(d)covered.add(nodeSearch(d));
 for(const r of open)covered.add(nodeSearch(r.designation));
 const seen=new Set<string>();
 return rows.filter(r=>{
  if(seen.has(r.id))return false;
  seen.add(r.id);
  return r.source_level!=='prior_reference'||!covered.has(nodeSearch(r.designation));
 });
}
export function standardOpenCoversNominal(r:ReferenceRow,open:readonly ReferenceRow[]){
 if(r.source_level!=='nominal'||r.kind!=='bearing')return false;
 return open.some(o=>o.manufacturer==='Базовое исполнение'&&nodeSearch(o.designation)===nodeSearch(r.designation)&&o.family===r.family&&o.width_kind===r.width_kind&&['bore_mm','outer_mm','width_mm'].every(k=>o.dimensions_mm[k]===r.dimensions_mm[k]));
}
