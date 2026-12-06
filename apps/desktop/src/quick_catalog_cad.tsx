import {useEffect,useMemo,useState} from 'react';
import {Box3,Matrix4,Vector3} from 'three';
import mounted from './mounted_cad_catalog.json';
import range from './snl_range_registry.json';
import {buildQuickCadChoices} from './cad_exact_identity';
import type {CadAsset,QuickCadChoice,MountedRegistry,RangeRegistry} from './cad_exact_identity';
import {ReferenceMesh} from './cad_reference_view';
import {loadReference} from './cad_reference';
import type {CadGeometry} from './cad_reference';
import {SnlFeed} from './snl_feed';
import {bearingQuarterSection} from './quarter_cut';
import {fetchLocalCad} from './local_cad_fetch';
import type {FillFractions,SectionFillRequest} from './fill_section.js';

export const quickCadCatalog=buildQuickCadChoices(mounted as MountedRegistry,range as RangeRegistry);
export function cadChoiceLabel(c:QuickCadChoice){
 const mount=c.kind==='bearing'?'': ' · '+(c.kind==='insert'?c.assembly:c.housing)+' · вал Ø'+c.shaft_mm+' мм · '+(c.adapter??'без втулки');
 return c.bearing+mount+(c.kind==='split'?' · '+(c.seal??'уплотнение не отображается'):'');
}
type Loaded={asset:CadAsset;geometry:CadGeometry};
type Mode='assembly'|'open'|'housing'|'bearing'|'seal'|'feed';
async function loadAsset(a:CadAsset,signal:AbortSignal):Promise<Loaded>{
 if(!/^[A-Z0-9_]+\.glb$/.test(a.file)||!['mounted-cad','snl-range'].includes(a.directory)||a.bytes<=0||a.bytes>16*1024*1024)throw Error('Недопустимый ресурс CAD');
 const r=await fetchLocalCad(import.meta.env.BASE_URL+a.directory+'/'+a.file,signal);
 if(!r.ok)throw Error('Локальный ресурс отсутствует: '+a.file);
 const blob=await r.blob();
 if(blob.size!==a.bytes)throw Error('Размер файла отличается от реестра: '+a.file);
 const model=await loadReference(new File([blob],a.file),{source:a.source,author:'TriboLab 3D catalogue reconstruction',license:'local-only',accuracy:'reference',expectedSha:a.sha256,localRights:true},null);
 return {asset:a,geometry:model.geometry};
}
const capNames=new Set(['Cap','CenterInlet','OffsetInlet','CapBolts','LiftingEye']);
function geometryFor(parts:CadGeometry['parts']):CadGeometry|null{
 if(!parts.length)return null;
 const box=new Box3(),matrix=new Matrix4(),point=new Vector3();
 for(const p of parts){
  matrix.fromArray(p.matrix);
  for(let i=0;i<p.positions.length;i+=3)box.expandByPoint(point.fromArray(p.positions,i).applyMatrix4(matrix));
 }
 if(box.isEmpty())return null;
 return {parts,min:box.min.toArray(),max:box.max.toArray(),sizeMm:box.getSize(point).multiplyScalar(1000).toArray(),vertices:parts.reduce((n,p)=>n+p.positions.length/3,0),triangles:parts.reduce((n,p)=>n+(p.indices?.length??p.positions.length/3)/3,0)};
}
function LoadedCad({choice,compact,fractions}:{choice:QuickCadChoice;compact:boolean;fractions?:FillFractions}){
 const [models,setModels]=useState<Loaded[]|null>(null),[error,setError]=useState(''),[mode,setMode]=useState<Mode>(choice.kind==='bearing'?'bearing':'assembly');
 useEffect(()=>{
  const controller=new AbortController();
  Promise.all(choice.assets.map(a=>loadAsset(a,controller.signal))).then(m=>{if(!controller.signal.aborted)setModels(m)}).catch(e=>{if(!controller.signal.aborted)setError(e instanceof Error?e.message:String(e))});
  return()=>controller.abort();
 },[choice]);
 const shown=useMemo(()=>{
  if(!models||mode==='feed')return null;
  const parts=models.filter(m=>mode==='assembly'||mode==='open'||m.asset.role===mode).flatMap(m=>m.geometry.parts.filter(p=>!(mode==='open'&&m.asset.role==='housing'&&capNames.has(p.name))));
  const geometry=geometryFor(parts);return geometry?{geometry}:null;
 },[models,mode]);
 const quarterSpec=useMemo(()=>{const b=models?.find(m=>m.asset.role==='bearing');return b?bearingQuarterSection(b.geometry,choice.outer_mm,choice.width_mm):null},[models,choice.outer_mm,choice.width_mm]);
 const fill:SectionFillRequest|null=compact&&quarterSpec?.axis==='z'&&choice.construction==='open'&&fractions&&['assembly','bearing'].includes(mode)?{d:choice.bore_mm,D:choice.outer_mm,B:choice.width_mm,shaft:mode==='assembly'&&choice.kind==='split'&&choice.seal?choice.shaft_mm:null,fractions:{bearing:fractions.bearing,housing:mode==='assembly'&&choice.kind==='split'&&choice.seal?fractions.housing:null}}:null;
 const mounted=choice.kind!=='bearing',canOpen=models?.some(m=>m.asset.role==='housing'&&m.geometry.parts.some(p=>p.name==='Cap'));
 const modes:[Mode,string][]=[...(mounted?([['assembly','Узел в сборе'],['housing','Только корпус']] as [Mode,string][]):[]),...(canOpen?([['open','Без крышки']] as [Mode,string][]):[]),['bearing',choice.kind==='insert'?'Вставка отдельно':'Подшипник отдельно'],...(choice.seal?([['seal','Только уплотнения']] as [Mode,string][]):[]),...(choice.kind==='split'?([['feed','Подача смазки SNL']] as [Mode,string][]):[])];
 return <section data-testid="quick-exact-cad" data-state={error?'error':models?'ready':'loading'} data-cad-key={choice.key} data-shaft={choice.shaft_mm??''} data-adapter={choice.adapter??''} data-seal={choice.seal??''} data-mode={mode}>
 <p><b>{cadChoiceLabel(choice)}</b></p>
 <p className="muted">d / D / B: {choice.bore_mm} / {choice.outer_mm} / {choice.width_mm} мм.{choice.locatingRing?' · Два кольца '+choice.locatingRing+'.':''} {choice.kind==='insert'?'Уплотнения вставки показаны как в исходном GLB. ':''}Источник геометрии: каталог {choice.manufacturer}. Производитель установленного узла не задан. Справочная реконструкция, не измеренная OEM-геометрия. Свободный объём и распределение смазки по GLB не рассчитываются.</p>
 {error?<p role="alert" className="notice" data-testid="quick-exact-cad-error">3D-модель недоступна: {error}. Расчёт доступен без 3D.</p>:!models?<p role="status">Загружается исходная CAD-модель…</p>:<>
 <div className="actions">{modes.map(([k,label])=><button type="button" key={k} aria-pressed={mode===k} onClick={()=>setMode(k)}>{label}</button>)}</div>
 {mode==='feed'?<SnlFeed assembly={undefined} adapter={choice.adapter}/>:shown?<ReferenceMesh model={shown} slot="A" compact={compact} quarterSpec={quarterSpec} fill={fill}/>:<p role="status">3D-модель недоступна для выбранного вида. Расчёт доступен без 3D.</p>}
 <small>Проверяются размер и SHA-256 каждого локального файла. Права на внешнее распространение и геометрическая точность требуют отдельной проверки.</small></>}
 </section>;
}
export function ExactCadView({active,choice,compact=false,fractions}:{active:boolean;choice:QuickCadChoice;compact?:boolean;fractions?:FillFractions}){
 return active?<LoadedCad key={choice.key} choice={choice} compact={compact} fractions={fractions}/>:<p className="muted">3D открывается в активном калькуляторе.</p>;
}
