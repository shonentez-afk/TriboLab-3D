import {useEffect,useMemo,useRef,useState} from 'react';
import {rpc} from './api';
import {LocaleNumber,nkeLabel} from './focused_method';
import {kind,basisLabel,statuses} from './result_labels';
import type {FieldSpec,Method,Param,Catalog,MethodScope,ReferenceRow,ReferenceQuantity} from './types';
import {ReferenceLookup,BearingVolumeAssistant} from './reference_lookup';
import {QuickScene,nodeLabels} from './quick_scene';
import type {QuickNodeKind} from './quick_scene';
import {previewFamilies} from './quick_geometry';
import type {AssemblyFamily} from './types';

type QuickField=FieldSpec&{optional?:boolean;when?:'hot';option_labels?:Record<string,string>};
type QuickSpec={scope_info?:MethodScope;id:string;enabled:boolean;shared:QuickField[];local:QuickField[];conditions:string[];nke_rows:Record<string,[number,number]>};
type QuickResult={method_id:string;scope:'formula_only';status:string;value:number|null;kind:string;basis:string;unit:string;formula:string;notes:string[];trace:Record<string,unknown>[];conditions:string[];source_location:string;source_url:string|null;review:string;production_approved:false;applicability_verified:false;report_compatible:false;input:{shared:Record<string,Param>;params:Record<string,Param>};mass_equivalent_g?:number;planning?:Record<string,number|boolean>};
type Values=Record<string,Param>;
const fmt=(n:number|null|undefined)=>n==null?'—':n!==0&&Math.abs(n)<1e-6?n.toExponential(5).replace('.',','):n.toLocaleString('ru-RU',{maximumFractionDigits:6});
const units:Record<string,string>={g:'г',h:'ч',cm3:'см³','g/cm3':'г/см³','cm3/h':'см³/ч','g/h':'г/ч',rpm:'об/мин',mm:'мм',kg:'кг','degC':'°C','1':''};
const unit=(s?:string)=>s?(units[s]??s):'';
const choices:Record<string,string>={
 yes:'Да',no:'Нет',week:'Неделя',month:'Месяц',year:'Год',conservative:'Консервативная',special:'Специальная',
 base:'Базовая доза',plus20:'С увеличением на 20%',horizontal:'Горизонтально',vertical:'Вертикально','45deg':'45°',
 below80:'Менее 80%', '80to90':'80–90%',condensation:'Конденсация',water:'Вода',
 light_nonabrasive:'Небольшое неабразивное',heavy_nonabrasive:'Сильное неабразивное',light_abrasive:'Небольшое абразивное',heavy_abrasive:'Сильное абразивное',
 single:'Индивидуальная',central_approved:'Централизованная (подтверждённая)',inner:'Внутреннее кольцо',outer_confirmed:'Наружное кольцо (подтверждённое)',
 ball:'Шариковый',roller:'Роликовый',tapered:'Конический',cyl_axial:'Цилиндрический, осевая нагрузка',cyl_floating:'Цилиндрический, плавающая опора',cyl_full:'Цилиндрический, без сепаратора',cyl_locating:'Цилиндрический, фиксирующая опора',needle_cage:'Игольчатый с сепаратором',srb_213_222_238_239:'Сферический 213/222/238/239',srb_223_230_231_232_240_248_249:'Сферический 223/230/231/232/240/248/249',srb_241:'Сферический 241',srb_axial:'Сферический, осевая нагрузка',srb_large_230_231_232_240_248_249:'Сферический крупный 230/231/232/240/248/249',srb_large_238_239:'Сферический крупный 238/239',srb_large_241:'Сферический крупный 241',thrust_ball:'Упорный шариковый',thrust_cyl_needle:'Упорный цилиндрический / игольчатый',thrust_spherical:'Упорный сферический',
};
const planningLabels:Record<string,string>={annual_average_g:'Расход за год, г',cartridge_operating_h:'Ресурс картриджа, ч',strokes_exact:'Расчётное число ходов',daily_g:'Расход за сутки, г',cartridge_feed_hours:'Ресурс картриджа, ч',cartridge_days:'Ресурс картриджа, дни',dose_g:'Доза, г',average_feed_g_h:'Средняя подача, г/ч',g_per_stroke:'Масса за ход, г',floor_strokes:'Ходов с округлением вниз',ceil_strokes:'Ходов с округлением вверх',floor_mass:'Масса при округлении вниз, г',ceil_mass:'Масса при округлении вверх, г',floor_within_tolerance:'Округление вниз в допуске',ceil_within_tolerance:'Округление вверх в допуске',interval_days:'Интервал, дней',ppr_cycles:'Циклы ППР',ppr_days:'Дни ППР',remaining_hours:'Остаток, ч',operations_per_support_average:'Операций на опору в год'};
function localValues(s:QuickSpec,values:Values){return Object.fromEntries(s.local.map(f=>[f.key,f.type==='number'&&f.min===f.max?f.min??null:values[f.key]??null]))}
function visibleShared(s:QuickSpec,values:Values){return s.shared.filter(f=>f.when!=='hot'||(typeof values.temperature_c==='number'&&values.temperature_c>70))}
function Field({f,value,onChange,rows}:{f:QuickField;value:Param;onChange:(v:Param)=>void;rows:QuickSpec['nke_rows']}){
 const label=f.label+(unit(f.unit)?', '+unit(f.unit):'');
 if(f.type==='number'&&f.min===f.max)return <div className="simple-fixed"><small>{f.label}</small><b>{fmt(f.min)} {unit(f.unit)}</b></div>;
 if(f.type==='number')return <LocaleNumber label={label} value={typeof value==='number'?value:null} min={f.min} max={f.max} onChange={onChange}/>;
 if(f.type==='choice')return <label className="field"><span>{f.label}</span><select aria-label={f.label} value={String(value??'')} onChange={e=>onChange(e.target.value||null)}><option value="">Выберите…</option>{f.options?.map(o=><option key={o} value={o}>{rows[o]?nkeLabel(o)+' · a='+rows[o][0]+', b='+rows[o][1]:f.option_labels?.[o]??choices[o]??o}</option>)}</select></label>;
 return <label className="field"><span>{f.label}</span><input aria-label={f.label} value={String(value??'')} onChange={e=>onChange(e.target.value)}/></label>;
}
function resultReason(r:QuickResult){
 if(r.method_id==='Q-SKF-SIDE')return 'Боковая подача: коэффициент 0,005. Другой маршрут, чем через кольцо.';
 if(r.method_id==='Q-SKF-RING')return 'Подача через кольцо: коэффициент 0,002. Не заменяет боковую подачу.';
 if(r.method_id==='T-SKF'||r.method_id==='T-SNR')return 'Собственный базовый интервал и поправки источника.';
 return basisLabel(r.basis);
}
const traceLabels:Record<string,string>={D:'Наружный диаметр D, мм',B:'Ширина B, мм',d:'Внутренний диаметр d, мм',n:'Частота вращения n, об/мин',k:'Коэффициент k',a:'Коэффициент a',b:'Коэффициент b',rho:'Плотность ρ, г/см³',V:'Свободный объём V, см³',phi:'Доля заполнения φ',base_hours:'Базовый ресурс, ч',F_T:'Поправка температуры',F_env:'Поправка условий',fraction:'Доля ресурса',base:'Базовое значение',n_dm_bf:'n × dₘ × bf',fb:'Базовый интервал SNR, ч',te:'Коэффициент Te',ta:'Коэффициент Ta',tt:'Коэффициент Tt',bearing_volume:'Объём подшипника, см³',housing_volume:'Объём корпуса, см³',free_volume_cm3:'Свободный объём, см³'};
function substitution(r:QuickResult){
 const t=Object.assign({},...r.trace) as Record<string,unknown>;
 const f=(k:string)=>typeof t[k]==='number'?fmt(t[k] as number):null;
 if(r.status!=='arithmetic')return null;
 if(['Q-SKF-SIDE','Q-SKF-RING','Q-SKF-SEALED-SRB'].includes(r.method_id)&&f('k')&&f('D')&&f('B'))return f('k')+' × '+f('D')+' × '+f('B')+' = '+fmt(r.value)+' '+unit(r.unit);
 if(['Q-FILL','Q-RENEW'].includes(r.method_id)&&f('rho')&&f('V')&&f('phi'))return f('rho')+' × '+f('V')+' × '+f('phi')+' = '+fmt(r.value)+' '+unit(r.unit);
 if(r.method_id.startsWith('T-NKE-')&&f('a')&&f('b')&&f('d')&&f('n')&&f('base_hours')){
  const base=f('a')+' × 10⁶ / ('+f('n')+' × √'+f('d')+') − '+f('b')+' × '+f('d')+' = '+f('base_hours')+' ч';
  return r.method_id==='T-NKE-INITIAL'&&f('F_T')&&f('fraction')&&f('F_env')?base+'; '+f('base_hours')+' × '+f('fraction')+' × '+f('F_T')+' × '+f('F_env')+' = '+fmt(r.value)+' ч':base;
 }
 if(r.method_id==='T-SNR'&&['fb','te','ta','tt'].every(k=>f(k)))return ['fb','te','ta','tt'].map(k=>f(k)).join(' × ')+' = '+fmt(r.value)+' '+unit(r.unit);
 return null;
}
function Trace({result}:{result:QuickResult}){
 if(!result.trace.length)return <p>Дополнительных численных шагов нет.</p>;
 return <div className="simple-trace">{result.trace.map((step,i)=><dl key={i}>{Object.entries(step).map(([k,v])=><div key={k}><dt>{traceLabels[k]??k}</dt><dd>{typeof v==='number'?fmt(v):typeof v==='string'?v:Array.isArray(v)?v.map(q=>typeof q==='number'?fmt(q):String(q)).join(' · '):JSON.stringify(v)}</dd></div>)}</dl>)}</div>
}
export function SimpleCalculator({methods,catalog,active,connected,hasDraft,onTransfer,onLab}:{methods:Method[];active:boolean;catalog?:Catalog|null;connected:boolean;hasDraft:boolean;onTransfer:(m:Method,shared:Values,local:Values)=>void;onLab:()=>void}){
 const [specs,setSpecs]=useState<QuickSpec[]>([]),[loadError,setLoadError]=useState(''),[id,setId]=useState('Q-SKF-SIDE'),[search,setSearch]=useState('');
 const [shared,setShared]=useState<Values>({}),[local,setLocal]=useState<Record<string,Values>>({});
 const [results,setResults]=useState<Record<string,QuickResult>>({}),[marked,setMarked]=useState<string[]>([]),[error,setError]=useState(''),[busy,setBusy]=useState(false),[transferAsk,setTransferAsk]=useState(false);
 const [objectFilter,setObjectFilter]=useState(''),[selectedBearing,setSelectedBearing]=useState<ReferenceRow|null>(null),[origins,setOrigins]=useState<Record<string,Record<string,string>>>({});
 const [node,setNode]=useState<QuickNodeKind>('bare'),[housing,setHousing]=useState<AssemblyFamily>('split'),[selectedHousing,setSelectedHousing]=useState<ReferenceRow|null>(null),[manualName,setManualName]=useState(''),[housingName,setHousingName]=useState('');
 const resultRef=useRef<HTMLElement>(null);
 useEffect(()=>{if(!connected)return;let live=true;void rpc<QuickSpec[]>('method.quick.specs').then(s=>{if(live)setSpecs(s)}).catch(e=>{if(live)setLoadError(String(e))});return()=>{live=false}},[connected]);
 const byId=useMemo(()=>new Map(specs.map(s=>[s.id,s])),[specs]);
 const cards=useMemo(()=>methods.filter(m=>byId.get(m.id)?.enabled),[methods,byId]);
 const method=cards.find(m=>m.id===id),spec=byId.get(id);
 const candidates=cards.filter(m=>m.id===id||((!objectFilter||byId.get(m.id)?.scope_info?.object===objectFilter)&&(m.name+' '+m.id+' '+(kind[m.kind]??m.kind)).toLocaleLowerCase('ru').includes(search.toLocaleLowerCase('ru').trim())));
 const objects=[...new Map(specs.filter(s=>s.enabled&&s.scope_info).map(s=>[s.scope_info!.object,s.scope_info!.label])).entries()];
 const groups=[...new Set(candidates.map(m=>m.kind))];
 const result=results[id],params=spec?localValues(spec,local[id]??{}):{};
 const fields=spec?visibleShared(spec,shared):[];
 const input=Object.fromEntries(fields.map(f=>[f.key,shared[f.key]??null]));
 const mainFields=fields.filter(f=>!f.optional),optionalFields=fields.filter(f=>f.optional);
 function invalidate(key:string){
  setResults(old=>Object.fromEntries(Object.entries(old).filter(([mid])=>!byId.get(mid)?.shared.some(f=>f.key===key))));
 }
 function clearAssistedBearing(){
  setSelectedBearing(null);
  setLocal(old=>Object.fromEntries(Object.entries(old).map(([mid,v])=>[mid,Object.fromEntries(Object.entries(v).filter(([k])=>!origins[mid]?.[k]?.startsWith('Подшипник: ')))])));
  setOrigins(old=>Object.fromEntries(Object.entries(old).map(([mid,v])=>[mid,Object.fromEntries(Object.entries(v).filter(([,v])=>!v.startsWith('Подшипник: ')))])));
  setResults(old=>Object.fromEntries(Object.entries(old).filter(([mid])=>!Object.values(origins[mid]??{}).some(v=>v.startsWith('Подшипник: ')))));
 }
 function changeShared(key:string,value:Param){if(Object.is(shared[key]??null,value))return;if(['bore_mm','outer_mm','width_mm','family'].includes(key))clearAssistedBearing();setShared(old=>({...old,[key]:value}));invalidate(key);setError('');setTransferAsk(false)}
 function changeLocal(key:string,value:Param){if(Object.is(local[id]?.[key]??null,value))return;setLocal(old=>({...old,[id]:{...old[id],[key]:value}}));setOrigins(old=>{const v={...old[id]};delete v[key];return {...old,[id]:v}});setResults(old=>{const next={...old};delete next[id];return next});setError('');setTransferAsk(false)}
 function applyBearing(row:ReferenceRow){
  if(!spec)return;clearAssistedBearing();setSelectedBearing(row);setManualName('');
  const keys=['bore_mm','outer_mm','width_mm','family'];
  setShared(old=>{const n={...old};for(const k of keys)delete n[k];for(const k of keys)n[k]=k==='family'?row.family:row.dimensions_mm[k]??null;return n});
  setLocal(old=>{const v={...old[id]};for(const [k,target] of Object.entries(spec.scope_info?.volume_inputs??{}))if(target==='bearing')delete v[k];for(const k of ['mass_kg','nmax'])if(spec.local.some(f=>f.key===k))delete v[k];return {...old,[id]:v}});
  const values:Values={};
  if(spec.local.some(f=>f.key==='mass_kg')&&row.source_level==='manufacturer_web_text'&&row.construction==='open'&&row.metal_cage===true&&row.mass_kg!=null)values.mass_kg=row.mass_kg;
  if(id==='Q-NSK-INIT'&&row.grease_limit_rpm!=null)values.nmax=row.grease_limit_rpm;
  setLocal(old=>({...old,[id]:{...old[id],...values}}));
  setOrigins(old=>({...old,[id]:{...old[id],...Object.fromEntries(Object.keys(values).map(k=>[k,'Подшипник: '+row.manufacturer+' '+row.designation+'; '+row.source_url]))}}));
  setResults({});setError('');setTransferAsk(false);
 }
 function applyVolume(key:string,value:number,source:string){changeLocal(key,value);setOrigins(old=>({...old,[id]:{...old[id],[key]:'Подшипник: '+source}}))}
 function invalidateVolume(key:string){if(origins[id]?.[key]?.startsWith('Подшипник: Оценка SKF'))changeLocal(key,null)}
 function clearHousing(){
  setSelectedHousing(null);setHousingName('');setResults({});setLocal(old=>Object.fromEntries(Object.entries(old).map(([mid,v])=>[mid,Object.fromEntries(Object.entries(v).filter(([k])=>k!=='housing_volume'&&!(origins[mid]?.[k]?.startsWith('Корпус: '))))])));setOrigins(old=>Object.fromEntries(Object.entries(old).map(([mid,v])=>[mid,Object.fromEntries(Object.entries(v).filter(([,v])=>!v.startsWith('Корпус: ')))])));
 }
 function chooseNode(value:QuickNodeKind){if(value===node)return;clearHousing();setNode(value);setHousing(value==='insert'?'pillow':value==='split'?'split':'unknown');setError('');setTransferAsk(false)}
 function applyObject(row:ReferenceRow){clearHousing();setSelectedHousing(row);setHousingName('');if(row.family==='multi_bearing'){setNode('multi');setHousing('unknown')}else if(row.kind==='unit'||row.kind==='insert'){setNode('insert');const k=row.housing_style??'';setHousing(/FL/.test(k)?'flange2':/F/.test(k)?'flange4':/T/.test(k)?'take_up':k?'pillow':'unknown')}else{setNode(row.family==='split'?'split':'custom');setHousing(row.family==='split'?'split':'unknown')}setTransferAsk(false)}
 function applyQuantity(row:ReferenceRow,q:ReferenceQuantity){
  const mid=q.operation==='initial'?'Q-OEM-INITIAL':'Q-OEM-RELUBE';
  if(!byId.get(mid)?.enabled||q.unit!=='g')return;
  applyObject(row);setLocal(old=>({...old,[mid]:{...old[mid],value:q.value}}));setOrigins(old=>({...old,[mid]:{...old[mid],value:'Корпус: '+row.manufacturer+' '+row.designation+'; '+(q.housing_fill_percent!=null?q.housing_fill_percent+'% корпуса; ':'')+q.scope+'; '+row.source_locator+'; '+row.source_url}}));setResults(old=>{const n={...old};delete n[mid];return n});setObjectFilter('');setSearch('');choose(mid);
 }
 function choose(mid:string){setId(mid);setError('');setTransferAsk(false)}
 async function calculate(){
  if(!method||!spec?.enabled||!connected||busy)return;
  setBusy(true);setError('');setTransferAsk(false);
  setResults(old=>{const next={...old};delete next[id];return next});
  try{
   const r=await rpc<QuickResult>('method.quick.calculate',{id,shared:input,params});
   if(r.scope!=='formula_only'||r.method_id!==id||r.production_approved!==false||r.applicability_verified!==false||r.report_compatible!==false)throw Error('Неверный формат ответа');
   setResults(old=>({...old,[id]:r}));
   requestAnimationFrame(()=>resultRef.current?.scrollIntoView({block:'nearest'}));
  }catch(e){setError(String(e instanceof Error?e.message:e))}finally{setBusy(false)}
 }
 function transfer(){if(!method||!spec)return;setTransferAsk(false);const source=origins[id]?.value;onTransfer(method,input,source?{...params,equipment:source,reading_ref:source}:params)}
 const bearingVolumeKey=Object.entries(spec?.scope_info?.volume_inputs??{}).find(([,v])=>v==='bearing')?.[0];
 const needsBearing=true;
 const needsHousing=node!=='bare'||!!spec?.scope_info&&['assembly','housing','insert','seal','machine'].includes(spec.scope_info.object)||spec?.scope_info?.mounting==='housing_required';
 const selectedNKE=typeof params.series==='string'?spec?.nke_rows[params.series]:undefined;
 const sharedField=(f:QuickField)=><div key={f.key} data-simple-input={f.key}><Field f={f} value={shared[f.key]??null} onChange={v=>changeShared(f.key,v)} rows={{}}/></div>;
 return <section className="simple-calculator" data-testid="simple-calculator">
 <section className="panel quick-object" data-testid="quick-object">
  <div className="quick-object-head"><label className="field"><span>Объект смазывания (необязательно)</span><select aria-label="Объект смазывания" value={node} disabled={busy} onChange={e=>chooseNode(e.target.value as QuickNodeKind)}>{Object.entries(nodeLabels).map(([k,v])=><option key={k} value={k}>{v}</option>)}</select></label><div><small>Подшипник</small><b data-testid="quick-bearing-name">{selectedBearing?selectedBearing.manufacturer+' '+selectedBearing.designation:manualName||'Ручной ввод'}</b></div>{node!=='bare'&&<div><small>Корпус / узел</small><b>{selectedHousing?selectedHousing.manufacturer+' '+selectedHousing.designation:housingName||'Не выбран'}</b></div>}</div>
  {needsBearing&&<details className="reference-help" data-testid="simple-bearing-reference"><summary>Найти подшипник в справочнике{selectedBearing?' · '+selectedBearing.designation:''}</summary><ReferenceLookup catalog={catalog} mode="bearing" onBearing={applyBearing}/></details>}
  {needsHousing&&<details className="reference-help" data-testid="simple-housing-reference"><summary>Найти корпус, узел и каталожное количество</summary><ReferenceLookup catalog={catalog} mode="housing" onQuantity={applyQuantity} onObject={applyObject}/><p className="muted">Свободная полость требует подтверждённого внутреннего объёма. Каталожную порцию нельзя вводить вместо объёма.</p></details>}
  <details className="reference-help" data-testid="quick-manual"><summary>Ручной ввод / уточнение геометрии для 3D</summary><fieldset className="simple-fields" disabled={busy}>
  <label className="field"><span>Обозначение (по желанию)</span><input aria-label="Обозначение для 3D" value={selectedBearing?.designation??manualName} onChange={e=>{clearAssistedBearing();setManualName(e.target.value)}}/></label>
  <label className="field"><span>Тип для 3D</span><select aria-label="Тип для 3D" value={String(shared.family??'')} onChange={e=>changeShared('family',e.target.value||null)}><option value="">Не задан</option>{Object.entries(previewFamilies).filter(([k])=>k!=='insert').map(([k,v])=><option key={k} value={k}>{v}</option>)}</select></label>
  {['bore_mm','outer_mm','width_mm'].map((k,i)=><LocaleNumber key={k} label={['3D: d, мм','3D: D, мм','3D: ширина, мм'][i]} value={typeof shared[k]==='number'?shared[k] as number:null} min={.000001} onChange={v=>changeShared(k,v)}/>)}
  <LocaleNumber label="3D: обороты, об/мин" value={typeof shared.rpm==='number'?shared.rpm:null} min={0} onChange={v=>changeShared('rpm',v)}/>
  {node!=='bare'&&<><label className="field"><span>Обозначение корпуса</span><input aria-label="Обозначение корпуса для 3D" value={selectedHousing?.designation??housingName} onChange={e=>{clearHousing();setHousingName(e.target.value)}}/></label><label className="field"><span>Типовая форма корпуса</span><select aria-label="Типовая форма корпуса" value={housing} onChange={e=>{clearHousing();setHousing(e.target.value as AssemblyFamily)}}>{Object.entries({unknown:'Не задана',split:'Разъёмный',pillow:'Стоечный',flange2:'Фланец 2 болта',flange4:'Фланец 4 болта',take_up:'Натяжной'}).map(([k,v])=><option key={k} value={k}>{v}</option>)}</select></label></>}
  </fieldset><p className="muted">Ручные поля не обязательны для формулы. Внутренняя геометрия G1 условна. Для B/T/H используйте ширину, соответствующую выбранной методике.</p></details>
 </section>
 <div className="quick-workbench"><section className="panel simple-method">
  <div className="simple-selector"><label className="field"><span>Методика</span><select aria-label="Методика калькулятора" value={method?.id??''} disabled={!connected||busy||!cards.length} onChange={e=>choose(e.target.value)}>{!cards.length&&<option value="">Загрузка методик…</option>}{groups.map(g=><optgroup key={g} label={kind[g]??g}>{candidates.filter(m=>m.kind===g).map(m=><option key={m.id} value={m.id}>{m.name}</option>)}</optgroup>)}</select></label><label className="field"><span>Найти по названию</span><input aria-label="Поиск в калькуляторе" value={search} disabled={busy} placeholder="SKF, NKE, периодичность…" onChange={e=>setSearch(e.target.value)}/></label></div>
  <details className="reference-help"><summary>Фильтр по объекту расчёта</summary><label className="field"><span>Объект методики</span><select aria-label="Объект методики" value={objectFilter} onChange={e=>{setObjectFilter(e.target.value);if(e.target.value&&spec?.scope_info?.object!==e.target.value){const m=cards.find(m=>byId.get(m.id)?.scope_info?.object===e.target.value);if(m)choose(m.id)}}}><option value="">Все объекты</option>{objects.map(([k,v])=><option key={k} value={k}>{v}</option>)}</select></label></details>
  {loadError&&<p className="notice">Калькулятор недоступен: {loadError}</p>}
  {method&&spec&&<><h2 className="simple-title">{method.name}</h2><p className="simple-formula" data-testid="simple-formula">{method.formula}</p>
   {spec.scope_info&&<p className="method-scope" data-testid="method-scope"><b>{spec.scope_info.label}</b> · {spec.scope_info.description}</p>}
   {bearingVolumeKey&&<BearingVolumeAssistant key={id+':'+(selectedBearing?.id??'manual')} bearing={selectedBearing} onApply={(v,source)=>applyVolume(bearingVolumeKey,v,source)} onInvalidate={()=>invalidateVolume(bearingVolumeKey)}/>}
   {Object.values(origins[id]??{}).length>0&&<div className="reference-applied" data-testid="reference-applied"><small>Источник подставленных значений</small>{[...new Set(Object.values(origins[id]??{}))].map(v=><p key={v}>{v}</p>)}</div>}
   <form onSubmit={e=>{e.preventDefault();void calculate()}}><fieldset disabled={busy} className="simple-fields">
    {mainFields.map(sharedField)}
    {spec.local.map(f=><div key={f.key} data-simple-local={f.key}><Field f={f} value={params[f.key]??null} onChange={v=>changeLocal(f.key,v)} rows={spec.nke_rows}/></div>)}
   </fieldset>
   {selectedNKE&&<p className="simple-coefficients" data-testid="simple-nke-coefficients">Таблица 9.5: a = {fmt(selectedNKE[0])}; b = {fmt(selectedNKE[1])}</p>}
   {optionalFields.length>0&&<details className="simple-optional"><summary>Дополнительно: пересчёт объёма в массу</summary><fieldset disabled={busy} className="simple-fields">{optionalFields.map(sharedField)}</fieldset></details>}
   <button type="submit" className="primary simple-calculate" disabled={!connected||busy}>{busy?'Расчёт…':'Рассчитать'}</button>
   </form>
   {error&&<p className="notice" data-testid="simple-error">{error}</p>}
   {result&&<section ref={resultRef} className="simple-result" data-testid="simple-result" data-status={result.status} aria-live="polite">
    <small>{result.status==='arithmetic'?'Расчёт по формуле':statuses[result.status]??result.status}</small>
    <strong data-testid="simple-result-value">{fmt(result.value)} {result.value!==null?unit(result.unit):''}</strong>
    {result.status==='arithmetic'?<>{substitution(result)&&<p className="simple-substitution" data-testid="simple-substitution">{substitution(result)}</p>}<p>Применимость к реальному узлу не подтверждена.</p>{result.mass_equivalent_g!=null&&<p>Эквивалент массы: {fmt(result.mass_equivalent_g)} г</p>}
    <label className="confirm"><input type="checkbox" aria-label="Добавить результат в сравнение" checked={marked.includes(id)} onChange={()=>setMarked(old=>old.includes(id)?old.filter(x=>x!==id):[...old,id])}/>Добавить в сравнение</label>
    {result.planning&&<details><summary>Дополнительные результаты</summary><div className="simple-derived">{Object.entries(result.planning).map(([k,v])=><div key={k}><small>{planningLabels[k]??k}</small><b>{typeof v==='number'?fmt(v):v?'Да':'Нет'}</b></div>)}</div></details>}
    </>:<p>{result.notes.at(-1)}</p>}
   </section>}
   <details className="simple-source" data-testid="simple-source"><summary>Как считать, источник и условия применения</summary><p>{method.notes}</p><p><b>Формула:</b> {method.formula}</p><p><b>Источник:</b> {method.source_location||'Инженерная формула'}</p>{method.source_url&&<p className="url">{method.source_url}</p>}
    {spec.conditions.length>0&&<><b>Перед применением необходимо подтвердить:</b><ul>{spec.conditions.map(c=><li key={c}>{c}</li>)}</ul></>}
    {result&&<details><summary>Ход расчёта</summary><Trace result={result}/></details>}
   </details>
  </>}
  <p className="simple-caution">Калькулятор вычисляет арифметику методики. Для производственной нормы нужны проверка условий и полный паспорт.</p>
 </section><section className="panel quick-visual"><QuickScene active={active} values={shared} node={node} housing={housing} method={method} result={result}/></section></div>
 {marked.length>0&&<section className="panel simple-comparison" data-testid="simple-comparison"><h2>Сравнение ({marked.length})</h2><p className="muted">Только отмеченные результаты. Разные операции и способы подачи не усредняются.</p><div className="simple-compare-list">{marked.map(mid=>{const r=results[mid];return <div className="simple-compare-row" data-testid="simple-compare-row" data-method-id={mid} data-state={r?.status==='arithmetic'?'current':'stale'} key={mid}><div><button type="button" className="simple-text-button" onClick={()=>choose(mid)} disabled={busy}>{cards.find(m=>m.id===mid)?.name??mid}</button>{r?.status==='arithmetic'?<><b data-testid="simple-compare-value">{fmt(r.value)} {unit(r.unit)}</b><small>{r.formula} · {resultReason(r)}</small></>:<small>Требуется пересчёт</small>}</div><button type="button" aria-label={'Убрать из сравнения '+mid} onClick={()=>setMarked(old=>old.filter(x=>x!==mid))}>×</button></div>})}</div></section>}
 <section className="panel simple-advanced"><div><b>Подробный расчёт и 3D</b><p className="muted">Перенесите введённые значения в паспорт или откройте отдельную 3D-лабораторию. Существующие черновики — в разделе «Проекты».</p></div><div className="actions"><button type="button" disabled={busy||!method} onClick={()=>hasDraft?setTransferAsk(true):transfer()}>Перенести введённые данные</button><button type="button" disabled={busy} onClick={onLab}>3D-лаборатория</button></div>
 {transferAsk&&<div className="notice"><p>Заменить текущий рабочий черновик введёнными данными? Сохранённые паспорта и каталог не изменятся.</p><button type="button" onClick={transfer}>Перенести и заменить черновик</button> <button type="button" onClick={()=>setTransferAsk(false)}>Отмена</button></div>}
 </section>
 </section>
}
