import {useMemo,useState} from 'react';
import type {Assembly,Bearing,CalcInput,OEMKit,OEMHousing,BearingSizes} from './types';
import type {CatalogChoice} from './node_workspace';
import {assemblyBinding,bearingReference,searchKey} from './node_context';
import {sameValue} from './workspace_ux';
import {MethodIllustration,routeNames} from './assembly';
import {SizeCatalog} from './size_catalog';

type Saved={id:string;created:string;data:Assembly};
type Preview={type:'kit';row:OEMKit}|{type:'saved';row:Saved}|{type:'housing';row:OEMHousing};
type Props={input:CalcInput;kits:OEMKit[];housings:OEMHousing[];bearings:CatalogChoice<Bearing>[];sizes?:BearingSizes;onApplySize:(r:Bearing)=>void;saved:Saved[];readOnly:boolean;onApplyKit:(row:OEMKit)=>void;onApplySaved:(row:Saved,bearing?:Bearing)=>void;onApplyHousing:(row:OEMHousing)=>void;onBearing:(b:Bearing)=>void};
const number=(v:number|null|undefined)=>v==null?'—':v.toLocaleString('ru-RU',{maximumFractionDigits:4});
function shortBearing(b:Bearing){return [b.bore_mm,b.outer_mm,b.width_mm].map(number).join(' × ')+' мм'}
export function knownKit(r:OEMKit,input:CalcInput){return input.assembly?.family===r.family&&input.assembly.designation===r.housing&&sameValue(bearingReference(input.bearing),bearingReference(r.bearing))&&input.bearing.reference===r.bearing.reference&&input.bearing.construction===r.bearing.construction&&input.assembly.reference===r.draft.reference;}
export function NodeKitPicker({input,kits,housings,bearings,sizes,onApplySize,saved,readOnly,onApplyKit,onApplySaved,onApplyHousing,onBearing}:Props){
 const [query,setQuery]=useState(''),[preview,setPreview]=useState<Preview|null>(null),[confirm,setConfirm]=useState(false),[showScene,setShowScene]=useState(false);
 const key=searchKey(query);
 const match=(s:string)=>searchKey(s).includes(key);
 // Match a qualified component independently from the concatenated row.
 // A brand-qualified reverse search must not fall through to another OEM.
 const listedKits=kits.filter(r=>{
   const terms=[r.designation,r.housing,r.bearing.designation,r.adapter??''].filter(Boolean);
   return match([r.manufacturer,...terms].join(' '))||terms.some(name=>match(r.manufacturer+' '+name));
 });
 const listedSaved=saved.filter(r=>match(r.data.designation+' '+(r.data.bearing_ref?.designation??'')));
 const listedHousing=housings.filter(r=>match(r.manufacturer+' '+r.designation));
 const kitHousingNames=[...new Set(listedKits.map(r=>r.manufacturer+' '+r.housing))];
 const listedBearings=bearings.filter(r=>match(r.label+' '+r.detail));
 const kitBearingNames=[...new Set(listedKits.map(r=>r.manufacturer+' '+r.bearing.designation))];
 const matched=useMemo(()=>kits.find(r=>knownKit(r,input)),[kits,input]);
 const hasOEMRef=input.assembly?.reference.startsWith('OEM:')??false;
 const a=input.assembly;
 const priorRoutes=Object.entries(a?.ports??{}).filter(([,p])=>p.state!=='unknown').map(([route])=>routeNames[route]??route);
 const priorVolumes=!!a&&[a.bearing_volume,a.housing_left_volume,a.housing_right_volume,a.seal_left_volume,a.seal_right_volume].some(v=>v!=null);
 function select(p:Preview){setPreview(p);setConfirm(false);setShowScene(false)}
 function apply(){if(!preview||!confirm||readOnly)return;if(preview.type==='kit')onApplyKit(preview.row);else if(preview.type==='saved')onApplySaved(preview.row,savedBearing??undefined);else onApplyHousing(preview.row);setPreview(null);setConfirm(false);setShowScene(false);setQuery('')}
 function search(s:string){setQuery(s);setPreview(null);setConfirm(false);setShowScene(false)}
 const previewInput=preview?.type==='kit'?{...input,bearing:preview.row.bearing,assembly:preview.row.draft,methods:[]}:null;
 // A saved assembly references five exact identity fields. If there is no
 // unique matching saved/catalogue bearing card, never reconstruct missing
 // installation flags from designation or diameter alone.
 let savedBearing:Bearing|null=null;
 if(preview?.type==='saved'){
   const own=preview.row.data;
   if(assemblyBinding(own,input.bearing)==='matching')savedBearing=input.bearing;
   else{
     const options=bearings.map(r=>r.data).filter(b=>assemblyBinding(own,b)==='matching');
     const unique=options.filter((b,i)=>options.findIndex(other=>sameValue(other,b))===i);
     if(unique.length===1)savedBearing=unique[0];
   }
 }
 const savedMismatch=preview?.type==='saved'&&!savedBearing;
 return <section className="panel node-kit-picker" data-testid="node-kit-picker"><div className="sectionhead"><h2>Комплект</h2><span className="tag">{matched?'OEM-строка выбрана':'Ручной / сохранённый узел'}</span></div>
 <label className="field"><span>Поиск узла, корпуса или подшипника</span><input aria-label="Поиск подшипника" value={query} onChange={e=>search(e.target.value)} placeholder="SKF UCP 205, NTN UC205D1, SNL 528…"/></label>
 <p className="muted">Поиск не подтверждает совместимость. Применяется одна целая строка OEM; выбор похожих размеров ничего не подставляет.</p>
 {matched?<div className="node-kit-current" data-testid="active-kit"><b>{matched.manufacturer} {matched.designation}</b><span>Вал {number(matched.shaft_mm)} мм · отверстие {number(matched.bearing.bore_mm)} мм · {matched.seat}</span><span>{matched.adapter?'Втулка '+matched.adapter+' · ':''}{matched.locating_ring?'Кольца '+matched.ring_count+' × '+matched.locating_ring:''}</span><small>{matched.edition}. Фактическая установка, точки и свободные полости требуют подтверждения.</small></div>:hasOEMRef&&<p className="notice" data-testid="kit-mismatch">Текущий подшипник, корпус или источник отличается от выбранной строки OEM. Не переносите её применимость. Повторно выберите комплект или подтвердите собственное исполнение.</p>}
 {(!matched||!!key)&&<div className="node-search-groups">
 <div><h3>Готовые узлы · {listedKits.length+listedSaved.length}</h3><div className="node-search-list">{listedKits.map(r=><button type="button" key={r.id} data-testid="kit-option" data-kit-id={r.id} onClick={()=>select({type:'kit',row:r})}><b>{r.manufacturer} {r.designation}</b><small>OEM · вал {number(r.shaft_mm)} мм · {r.source_level==='page_reviewed'?'Страницы сверены':'Текст строки сверён'}</small></button>)}{listedSaved.map(r=><button type="button" key={r.id} data-testid="saved-kit-option" onClick={()=>select({type:'saved',row:r})}><b>{r.data.designation||r.data.family}</b><small>Собственная ревизия · {r.data.bearing_ref?.designation??'Подшипник не связан'}</small></button>)}{!listedKits.length&&!listedSaved.length&&<p className="muted">Нет совпадений</p>}</div></div>
 <div><h3>Корпуса · {listedHousing.length+kitHousingNames.length}</h3><div className="node-search-list">{kitHousingNames.map(name=><button key={name} type="button" data-testid="kit-housing-option" onClick={()=>search(name)}><b>{name}</b><small>Комплектов: {kits.filter(r=>r.manufacturer+' '+r.housing===name).length} · OEM</small></button>)}{listedHousing.map(r=><button type="button" key={r.manufacturer+' '+r.designation} data-testid="housing-reference-option" onClick={()=>select({type:'housing',row:r})}><b>{r.manufacturer} {r.designation}</b><small>Справка корпуса; полная комплектация не проверена</small></button>)}{!listedHousing.length&&!kitHousingNames.length&&<p className="muted">Нет сведений, не «несовместимо»</p>}</div></div>
 <div><h3>Подшипники · {listedBearings.length+kitBearingNames.length}</h3><div className="node-search-list">{kitBearingNames.map(name=><button key={name} type="button" data-testid="kit-bearing-option" onClick={()=>search(name)}><b>{name}</b><small>Обратный поиск проверенных OEM-строк</small></button>)}{listedBearings.map(r=><button type="button" key={r.id} data-testid="bearing-picker-option" disabled={readOnly} onClick={()=>{onBearing(structuredClone(r.data));setPreview(null)}}><b>{r.label}</b><small>{r.detail} · {r.origin}</small></button>)}{!listedBearings.length&&!kitBearingNames.length&&<p className="muted">Нет совпадений. Ручной ввод доступен ниже.</p>}</div></div>
 </div>}
 <SizeCatalog catalog={sizes} queryOverride={query} readOnly={readOnly} onApply={onApplySize}/>
 {preview&&<section className="kit-preview" data-testid="kit-preview"><div className="sectionhead"><h3>Предварительный просмотр · {preview.type==='kit'?preview.row.manufacturer+' '+preview.row.designation:preview.type==='saved'?preview.row.data.designation:preview.row.designation}</h3><button type="button" onClick={()=>setPreview(null)}>Закрыть превью</button></div>
 {preview.type==='kit'&&<><span className="tag">Каталожная совместимость для указанной строки, не монтаж</span><dl className="kit-facts"><div><dt>Подшипник d × D × B</dt><dd>{preview.row.manufacturer} {preview.row.bearing.designation} · {shortBearing(preview.row.bearing)}</dd></div><div><dt>Корпус</dt><dd>{preview.row.manufacturer} {preview.row.housing}</dd></div><div><dt>Вал / отверстие</dt><dd data-testid="kit-shaft-bore">{number(preview.row.shaft_mm)} / {number(preview.row.bearing.bore_mm)} мм</dd></div><div><dt>Посадка</dt><dd>{preview.row.seat}</dd></div><div><dt>Втулка</dt><dd>{preview.row.adapter??'Не предусмотрена'}</dd></div><div><dt>Фиксирующие кольца</dt><dd>{preview.row.locating_ring?preview.row.ring_count+' × '+preview.row.locating_ring:'Не предусмотрены'}</dd></div><div><dt>Уплотнения</dt><dd>{preview.row.seals.join(' / ')}</dd></div><div><dt>Торцевая крышка</dt><dd>{preview.row.end_cover??'Не предусмотрена для этой записи'}</dd></div></dl><p className="muted">{preview.row.seal_note}</p><p><b>Габариты, мм:</b> {Object.entries(preview.row.dimensions_mm).map(([k,v])=>k+' '+number(v)).join(' · ')}</p><details><summary>Источники и ограничения</summary><p>{preview.row.edition} · {preview.row.checked}</p>{preview.row.sources.map((s,i)=><div key={i}><p>{s.locator}</p><p className="url">{s.url}</p></div>)}<p>{preview.row.geometry_note}</p></details>
 {input.bearing.designation&&!sameValue(bearingReference(input.bearing),bearingReference(preview.row.bearing))&&<p className="notice" data-testid="kit-replacement-conflict">Текущий подшипник отличается от строки. Будут заменены оба компонента, а не только корпус.</p>}
 <button type="button" onClick={()=>setShowScene(v=>!v)}>{showScene?'Скрыть условное превью':'Показать условное превью G1'}</button>{showScene&&previewInput&&<MethodIllustration method={undefined} input={previewInput}/>}</>}
 {preview.type==='saved'&&<><p>Собственная ревизия {preview.row.created} · {preview.row.id}</p><p>Связанный подшипник: {preview.row.data.bearing_ref?.designation??'Не задан'}; источник: {preview.row.data.reference||'Не указан'}</p><p className={savedMismatch?'notice':'muted'}>{savedMismatch?'Нет подтверждённой связи с текущим подшипником. Можно применить только неподтверждённый черновик корпуса; прежние полости и точки не переносятся.':'Найдена точная однозначная карточка подшипника: '+(savedBearing?.designation??'')+'. Это сохранённый собственный узел, не OEM-комплект.'}</p></>}
 {preview.type==='housing'&&<><p>{preview.row.manufacturer} {preview.row.designation}: {Object.entries(preview.row.dimensions_mm).map(([k,v])=>k+' '+number(v)+' мм').join(' · ')}</p><p className="notice">Нет проверенной полной строки с подшипником для этого исполнения. Это не означает несовместимость.</p>{!preview.row.fill&&<p className="notice" data-testid="oem-fill-unknown">Норма смазки неизвестна. Не ноль; маршрут и объём не определены.</p>}<p className="url">{preview.row.source_url}</p></>}
 <div className="kit-impact" data-testid="kit-impact"><b>Перед применением</b><p>{priorRoutes.length?'Будут перепроверены точки: '+priorRoutes.join(', ')+'. ':'Маршруты не подтверждаются каталогом. '}{priorVolumes?'Старые свободные объёмы не переносятся в новый комплект. ':''}Результат и локальные параметры выбранных методов будут очищены; их применимость подтвердите заново. Смазка, обороты и температура сохранятся. Архив не изменяется.</p></div>
 {!readOnly&&<><label className="confirm"><input type="checkbox" checked={confirm} onChange={e=>setConfirm(e.target.checked)}/>Подтверждаю применение выбранного комплекта / корпуса к рабочему черновику</label><button type="button" className="primary" data-testid="apply-kit" disabled={!confirm} onClick={apply}>Применить выбранную строку</button></>}
 </section>}
 <p className="muted">Не нашли точное исполнение? Заполните собственный узел ниже. Ни один справочный ассет не доказывает посадку или объём.</p></section>
}
