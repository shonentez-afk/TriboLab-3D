import {useMemo,useState} from 'react';
import {BearingScene} from './scene';
import type {CameraState} from './scene';
import {emptyAssembly} from './assembly';
import {previewFamilies,validPreview,geometryLayout} from './quick_geometry';
import {impossibleBearingFill} from './sensitivity_model';
import {OpenDgbbView} from './open_dgbb_view';
import type {OpenDgbbModel} from './open_dgbb_match';
import type {AssemblyFamily,Method,Param,PortRoute} from './types';
export type QuickNodeKind='bare'|'split'|'insert'|'multi'|'machine'|'custom';
export const nodeLabels:Record<QuickNodeKind,string>={bare:'Отдельный подшипник',split:'Подшипник в корпусе',insert:'Готовый корпусной узел',multi:'Несколько опор',machine:'Специальное оборудование',custom:'Собственная конструкция'};
const initialCamera:CameraState={yaw:.85,pitch:.42,zoom:4.7};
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
export function QuickScene({active,values,node,housing,method,result,dgbbModel}:{active:boolean;values:Record<string,Param>;node:QuickNodeKind;housing:AssemblyFamily;method?:Method;result?:ResultLike;dgbbModel?:OpenDgbbModel|null}){
 const [cut,setCut]=useState(true),[outer,setOuter]=useState(true),[cage,setCage]=useState(true),[shell,setShell]=useState(true),[playing,setPlaying]=useState(false),[camera,setCamera]=useState(initialCamera);
 const d=num(values.bore_mm),D=num(values.outer_mm),B=num(values.width_mm),family=typeof values.family==='string'?values.family:'',rpm=num(values.rpm);
 const valid=validPreview(d,D,B,family),housed=(node==='split'||node==='insert'||node==='custom')&&housing!=='bare'&&housing!=='unknown';
 const drawHousing=housed&&shell;const path:PortRoute|'unknown'=method?.planned_scene==='bearing_side'||method?.planned_scene==='split_side'?'side_left':method?.planned_scene==='bearing_ring'||method?.planned_scene==='split_ring'?'ring':'unknown';
 // Do not infer the mounted bearing or a specific OEM construction from a selected housing.
 const assembly=useMemo(()=>drawHousing?{...emptyAssembly(),family:housing}:undefined,[drawHousing,housing]);
 const requestedFill=explicitFill(result);
 const bearingVolume=result?.input.params.capacity??result?.input.params.bearing_volume??result?.input.params.volume;
 const impossible=requestedFill.bearing!=null&&valid?impossibleBearingFill(values,bearingVolume):null;
 const f=impossible!=null?{bearing:null,housing:null}:requestedFill;
 const zoneFills=useMemo(()=>{const z:Record<string,number>={};if(drawHousing&&f.housing!=null&&result?.method_id!=='Q-SNR-HOUSING-FILL'){z.housing_left=f.housing;z.housing_right=f.housing}return z},[drawHousing,f.housing,result?.method_id]);
 const size=valid?geometryLayout({bore_mm:d!,outer_mm:D!,width_mm:B!},family):null;
 if(node==='bare')return <section className="quick-scene" data-testid="quick-scene" data-geometry="DGBB-CATALOG" data-ready={String(!!dgbbModel)} data-family={family} data-bore-mm={d??''} data-outer-mm={D??''} data-width={B??''} data-bearing-fill={f.bearing??''} data-housing-fill={f.housing??''} data-fill-inconsistent={String(impossible!=null)}><h3>3D-модель</h3><OpenDgbbView active={active} model={dgbbModel??null}/>{impossible!=null?<p className="notice" data-testid="quick-volume-warning">Введённый свободный объём превышает даже весь габаритный кольцевой объём подшипника ({fmt(impossible)} см³). Проверьте размеры и единицы. Расчёт по формуле оставлен.</p>:f.bearing!=null||f.housing!=null?<p className="quick-fill-label">Заданная доля заполнения: {f.bearing!=null?'подшипник '+fmt(f.bearing)+'%':''}{f.housing!=null?' · корпус '+fmt(f.housing)+'%':''}. GLB не показывает распределение смазки.</p>:<p className="muted">Заполнение не определено. Масса порции сама по себе не даёт процент свободной полости.</p>}</section>;
 return <section className="quick-scene" data-testid="quick-scene" data-geometry="G1" data-ready={String(valid)} data-family={family} data-bore-mm={d??''} data-outer-mm={D??''} data-width={B??''} data-bearing-fill={f.bearing??''} data-housing-fill={f.housing??''} data-fill-inconsistent={String(impossible!=null)}>
 <div className="sectionhead"><h3>3D-модель</h3><span className="tag">G1 · схема</span></div>
 {valid&&active?<BearingScene parametric showCage={cage} label="Параметрическая модель калькулятора" input={{bore_mm:d!,outer_mm:D!,width_mm:B!,rpm:Math.max(0,rpm??0)}} family={family} cut={cut} outer={outer} playing={playing&&rpm!=null&&rpm>0} camera={camera} onCamera={setCamera} assembly={assembly} route={path} fill={f.bearing} zoneFills={zoneFills}/>:<div className="quick-scene-empty"><b>{valid?'Модель при открытии калькулятора':'Для построения модели нужны d, D, ширина и тип'}</b><p>Заполните размеры вручную или выберите подшипник из справочника. Для расчёта лишние поля не обязательны.</p></div>}
 {valid&&<><p className="muted quick-geometry-label">{previewFamilies[family]} · {fmt(d!)} × {fmt(D!)} × {fmt(B!)} мм · условно {size?.rows} ряд(а), {size?.count} тел в ряду.</p><div className="actions quick-scene-controls"><button type="button" aria-pressed={cut} onClick={()=>setCut(!cut)}>Разрез</button><button type="button" aria-pressed={!outer} onClick={()=>setOuter(!outer)}>Наружное кольцо</button><button type="button" aria-pressed={cage} onClick={()=>setCage(!cage)}>Сепаратор</button>{housed&&<button type="button" aria-pressed={shell} onClick={()=>setShell(!shell)}>Корпус</button>}<button type="button" disabled={rpm==null||rpm<=0} aria-pressed={playing} onClick={()=>setPlaying(!playing)}>{playing?'Пауза':'Вращение'}</button><button type="button" onClick={()=>setCamera({...initialCamera})}>Сброс вида</button></div></>}
 {node==='multi'||node==='machine'?<p className="notice">Показана только одна выбранная опора, не вся машина или многоподшипниковая сборка.</p>:null}
 {housed&&<p className="muted">Корпус типовой, не размеры OEM. Посадка и путь подачи не подтверждены.</p>}
 {path!=='unknown'&&<p className="muted">Путь по методике: {path==='ring'?'через кольцо':'сбоку'}, не проверка фактического канала.</p>}
 {impossible!=null?<p className="notice" data-testid="quick-volume-warning">Введённый свободный объём превышает даже весь габаритный кольцевой объём подшипника ({fmt(impossible)} см³). Проверьте размеры и единицы. Расчёт по формуле оставлен, но заполнение не отображается.</p>:f.bearing!=null||f.housing!=null?<p className="quick-fill-label">Заданная доля заполнения: {f.bearing!=null?'подшипник '+fmt(f.bearing)+'%':''}{f.bearing!=null&&f.housing!=null?' · ':''}{f.housing!=null?'корпус '+fmt(f.housing)+'%':''}. {result?.method_id==='Q-SNR-HOUSING-FILL'?'Сторона соседней полости не задана — сектор не рисуется. ':!drawHousing&&f.housing!=null?'Корпус не показан. ':''}Цветовая схема, не форма слоя и не CFD.</p>:<p className="muted">Заполнение не определено. Масса порции сама по себе не даёт процент свободной полости.</p>}
 <small>Габариты масштабируются по вводу. Внутренние размеры, сепаратор и число тел качения условные. Обороты — только замедленная анимация, не расчёт кинематики.</small>
 </section>
}
