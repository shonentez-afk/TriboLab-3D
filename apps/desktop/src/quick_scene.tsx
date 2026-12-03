import {useEffect,useState} from 'react';
import {validPreview} from './quick_geometry';
import {impossibleBearingFill} from './sensitivity_model';
import {OpenDgbbView} from './open_dgbb_view';
import type {OpenDgbbModel} from './open_dgbb_match';
import type {Method,Param} from './types';
import type {QuickCadContext} from './cad_exact_identity';
import {availableQuickCadChoices,explicitQuickCadChoice,automaticQuickCadChoice} from './cad_exact_identity';
import {quickCadCatalog,cadChoiceLabel,ExactCadView} from './quick_catalog_cad';
export type QuickNodeKind='bare'|'split'|'insert'|'multi'|'machine'|'custom';
export const nodeLabels:Record<QuickNodeKind,string>={bare:'Отдельный подшипник',split:'Подшипник в корпусе',insert:'Готовый корпусной узел',multi:'Несколько опор',machine:'Специальное оборудование',custom:'Собственная конструкция'};
type ResultLike={status:string;value:number|null;kind:string;unit:string;method_id:string;input:{params:Record<string,Param>;shared:Record<string,Param>}};
const num=(v:unknown)=>typeof v==='number'&&Number.isFinite(v)?v:null;
const pct=(v:unknown)=>{const n=num(v);return n!=null&&n>=0&&n<=100?n:null};
const fmt=(n:number)=>n.toLocaleString('ru-RU',{maximumFractionDigits:4});
export function explicitFill(r:ResultLike|undefined){
 // Only explicit input percentages for initial filling, never dose -> fill,
 // never fill for a sealed or oil model, never infer from a mesh.
 if(r?.status!=='arithmetic'||r.value==null||r.kind!=='initial_mass')return {bearing:null,housing:null};
 const p=r.input.params;
 if(['Q-FILL','Q-RENEW','Q-NSK-INIT','Q-SNR-FILL','Q-NACHI-FILL','Q-JTEKT-FILL','Q-JTEKT-FILL-LOW'].includes(r.method_id))return {bearing:pct(p.fraction),housing:null};
 if(['Q-ASSEMBLY-FILL','Q-RENEW-ASSEMBLY'].includes(r.method_id))return {bearing:pct(p.bearing_fraction),housing:pct(p.housing_fraction)};
 if(['Q-HOUSING-SIDE','Q-HOUSING-RING','Q-SNL-LOW','Q-SNV-FILL','Q-SNCD-FILL'].includes(r.method_id))return {bearing:100,housing:r.method_id==='Q-HOUSING-SIDE'?40:r.method_id==='Q-HOUSING-RING'?20:pct(p.housing_fraction)};
 if(r.method_id==='Q-SNR-HOUSING-FILL')return {bearing:null,housing:pct(p.housing_fraction)};
 return {bearing:null,housing:null};
}

export function QuickScene({active,values,node,method,result,dgbbModel,cadContext}:{active:boolean;values:Record<string,Param>;node:QuickNodeKind;method?:Method;result?:ResultLike;dgbbModel?:OpenDgbbModel|null;cadContext:QuickCadContext}){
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
 return <section className="quick-scene" data-testid="quick-scene" data-geometry={dgbb?'DGBB-CATALOG':chosen?'CATALOG-GLB':'NONE'} data-ready={String(dgbb?!!dgbbModel:!!chosen)} data-family={family} data-bore-mm={d??''} data-outer-mm={D??''} data-width={B??''} data-bearing-fill={f.bearing??''} data-housing-fill={f.housing??''} data-fill-inconsistent={String(impossible!=null)}>
 <h3>3D-модель</h3>
 {dgbb?<OpenDgbbView active={active} model={dgbbModel??null}/>:<>{options.length>0&&!automatic&&<label className="field"><span>Точное каталожное исполнение для 3D</span><select data-testid="quick-cad-select" aria-label="Точное каталожное исполнение для 3D" value={chosen?.key??''} onChange={e=>setManual({context:contextKey,key:e.target.value})}><option value="">Не выбрано / неизвестно</option>{options.map(c=><option key={c.key} value={c.key}>{cadChoiceLabel(c)}</option>)}</select></label>}
 {chosen?<ExactCadView active={active} choice={chosen}/>:<p data-testid="quick-cad-unavailable" className="muted">3D-модель недоступна: {options.length?'подтвердите точное исполнение, вал, втулку и уплотнение в каталожном выборе.':'нет точного совпадения обозначения, размеров и исполнения.'} Расчёт доступен без 3D.</p>}</>}
 {method?.planned_scene==='bearing_ring'||method?.planned_scene==='split_ring'||method?.planned_scene==='bearing_side'||method?.planned_scene==='split_side'?<p className="muted">Путь подачи по методике: {method.planned_scene.endsWith('ring')?'через кольцо':'сбоку'}, не проверка фактического канала.</p>:null}
 {impossible!=null?<p className="notice" data-testid="quick-volume-warning">Введённый свободный объём превышает даже весь габаритный кольцевой объём подшипника ({fmt(impossible)} см³). Проверьте размеры и единицы. Расчёт по формуле оставлен.</p>:f.bearing!=null||f.housing!=null?<p className="quick-fill-label">Заданная доля заполнения: {f.bearing!=null?'подшипник '+fmt(f.bearing)+'%':''}{f.housing!=null?' · корпус '+fmt(f.housing)+'%':''}. GLB не показывает распределение смазки.</p>:<p className="muted">Заполнение не определено. Масса порции сама по себе не даёт процент свободной полости.</p>}
 </section>;
}
