import {useMemo,useState} from 'react';
import {quickCadCatalog} from './quick_catalog_cad';
import {openDgbbModels,dgbbReferenceRow} from './open_dgbb_catalog';
import {referenceRows,canApplyBearing} from './reference_lookup';
import {nodeSearch,referenceLabel,cadGroupCode,groupCadMounts,standardOpenCoversNominal} from './quick_node_model';
import type {Catalog,ReferenceRow,OEMKit} from './types';
import type {QuickCadChoice} from './cad_exact_identity';
type Entry={id:string;code:string;label:string;search:string;note:string;rank:number;cad?:QuickCadChoice;kit?:OEMKit;row?:ReferenceRow};
type Group={code:string;entries:Entry[];rank:number};
// Only entries created from the local CAD registries qualify, not nominal
// dimensions, similar names, or unverified reference rows.
const has3d=(e:Entry)=>e.rank===0;
function ModelMark({group=false}:{group?:boolean}){
 return <span className="quick-model-mark" data-testid="quick-3d-badge" title={group?'Есть комплектации с локальной 3D-моделью':'В каталоге есть локальная 3D-модель'}><svg viewBox="0 0 16 16" width="13" height="13" fill="none" stroke="currentColor" strokeWidth="1.3" strokeLinejoin="round" aria-hidden="true"><path d="M8 1.5 14 5v6L8 14.5 2 11V5Z M2 5l6 3.5L14 5 M8 8.5v6"/></svg><span>3D</span></span>;
}
const dim=(d:number,D:number,B:number)=>d+' × '+D+' × '+B+' мм';
const isGeneric=(r:ReferenceRow)=>r.source_level==='nominal'||r.source_level==='prior_reference'||r.manufacturer==='Базовое исполнение';
export function QuickNodePicker({catalog,bearing,housing,disabled,onCad,onKit,onBearing,onHousing,onManual,manual}:{catalog:Catalog|null|undefined;bearing:ReferenceRow|null;housing:ReferenceRow|null;disabled:boolean;onCad:(c:QuickCadChoice)=>void;onKit:(k:OEMKit)=>void;onBearing:(r:ReferenceRow)=>void;onHousing:(r:ReferenceRow)=>void;onManual?:(query:string)=>void;manual?:{bearingName:string;housingName:string;nodeLabel:string;bore:number|null;outer:number|null;width:number|null;widthKind:string}}){
 const [query,setQuery]=useState(''),[limit,setLimit]=useState(12),[expanded,setExpanded]=useState('');
 const entries=useMemo<Entry[]>(()=>{
  const open=openDgbbModels.map(dgbbReferenceRow);
  return [
   ...quickCadCatalog.map(c=>({id:c.key,code:cadGroupCode(c),label:c.bearing,search:[c.manufacturer,c.housing,c.assembly,c.bearing,c.adapter,c.seal,c.shaft_mm].filter(v=>v!=null).join(' '),note:dim(c.bore_mm,c.outer_mm,c.width_mm),rank:0,cad:c})),
   ...open.map(row=>({id:row.id,code:row.designation,label:isGeneric(row)?row.designation+' · открытый':row.designation+' · '+row.manufacturer,search:row.manufacturer+' '+row.designation,note:dim(row.dimensions_mm.bore_mm,row.dimensions_mm.outer_mm,row.dimensions_mm.width_mm)+' · 3D',rank:0,row})),
   ...(catalog?.node_kits??[]).filter(k=>!quickCadCatalog.some(c=>c.kind!=='bearing'&&c.manufacturer===k.manufacturer&&nodeSearch(c.housing??'')===nodeSearch(k.housing)&&nodeSearch(c.bearing)===nodeSearch(k.bearing.designation)&&c.shaft_mm===k.shaft_mm&&c.adapter===k.adapter&&c.bore_mm===k.bearing.bore_mm&&c.outer_mm===k.bearing.outer_mm&&c.width_mm===k.bearing.width_mm)).map(k=>({id:'quick-kit:'+k.id,code:k.family==='split'?k.housing:k.designation,label:k.family==='split'?k.bearing.designation+' · вал Ø'+k.shaft_mm+' мм'+(k.adapter?' · '+k.adapter:''):k.designation,search:k.manufacturer+' '+k.designation+' '+k.housing+' '+k.bearing.designation,note:[k.bearing.bore_mm,k.bearing.outer_mm,k.bearing.width_mm].join(' × ')+' мм · источник '+k.manufacturer+' · без 3D',rank:1,kit:k})),
   ...referenceRows(catalog).filter(r=>(r.kind!=='bearing'||canApplyBearing(r))&&!standardOpenCoversNominal(r,open)).map(r=>({id:r.id,code:r.designation,label:referenceLabel(r)+(r.kind==='housing'?' · только корпус':r.source_level==='nominal'?' · стандартные размеры':''),search:r.manufacturer+' '+r.designation+' '+(r.insert_designation??''),note:r.source_level==='prior_reference'?'Требует сверки · без автоподстановки':r.user_assembly?.bearing_ref?'Сохранённый узел · без 3D':r.source_level==='nominal'?[r.dimensions_mm.bore_mm,r.dimensions_mm.outer_mm,r.dimensions_mm.width_mm].join(' × ')+' мм':'Данные источника '+r.manufacturer+' · без подтверждённой 3D-модели',rank:2,row:r}))
  ];
 },[catalog]);
 const q=nodeSearch(query);
 const matches=q?entries.filter(e=>nodeSearch(e.search+' '+e.code).includes(q)||query.trim().split(/\s+/).every(t=>nodeSearch(e.search+' '+e.code).includes(nodeSearch(t)))):[];
 const byCode=new Map<string,Group>();
 for(const e of matches){const key=nodeSearch(e.code);const g=byCode.get(key)??{code:e.code,entries:[],rank:e.rank};g.entries.push(e);g.rank=Math.min(g.rank,e.rank);byCode.set(key,g)}
 const groups=[...byCode.entries()].sort(([ak,a],[bk,b])=>Number(bk===q)-Number(ak===q)||a.rank-b.rank||a.code.localeCompare(b.code,undefined,{numeric:true}));
 function apply(e:Entry){if(e.cad)onCad(e.cad);else if(e.kit)onKit(e.kit);else if(e.row?.kind==='bearing')onBearing(e.row);else if(e.row)onHousing(e.row);setQuery('');setExpanded('');setLimit(12)}
 return <section className="quick-node-picker" data-testid="quick-node-picker">
 <label className="quick-node-search"><span>Узел / подшипник</span><input aria-label="Найти узел или подшипник" value={query} disabled={disabled} placeholder="SNL 520-617, UCP205, 6205…" onChange={e=>{setQuery(e.target.value);setExpanded('');setLimit(12)}}/></label>
 {onManual&&<button type="button" className="quick-text-link" data-testid="quick-manual-direct" disabled={disabled} onClick={()=>{onManual(query.trim());setQuery('');setExpanded('');setLimit(12)}}>Ввести по размерам</button>}
 {q&&groups.length===0&&<p className="notice" data-testid="quick-node-no-match-exact">Точного исполнения нет. Базовое обозначение без суффикса не заменяет закрытую или специальную модификацию. Укажите конструкцию и размеры по паспорту.</p>}
 {q&&<div className="quick-node-matches"><small>{groups.length?'Найдено: '+groups.length:'Не найдено. Проверьте обозначение или используйте ручной ввод.'}</small>{groups.slice(0,limit).map(([key,g])=>{
  const mounts=groupCadMounts(g.entries.flatMap(e=>e.cad?[e.cad]:[]));
  const other=g.entries.filter(e=>!e.cad);
  const count=mounts.length+other.length;
  const direct=count===1&&(!mounts.length||mounts[0].length===1)?g.entries[0]:null;
  const opened=expanded===key||(expanded===''&&key===q);
  if(direct)return <button type="button" disabled={disabled} className="reference-row" key={key} data-node-group={key} data-node-choice={direct.id} data-node-has-cad={String(has3d(direct))} onClick={()=>apply(direct)}><span className="quick-model-heading"><b>{direct.cad?g.code:direct.label}</b>{has3d(direct)&&<ModelMark/>}</span><small>{direct.note.replace(' · 3D','')}</small></button>;
  return <section className="quick-node-group" data-node-group={key} data-node-has-cad={String(g.entries.some(has3d))} key={key}>
   <button type="button" className="reference-row" disabled={disabled} aria-expanded={opened} onClick={()=>setExpanded(opened?'!closed':key)}><span className="quick-model-heading"><b>{g.code}</b>{g.entries.some(has3d)&&<ModelMark group/>}</span><small>{count} вариантов · открыть комплектации</small></button>
   {opened&&<div className="quick-node-variants">{mounts.map(variants=>{
    const c=variants[0];
    const mount=c.kind==='bearing'?'': ' · вал Ø'+c.shaft_mm+' мм'+(c.adapter?' · '+c.adapter:' · без втулки');
    return <div className="quick-node-variant" key={c.key} data-node-mount={c.key} data-node-has-cad="true"><span className="quick-model-heading"><b>{c.bearing}{mount}</b><ModelMark/></span><small>{dim(c.bore_mm,c.outer_mm,c.width_mm)}{c.kind!=='bearing'?' · '+(c.adapter?'Посадка через втулку '+c.adapter:'Прямая посадка без втулки'):''}</small>{c.kind!=='bearing'&&<small>Выберите комплект с нужным уплотнением:</small>}<div className="actions">{variants.map(v=><button type="button" key={v.key} data-node-choice={v.key} data-node-has-cad="true" disabled={disabled} onClick={()=>apply(g.entries.find(e=>e.id===v.key)!)}>{v.seal?'Выбрать · '+v.seal:variants.length>1?'Выбрать · без модели уплотнения':'Выбрать комплект'}</button>)}</div></div>
   })}{other.map(e=><button type="button" className="reference-row" key={e.id} data-node-choice={e.id} data-node-has-cad={String(has3d(e))} disabled={disabled} onClick={()=>apply(e)}><span className="quick-model-heading"><b>{e.label}</b>{has3d(e)&&<ModelMark/>}</span><small>{e.note.replace(' · 3D','')}</small></button>)}</div>}
  </section>
 })}{groups.some(([,g])=>g.entries.some(e=>e.cad?.kind==='split'))&&<p className="muted" data-testid="quick-node-compatibility">Показаны точные каталожные сочетания. Подшипник должен совпадать по наружному диаметру, ширине, исполнению отверстия и посадке; вал и втулка должны соответствовать комплекту. Другие сочетания не подтверждены этим каталогом. Отдельный подшипник выбирается без прежнего корпуса.</p>}{groups.length>limit&&<button type="button" onClick={()=>setLimit(n=>n+20)}>Ещё результаты</button>}</div>}
 {(bearing||housing||manual?.bearingName||manual?.housingName)&&<div className="quick-node-current" data-testid="quick-node-current">
  {housing&&<div className="dev92-node-line" data-testid="dev92-housing-identity"><span>Корпус / узел</span><b>{housing.designation}</b>{housing.dimensions_mm.shaft_mm!=null&&<small>вал Ø{housing.dimensions_mm.shaft_mm} мм{housing.adapter?' · '+housing.adapter:''}</small>}</div>}
  {bearing&&<div className="dev92-node-line" data-testid="dev92-bearing-identity"><span>Подшипник</span><b>{bearing.designation}</b><small data-testid="dev92-bearing-dimensions">d {bearing.dimensions_mm.bore_mm??'—'} · D {bearing.dimensions_mm.outer_mm??'—'} · {bearing.width_kind==='B'||bearing.width_kind==='T'||bearing.width_kind==='H'?bearing.width_kind:'Ширина'} {bearing.dimensions_mm.width_mm??'—'} мм</small></div>}
   {!housing&&manual?.housingName&&<div className="dev92-node-line" data-testid="dev131-manual-housing"><span>Корпус / узел · ручной ввод</span><b>{manual.housingName}</b><small>{manual.nodeLabel} · без подтверждённой комплектации</small></div>}
  {!bearing&&manual?.bearingName&&<div className="dev92-node-line" data-testid="dev131-manual-bearing"><span>Подшипник · ручной ввод</span><b>{manual.bearingName}</b><small>d {manual.bore??'—'} · D {manual.outer??'—'} · {manual.widthKind} {manual.width??'—'} мм</small></div>}
 </div>}
 </section>
}
