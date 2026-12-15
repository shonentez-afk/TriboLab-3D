import {useEffect,useState} from 'react';
import {validPreview} from './quick_geometry';
import {LocaleNumber} from './focused_method';
import {greaseQuantity,greaseZone} from './quick_grease_quantity';
import type {QuantityResult} from './quick_grease_quantity';
import {impossibleBearingFill} from './sensitivity_model';
import {FillBalancePanel} from './fill_balance_panel';
import {OpenDgbbView} from './open_dgbb_view';
import type {OpenDgbbModel} from './open_dgbb_match';
import type {Method,Param} from './types';
import type {QuickCadContext} from './cad_exact_identity';
import {availableQuickCadChoices,explicitQuickCadChoice,automaticQuickCadChoice} from './cad_exact_identity';
import {quickCadCatalog,cadChoiceLabel,ExactCadView} from './quick_catalog_cad';
export type QuickNodeKind='bare'|'split'|'insert'|'multi'|'machine'|'custom';
export const nodeLabels:Record<QuickNodeKind,string>={bare:'Отдельный подшипник',split:'Подшипник в корпусе',insert:'Готовый корпусной узел',multi:'Несколько опор',machine:'Специальное оборудование',custom:'Собственная конструкция'};
type ResultLike=QuantityResult;
const num=(v:unknown)=>typeof v==='number'&&Number.isFinite(v)?v:null;
const pct=(v:unknown)=>{const n=num(v);return n!=null&&n>=0&&n<=100?n:null};
const fmt=(n:number)=>n.toLocaleString('ru-RU',{maximumFractionDigits:4});
export function explicitFill(r:ResultLike|undefined){
 // Only explicit input percentages for initial filling, never dose -> fill,
 // never fill for a sealed or oil model, never infer from a mesh.
 if(r?.status!=='arithmetic'||r.value==null||r.kind!=='initial_mass')return {bearing:null,housing:null};
 const p=r.input.params;
 if(r.fill_balance?.detailed){const z=r.fill_balance.zones,b=z.find(x=>x.id==='bearing_internal'),l=z.find(x=>x.id==='housing_left'),h=z.find(x=>x.id==='housing_right');return {bearing:pct(b?.fraction_percent),housing:l&&h&&l.fraction_percent===h.fraction_percent?pct(l.fraction_percent):null};}
 if(['Q-FILL','Q-RENEW','Q-NSK-INIT','Q-SNR-FILL','Q-NACHI-FILL','Q-JTEKT-FILL','Q-JTEKT-FILL-LOW'].includes(r.method_id))return {bearing:pct(p.fraction),housing:null};
 if(['Q-ASSEMBLY-FILL','Q-RENEW-ASSEMBLY'].includes(r.method_id))return {bearing:pct(p.bearing_fraction),housing:pct(p.housing_fraction)};
 if(['Q-HOUSING-SIDE','Q-HOUSING-RING','Q-SNL-LOW','Q-SNV-FILL','Q-SNCD-FILL'].includes(r.method_id))return {bearing:100,housing:r.method_id==='Q-HOUSING-SIDE'?40:r.method_id==='Q-HOUSING-RING'?20:pct(p.housing_fraction)};
 if(r.method_id==='Q-SNR-HOUSING-FILL')return {bearing:null,housing:pct(p.housing_fraction)};
 return {bearing:null,housing:null};
}

export function QuickScene({active,values,node,method,result,dgbbModel,cadContext,density=null,densityEditable=false,onDensity,compact=false,stepCavity=false}:{active:boolean;values:Record<string,Param>;node:QuickNodeKind;method?:Method;result?:ResultLike;dgbbModel?:OpenDgbbModel|null;cadContext:QuickCadContext;density?:number|null;densityEditable?:boolean;onDensity?:(v:number|null)=>void;compact?:boolean;stepCavity?:boolean}){
 const [manual,setManual]=useState<{context:string;key:string}|null>(null);
 const contextKey=JSON.stringify(cadContext);
 useEffect(()=>{setManual(null)},[contextKey]);
 const options=availableQuickCadChoices(quickCadCatalog,cadContext);
 const automatic=automaticQuickCadChoice(options,cadContext);
 const chosen=manual?.context===contextKey?explicitQuickCadChoice(options,cadContext,manual.key):automatic;
 const d=num(values.bore_mm),D=num(values.outer_mm),B=num(values.width_mm),family=typeof values.family==='string'?values.family:'';
 const valid=validPreview(d,D,B,family),requestedFill=explicitFill(result);
 const bearingVolume=result?.input.params.capacity??result?.input.params.bearing_volume??result?.input.params.volume;
 const impossible=requestedFill.bearing!=null&&valid?impossibleBearingFill(values,bearingVolume):null;
 const f=impossible!=null?{bearing:null,housing:null}:requestedFill;
 const dgbb=node==='bare'&&(!!dgbbModel||options.length===0);
 const quantity=greaseQuantity(result,density);
 const bearingGrease=greaseZone(bearingVolume,f.bearing);
 const housingVolume=result?.fill_balance?.detailed?result.fill_balance.zones.filter(z=>z.id==='housing_left'||z.id==='housing_right').reduce((n,z)=>n+(z.capacity_cm3??0),0):result?.input.params.housing_volume;
 const housingGrease=greaseZone(housingVolume,f.housing);
 const fractions=compact&&!stepCavity&&cadContext.construction==='open'&&quantity?.kind==='grease'&&!quantity.retainedUnknown?{bearing:bearingGrease!=null&&Number(bearingVolume)>0?f.bearing:null,housing:housingGrease!=null&&Number(housingVolume)>0&&node==='split'?f.housing:null}:undefined;
 const zone=(label:string,percent:number,volume:number|null,capacity:unknown)=>{
  const cap=typeof capacity==='number'&&Number.isFinite(capacity)&&capacity>=0&&volume!=null?capacity:null;
  return <div className="quick-grease-zone" data-testid="quick-fill-zone" data-zone={label} data-capacity-cm3={cap??''} data-filled-cm3={volume??''} data-unfilled-cm3={cap!=null&&volume!=null?Math.max(0,cap-volume):''}>
   <div><span>{label}</span><b>{fmt(percent)}%{volume!=null?' · '+fmt(volume)+' см³':''}</b></div><progress aria-label={'Доля заполнения: '+label} max={100} value={percent}/>
   {compact&&<>{cap!=null&&volume!=null?<dl className="quick-fill-breakdown"><div><dt>Свободная полость</dt><dd>{fmt(cap)} см³</dd></div><div><dt>Заправка</dt><dd>{fmt(volume)} см³</dd></div><div><dt>Незаполнено</dt><dd>{fmt(Math.max(0,cap-volume))} см³</dd></div></dl>:<small>Свободный объём не определён — объём заправки неизвестен.</small>}</>}
  </div>
 };
 return <section className="quick-scene" data-testid="quick-scene" data-geometry={dgbb?'DGBB-CATALOG':chosen?'CATALOG-GLB':'NONE'} data-ready={String(dgbb?!!dgbbModel:!!chosen)} data-family={family} data-bore-mm={d??''} data-outer-mm={D??''} data-width={B??''} data-bearing-fill={f.bearing??''} data-housing-fill={f.housing??''} data-fill-inconsistent={String(impossible!=null)}>
 <h3>3D-модель</h3>
 {stepCavity&&<p className="muted" data-testid="quick-step-cavity-note">Объёмы из локального STEP-отчёта. Справочный GLB не связан с этими STEP; цветное заполнение на нём отключено, численные зоны сохранены.</p>}
 {quantity&&<section className="quick-grease-quantity" data-testid="quick-grease-quantity" data-kind={quantity.kind} data-mass-g={quantity.mass??''} data-volume-cm3={quantity.volume??''}>
 <div className="quick-grease-title"><b>{quantity.label}</b><small>по выбранной методике</small></div>
 <div className="quick-grease-metrics">{quantity.kind==='grease'&&<div><small>Масса смазки</small><strong>{quantity.mass==null?'—':fmt(quantity.mass)+' г'}</strong></div>}<div><small>{quantity.kind==='capacity'?'Ёмкость полости':'Объём смазки'}</small><strong>{quantity.volume==null?'—':fmt(quantity.volume)+' см³'}</strong></div></div>
 {quantity.kind==='capacity'?<small>Свободное пространство, не количество находящейся в нём смазки.</small>:<>
 {quantity.density!=null&&<small>Плотность для пересчёта: {fmt(quantity.density)} г/см³</small>}
 {quantity.density==null&&(quantity.mass==null||quantity.volume==null)&&<small>Для перевода между массой и объёмом нужна плотность выбранной смазки.</small>}
 {densityEditable&&onDensity&&<LocaleNumber label="Плотность для объёма, г/см³" min={.01000001} max={10} value={density} onChange={onDensity}/>}
 {quantity.retainedUnknown?<small data-testid="quick-retained-unknown">Это добавляемая порция. Остаток смазки и фактическое заполнение узла неизвестны.</small>:<small>Расчётное количество, не измеренный остаток в узле.</small>}
 {f.bearing!=null&&zone('Подшипник',f.bearing,bearingGrease,bearingVolume)}
 {f.housing!=null&&zone('Корпус',f.housing,housingGrease,housingVolume)}
 {result?.fill_balance&&<FillBalancePanel balance={result.fill_balance}/>}
 {result?.fill_balance?.detailed&&<small>Точная численная ведомость включает уплотнения; для неодинаковых долей слева/справа общий цвет корпуса не показывается. Условное 3D не моделирует течение.</small>}
 {(f.bearing!=null||f.housing!=null)&&<small>Цветная шкала — доля известной или заданной свободной полости. В поддерживаемом 3D-разрезе доступна условная схема заполнения.</small>}
 </>}
 </section>}
 {(chosen||dgbbModel)&&<p className="quick-mouse-hint">Перетащите модель мышью для вращения · колесо — масштаб</p>}
 {dgbb?<OpenDgbbView active={active} model={dgbbModel??null} compact={compact} fractions={fractions}/>:<>{options.length>0&&!automatic&&<label className="field"><span>Точное каталожное исполнение для 3D</span><select data-testid="quick-cad-select" aria-label="Точное каталожное исполнение для 3D" value={chosen?.key??''} onChange={e=>setManual({context:contextKey,key:e.target.value})}><option value="">Не выбрано / неизвестно</option>{options.map(c=><option key={c.key} value={c.key}>{cadChoiceLabel(c)}</option>)}</select></label>}
 {chosen?<ExactCadView active={active} choice={chosen} compact={compact} fractions={fractions}/>:<p data-testid="quick-cad-unavailable" className="muted">3D-модель недоступна: {options.length?'подтвердите точное исполнение, вал, втулку и уплотнение в каталожном выборе.':'нет точного совпадения обозначения, размеров и исполнения.'} Расчёт доступен без 3D.</p>}</>}
 {method?.planned_scene==='bearing_ring'||method?.planned_scene==='split_ring'||method?.planned_scene==='bearing_side'||method?.planned_scene==='split_side'?<p className="muted">Путь подачи по методике: {method.planned_scene.endsWith('ring')?'через кольцо':'сбоку'}, не проверка фактического канала.</p>:null}
 {impossible!=null?<p className="notice" data-testid="quick-volume-warning">Введённый свободный объём превышает даже весь габаритный кольцевой объём подшипника ({fmt(impossible)} см³). Проверьте размеры и единицы. Расчёт по формуле оставлен.</p>:f.bearing!=null||f.housing!=null?<p className="quick-fill-label">Заданная доля заполнения: {f.bearing!=null?'подшипник '+fmt(f.bearing)+'%':''}{f.housing!=null?' · корпус '+fmt(f.housing)+'%':''}. Схема на разрезе не моделирует физическое распределение смазки.</p>:<p className="muted">Заполнение не определено. Масса порции сама по себе не даёт процент свободной полости.</p>}
 </section>;
}
