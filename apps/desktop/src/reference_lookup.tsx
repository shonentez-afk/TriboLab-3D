import {QuickSection} from './quick_sections';
import {useEffect,useMemo,useRef,useState} from 'react';
import {LocaleNumber} from './focused_method';
import {rpc} from './api';
import type {Catalog,ReferenceRow,ReferenceQuantity} from './types';
import {userReferenceRows} from './quick_catalog_model';
import {quickCadCatalog,cadChoiceLabel} from './quick_catalog_cad';
import {cadChoicesForHousing,withoutSupersededPrior,referenceLabel} from './quick_node_model';
import {openDgbbModels,dgbbReferenceRow} from './open_dgbb_catalog';
import type {QuickCadChoice} from './cad_exact_identity';
const norm=(s:string)=>s.toLocaleLowerCase('ru').replace(/\s/g,'');
const fmt=(n:number)=>n.toLocaleString('ru-RU',{maximumFractionDigits:6});
const dimNames:Record<string,string>={bore_mm:'d',outer_mm:'D',outer_ring_width_mm:'C (наружное кольцо)',overall_width_mm:'B1 (общая)',shaft_mm:'вал',seat_diameter:'посадка',seat_width:'ширина посадки',center_height:'высота оси',overall_length:'длина',overall_width:'ширина корпуса',overall_height:'высота корпуса',bolt_centres:'межосевое креплений',foot_height:'основание'};
const op:Record<string,string>={initial:'Первоначальная заправка',relube:'Пополнение',relube_minimum:'Минимум пополнения',oil_fill:'Заправка маслом'};
const scope:Record<string,string>={assembly:'Весь узел',bearing_point:'На одну позицию подшипника',housing:'Корпус',manufacturer_unspecified:'Состав полостей сверить по OEM'};
const levels:Record<string,string>={user_revision:'Моя ревизия · пользовательский источник',nominal:'Номинальный размер (не исполнение)',prior_reference:'Справочная запись · требуется сверка',manufacturer_web_text:'Данные производителя · текст',manufacturer_pdf_text:'Каталог производителя · текст',manufacturer_pdf_page_reviewed:'Каталог производителя · страница сверена'};
export function canApplyBearing(r:ReferenceRow){return r.kind==='bearing'&&r.width_kind===(r.family==='tapered'?'T':r.family==='thrust'?'H':'B')&&r.source_level!=='prior_reference'&&['ball','angular','self_aligning','cylindrical','spherical','needle','tapered','thrust'].includes(r.family)&&['bore_mm','outer_mm','width_mm'].every(k=>Number.isFinite(r.dimensions_mm[k])&&r.dimensions_mm[k]>0)&&r.dimensions_mm.outer_mm>r.dimensions_mm.bore_mm}
export function canApplyQuantity(r:ReferenceRow,q:ReferenceQuantity){return r.source_level==='manufacturer_web_text'&&q.unit==='g'&&((q.operation==='initial'&&q.scope==='assembly')||(q.operation==='relube'&&q.scope==='bearing_point'))&&Number.isFinite(q.value)&&q.value>0}
export function referenceRows(catalog:Catalog|null|undefined):ReferenceRow[]{
 return withoutSupersededPrior([...(catalog?.bearing_sizes?.items??[]).map((b):ReferenceRow=>({id:'nominal:'+b.designation,kind:'bearing',manufacturer:'Стандартный размер',designation:b.designation,family:b.family,width_kind:b.width_kind,dimensions_mm:Object.fromEntries(Object.entries({bore_mm:b.bore_mm,outer_mm:b.outer_mm,width_mm:b.width_mm}).filter((e):e is [string,number]=>typeof e[1]==='number')),source_url:b.source_url,source_locator:'MyBearings CC BY 4.0; '+catalog?.bearing_sizes?.source.version,source_level:'nominal',note:'Только номинальные размеры. Масса и исполнение не подтверждены.'})),...(catalog?.reference_library?.records??[]),...userReferenceRows(catalog)],quickCadCatalog,openDgbbModels.map(dgbbReferenceRow));
}
export function ReferenceLookup({catalog,mode='all',onBearing,onQuantity,onObject,onCadChoice}:{catalog:Catalog|null|undefined;mode?:'all'|'bearing'|'housing';onBearing?:(r:ReferenceRow)=>void;onQuantity?:(r:ReferenceRow,q:ReferenceQuantity)=>void;onObject?:(r:ReferenceRow)=>void;onCadChoice?:(c:QuickCadChoice)=>void}){
 const [query,setQuery]=useState(''),[selected,setSelected]=useState<string|null>(null),[limit,setLimit]=useState(12);
 const all=useMemo(()=>referenceRows(catalog),[catalog]);
 const rows=all.filter(r=>mode==='all'||(mode==='bearing'?r.kind!=='housing':r.kind!=='bearing'));
 const q=norm(query);
 const matches=q?rows.filter(r=>norm(r.manufacturer+r.designation+(r.insert_designation??'')).includes(q)):rows;
 const priority=(r:ReferenceRow)=>r.source_level==='user_revision'?-1:r.source_level==='manufacturer_web_text'?0:r.source_level==='nominal'?1:r.source_level==='prior_reference'?3:2;
 const sorted=q?[...matches].sort((a,b)=>Number(norm(b.designation)===q)-Number(norm(a.designation)===q)||priority(a)-priority(b)||a.designation.localeCompare(b.designation,undefined,{numeric:true})):matches;
 const chosen=rows.find(r=>r.id===selected);
 const cadChoices=chosen&&onCadChoice?cadChoicesForHousing(quickCadCatalog,chosen):[];
 return <section className="reference-lookup" data-testid={'reference-lookup-'+mode}>
 <label className="field"><span>Поиск обозначения</span><input aria-label="Поиск обозначения в справочнике" value={query} placeholder={mode==='housing'?'SNL 512-610, SNV, ZLG…':'22220, 6205, UCP205…'} onChange={e=>{setQuery(e.target.value);setSelected(null);setLimit(12)}}/></label>
 <small className="muted">{rows.length} справочных записей · {q?'Найдено: '+matches.length:'Введите обозначение'}</small>
 {q&&<div className="reference-matches">{sorted.slice(0,limit).map(r=><button type="button" className={'reference-row '+(r.id===selected?'selected':'')} key={r.id} aria-pressed={r.id===selected} data-reference-id={r.id} onClick={()=>setSelected(r.id)}><b>{referenceLabel(r)}</b><small>{levels[r.source_level]??r.source_level}{r.source_level.startsWith('manufacturer_')?' · источник '+r.manufacturer:''}</small></button>)}{matches.length>limit&&<button type="button" onClick={()=>setLimit(n=>n+20)}>Ещё записи</button>}{!matches.length&&<p>Нет совпадения. Не переносите массу и объём с похожего исполнения.</p>}</div>}
 {chosen&&<div className="reference-detail" data-testid="reference-detail"><h4>{referenceLabel(chosen)}</h4>
 <div className="reference-facts">{Object.entries(chosen.dimensions_mm).map(([k,v])=><div key={k}><small>{k==='width_mm'?(chosen.width_kind==='insert_inner_ring'?'B (вставка)':chosen.width_kind==='unverified'?'Ширина (требует сверки)':chosen.width_kind??'Ширина'):dimNames[k]??k}</small><b>{fmt(v)} мм</b></div>)}
 {([['Масса изделия, кг',chosen.mass_kg],['Масса вставки, кг',chosen.insert_mass_kg],['Масса узла, кг',chosen.unit_mass_kg],['C, кН',chosen.dynamic_kn],['C₀, кН',chosen.static_kn],['Предельные обороты для пластичной смазки',chosen.grease_limit_rpm],['Предельные обороты для масла',chosen.oil_limit_rpm],['Механический предел, об/мин',chosen.mechanical_limit_rpm],['Справочные обороты, об/мин',chosen.reference_rpm]] as [string,number|undefined][]).filter(([,v])=>v!=null).map(([k,v])=><div key={k}><small>{k}</small><b>{fmt(v!)}</b></div>)}</div>
 {chosen.user_assembly?.bearing_ref&&<p>Сохранённая связь: {chosen.user_assembly.bearing_ref.designation} · {chosen.user_assembly.bearing_ref.bore_mm} × {chosen.user_assembly.bearing_ref.outer_mm} × {chosen.user_assembly.bearing_ref.width_mm} мм. Не подтверждение посадки.</p>}
 {chosen.insert_designation&&<p>Вставка: {chosen.insert_designation}{chosen.adapter?' · втулка: '+chosen.adapter:''}</p>}
 {chosen.quantities?.map((v,i)=><div className="reference-quantity" key={i}><small>{op[v.operation]} · {scope[v.scope]??v.scope}{v.housing_fill_percent!=null?' · '+v.housing_fill_percent+'% полости корпуса':''}</small><strong>{fmt(v.value)} {v.unit==='g'?'г':'см³'}</strong>{onQuantity&&canApplyQuantity(chosen,v)&&<button type="button" onClick={()=>onQuantity(chosen,v)}>Взять каталожное количество</button>}</div>)}
 <p className="muted">{chosen.note}</p><small className="reference-source">{chosen.source_level.startsWith('manufacturer_')?'Источник: '+chosen.manufacturer+' · ':''}{chosen.source_locator}{chosen.source_level!=='prior_reference'&&chosen.source_url?' · '+chosen.source_url:''}</small>
 {onBearing&&canApplyBearing(chosen)&&chosen.width_kind!=='B'&&<p className="muted">Полная ширина {chosen.width_kind} заполняет только геометрию 3D. Ширину B для формулы, если нужна, задайте отдельно.</p>}
 {onBearing&&canApplyBearing(chosen)&&<button type="button" className="primary" data-testid="apply-reference-bearing" onClick={()=>onBearing(chosen)}>Использовать данные подшипника</button>}
 {onBearing&&!canApplyBearing(chosen)&&<p className="muted">Автоподстановка не предусмотрена: требуется сверить исполнение и смысл ширины.</p>}
 {cadChoices.length>0&&<div className="reference-matches"><b>Комплектации с 3D — выбор сразу подставит размеры</b>{cadChoices.map(c=><button type="button" key={c.key} data-reference-cad-choice={c.key} className="reference-row" onClick={()=>onCadChoice?.(c)}><b>{cadChoiceLabel(c)}</b><small>{c.bore_mm} × {c.outer_mm} × {c.width_mm} мм</small></button>)}</div>}
 {onObject&&chosen.kind!=='bearing'&&<button type="button" data-testid="apply-reference-object" onClick={()=>onObject(chosen)}>{chosen.user_assembly?.bearing_ref?'Выбрать сохранённый узел':'Выбрать только корпус (без подшипника)'}</button>}
 {chosen.kind!=='bearing'&&<p className="muted">Количество смазки и свободная полость — разные величины.</p>}
 </div>}
 </section>
}
export function BearingVolumeAssistant({bearing,geometry,onApply,onInvalidate}:{bearing:ReferenceRow|null;geometry?:{bore_mm:number|null;outer_mm:number|null;width_mm:number|null};onApply:(v:number,source:string)=>void;onInvalidate:()=>void}){
 const dm=bearing?.dimensions_mm??geometry;
 const [d,sd]=useState<number|null>(dm?.bore_mm??null),[D,sD]=useState<number|null>(dm?.outer_mm??null),[B,sB]=useState<number|null>(dm?.width_mm??null),[mass,sm]=useState<number|null>(bearing?.source_level==='manufacturer_web_text'&&bearing.construction==='open'&&bearing.metal_cage===true?bearing.mass_kg??null:null);
 const [confirmed,sc]=useState(false),[busy,sbusy]=useState(false),[error,se]=useState('');
 const alive=useRef(true);useEffect(()=>{alive.current=true;return()=>{alive.current=false}},[]);
 function edited(){sc(false);onInvalidate()}
 const valid=[d,D,B,mass].every(v=>v!=null&&Number.isFinite(v)&&v>0)&&Number(D)>Number(d);
 async function apply(){if(!valid||!confirmed||busy)return;sbusy(true);se('');try{
 const r=await rpc<{method_id:string;scope:string;status:string;value:number|null;unit:string;production_approved:boolean;notes:string[]}>('method.quick.calculate',{id:'Q-SKF-VOL',shared:{bore_mm:d,outer_mm:D,width_mm:B},params:{mass_kg:mass}});
 if(r.method_id!=='Q-SKF-VOL'||r.scope!=='formula_only'||r.status!=='arithmetic'||r.unit!=='cm3'||r.production_approved!==false||r.value==null||!Number.isFinite(r.value)||r.value<=0)throw Error(r.notes?.join('; ')||'Оценка неприменима');
 if(alive.current)onApply(r.value,'Оценка SKF (металлический сепаратор); d/D/B='+d+'/'+D+'/'+B+' мм, M='+mass+' кг; '+(bearing?'выбранная строка '+bearing.manufacturer+' '+bearing.designation+'; '+bearing.source_url:'введено вручную')+'. Не измеренный объём.');
 }catch(e){se(String(e instanceof Error?e.message:e))}finally{sbusy(false)}}
 return <QuickSection className="reference-help" data-testid="bearing-volume-assistant" title={<>Определить свободный объём подшипника</>}><p className="muted">Приближение SKF по размерам и массе обычного открытого подшипника с металлическим сепаратором. Для закрытых, вставных и особых исполнений используйте подтверждённый объём.</p><fieldset disabled={busy} className="simple-fields">
 <LocaleNumber label="Оценка: d, мм" value={d} min={.000001} onChange={v=>{sd(v);edited()}}/><LocaleNumber label="Оценка: D, мм" value={D} min={.000001} onChange={v=>{sD(v);edited()}}/><LocaleNumber label="Оценка: B, мм" value={B} min={.000001} onChange={v=>{sB(v);edited()}}/><LocaleNumber label="Оценка: масса подшипника, кг" value={mass} min={.000001} onChange={v=>{sm(v);edited()}}/>
 </fieldset><label className="confirm"><input type="checkbox" checked={confirmed} onChange={e=>{sc(e.target.checked);if(!e.target.checked)onInvalidate()}} disabled={busy}/>Открытый подшипник, металлический сепаратор; размеры и масса одного исполнения</label><button type="button" disabled={!valid||!confirmed||busy} onClick={()=>void apply()}>{busy?'Расчёт…':'Рассчитать и подставить объём'}</button>{error&&<p className="notice">{error}</p>}</QuickSection>
}
