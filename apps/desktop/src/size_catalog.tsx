import {useState} from 'react';
import {searchKey} from './node_context';
import type {Bearing,BearingSize,BearingSizes} from './types';

const labels:Record<string,string>={ball:'Шариковый',angular:'Радиально-упорный',self_aligning:'Самоустанавливающийся',cylindrical:'Цилиндрический',spherical:'Сферический',tapered:'Конический',thrust:'Упорный'};
const mm=(value:number|null)=>value===null?'—':value.toLocaleString('ru-RU',{maximumFractionDigits:4});
function toBearing(row:BearingSize,source:BearingSizes['source']):Bearing{
 const {designation,family,bore_mm,outer_mm,width_mm,width_kind}=row;
 return {designation,family,bore_mm,outer_mm,width_mm,width_kind,construction:'unknown',
  serviceable:null,side:null,ring:null,metal_cage:null,housing_applicable:null,single_row_deep_groove:null,
  reference:'Только номинальные размеры · '+source.name+' · '+source.version+' · CC BY 4.0 · '+row.source_url};
}
export function SizeCatalog({catalog,readOnly,onApply,queryOverride}:{catalog:BearingSizes|undefined;readOnly:boolean;queryOverride?:string;onApply:(v:Bearing)=>void}){
 const [localQuery,setQuery]=useState(''),[family,setFamily]=useState(''),[selected,setSelected]=useState<{key:string;row:BearingSize}|null>(null);
 if(!catalog)return null;
 const key=searchKey(queryOverride??localQuery);
 const current=selected?.key===key?selected.row:null;
 const matches=key||family?catalog.items.filter(row=>(!key||searchKey(row.designation).includes(key))&&(!family||row.family===family)):null;
 // Exact designation comes first. Do not remove suffixes or use aliases as products.
 const visible=matches?[...matches].sort((a,b)=>Number(searchKey(b.designation)===key)-Number(searchKey(a.designation)===key)).slice(0,30):[];
 return <section className="panel" data-testid="bearing-sizes">
  {queryOverride===undefined?<h2>Справочник размеров подшипников · {catalog.items.length}</h2>:<h3>Справочные размеры · {catalog.items.length}</h3>}
  <p className="muted">Можно выбрать размеры без 3D-модели. Это стандартные габариты, не подтверждение производителя, исполнения или совместимости с корпусом.</p>
  <div className="fields">
   {queryOverride===undefined&&<label className="field"><span>Типоразмер (например, 30205)</span><input aria-label="Поиск типоразмера" type="search" value={localQuery} onChange={e=>{setQuery(e.target.value);setSelected(null)}}/></label>}
   <label className="field"><span>Семейство</span><select aria-label="Семейство типоразмера" value={family} onChange={e=>{setFamily(e.target.value);setSelected(null)}}><option value="">Все</option>{Object.entries(labels).map(([k,v])=><option key={k} value={k}>{v}</option>)}</select></label>
  </div>
  {!matches?<p className="muted">Введите обозначение или выберите семейство.</p>:matches.length===0?<p>Нет совпадения. Суффиксы не заменяются автоматически; используйте ручной ввод.</p>:<>
   <p className="muted">Найдено: {matches.length}{matches.length>visible.length?' · показаны первые '+visible.length+', уточните запрос':''}</p>
   <div className="cataloglist">{visible.map(r=><button type="button" aria-pressed={current===r} key={r.designation} onClick={()=>setSelected({key,row:r})}>{r.designation} · {mm(r.bore_mm)} × {mm(r.outer_mm)} × {mm(r.width_mm)} мм ({r.width_kind})</button>)}</div>
  </>}
  {current&&<div data-testid="selected-bearing-size">
   <h3>{current.designation} · {labels[current.family]}</h3>
   <p>d {mm(current.bore_mm)} мм · D {mm(current.outer_mm)} мм · {current.width_kind} {mm(current.width_mm)} мм</p>
   {current.width_kind==='T'&&<p>Полная ширина T. Внутреннее кольцо B: {mm(current.cone_width_mm)} мм. Наружное C: {mm(current.cup_width_mm)} мм.</p>}
   <p className="url">{current.source_url}</p>
   <button type="button" className="primary" disabled={readOnly} onClick={()=>onApply(toBearing(current,catalog.source))}>Вставить размеры в узел</button>
  </div>}
  <p className="muted">Источник: {catalog.source.name}, {catalog.source.version}, CC BY 4.0 · <span className="url">{catalog.source.url}</span></p>
 </section>;
}
