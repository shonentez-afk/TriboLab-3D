import {useMemo,useState} from 'react';
import {quickCadCatalog,cadChoiceLabel} from './quick_catalog_cad';
import {openDgbbModels,dgbbReferenceRow} from './open_dgbb_catalog';
import {referenceRows,canApplyBearing} from './reference_lookup';
import {nodeSearch} from './quick_node_model';
import type {Catalog,ReferenceRow,OEMKit} from './types';
import type {QuickCadChoice} from './cad_exact_identity';
type Entry={id:string;label:string;search:string;note:string;rank:number;cad?:QuickCadChoice;kit?:OEMKit;row?:ReferenceRow};
const dim=(d:number,D:number,B:number)=>d+' × '+D+' × '+B+' мм';
export function QuickNodePicker({catalog,bearing,housing,disabled,onCad,onKit,onBearing,onHousing}:{catalog:Catalog|null|undefined;bearing:ReferenceRow|null;housing:ReferenceRow|null;disabled:boolean;onCad:(c:QuickCadChoice)=>void;onKit:(k:OEMKit)=>void;onBearing:(r:ReferenceRow)=>void;onHousing:(r:ReferenceRow)=>void}){
 const [query,setQuery]=useState(''),[limit,setLimit]=useState(12);
 const entries=useMemo<Entry[]>(()=>[
 ...quickCadCatalog.map(c=>({id:c.key,label:cadChoiceLabel(c),search:[c.manufacturer,c.housing,c.assembly,c.bearing,c.adapter,c.seal,c.shaft_mm].filter(v=>v!=null).join(' '),note:dim(c.bore_mm,c.outer_mm,c.width_mm)+' · 3D',rank:0,cad:c})),
 ...openDgbbModels.map(m=>{const row=dgbbReferenceRow(m);return {id:row.id,label:row.manufacturer+' '+row.designation,search:row.manufacturer+' '+row.designation,note:dim(m.d_mm,m.D_mm,m.B_mm)+' · 3D',rank:0,row}}),
 ...(catalog?.node_kits??[]).filter(k=>!quickCadCatalog.some(c=>c.kind!=='bearing'&&c.manufacturer===k.manufacturer&&nodeSearch(c.housing??'')===nodeSearch(k.housing)&&nodeSearch(c.bearing)===nodeSearch(k.bearing.designation)&&c.shaft_mm===k.shaft_mm&&c.adapter===k.adapter&&c.bore_mm===k.bearing.bore_mm&&c.outer_mm===k.bearing.outer_mm&&c.width_mm===k.bearing.width_mm)).map(k=>({id:'quick-kit:'+k.id,label:k.manufacturer+' '+k.designation+' · вал Ø'+k.shaft_mm,search:k.manufacturer+' '+k.designation+' '+k.housing+' '+k.bearing.designation,note:'Каталожный узел · без подтверждённой 3D-модели',rank:1,kit:k})),
 ...referenceRows(catalog).filter(r=>r.kind!=='bearing'||canApplyBearing(r)).map(r=>({id:r.id,label:r.manufacturer+' '+r.designation,search:r.manufacturer+' '+r.designation+' '+(r.insert_designation??''),note:r.kind==='bearing'?'Размеры из справочника · исполнение проверить':r.user_assembly?.bearing_ref?'Сохранённый узел · без 3D':'Справочная карточка · комплектацию уточнить',rank:2,row:r}))
 ],[catalog]);
 const q=nodeSearch(query),matches=q?entries.filter(e=>nodeSearch(e.search+' '+e.label).includes(q)||query.trim().split(/\s+/).every(t=>nodeSearch(e.search+' '+e.label).includes(nodeSearch(t)))).sort((a,b)=>a.rank-b.rank||a.label.localeCompare(b.label,undefined,{numeric:true})):[];
 function apply(e:Entry){if(e.cad)onCad(e.cad);else if(e.kit)onKit(e.kit);else if(e.row?.kind==='bearing')onBearing(e.row);else if(e.row)onHousing(e.row);setQuery('');setLimit(12)}
 return <section className="quick-node-picker" data-testid="quick-node-picker">
 <label className="quick-node-search"><span>Узел / подшипник</span><input aria-label="Найти узел или подшипник" value={query} disabled={disabled} placeholder="SNL 520-617, UCP205, 6205…" onChange={e=>{setQuery(e.target.value);setLimit(12)}}/></label>
 {q&&<div className="quick-node-matches"><small>{matches.length?'Выберите точную комплектацию · '+matches.length:'Не найдено. Проверьте обозначение или используйте ручной ввод.'}</small>{matches.slice(0,limit).map(e=><button type="button" disabled={disabled} className="reference-row" key={e.id} data-node-choice={e.id} onClick={()=>apply(e)}><b>{e.label}</b><small>{e.note}</small></button>)}{matches.length>limit&&<button type="button" onClick={()=>setLimit(n=>n+20)}>Ещё результаты</button>}</div>}
 {(bearing||housing)&&<div className="quick-node-current" data-testid="quick-node-current"><b>{housing?housing.manufacturer+' '+housing.designation:''}{housing&&bearing?' · ':''}{bearing?bearing.designation:''}</b>{bearing&&<small> d/D/B: {bearing.dimensions_mm.bore_mm??'—'}/{bearing.dimensions_mm.outer_mm??'—'}/{bearing.dimensions_mm.width_mm??'—'} мм</small>}{housing?.dimensions_mm.shaft_mm!=null&&<small> · вал Ø{housing.dimensions_mm.shaft_mm} мм{housing.adapter?' · '+housing.adapter:''}</small>}</div>}
 </section>
}
