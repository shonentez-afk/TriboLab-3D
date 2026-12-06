import {useEffect,useRef,useState} from 'react';
import * as THREE from 'three';
import {inspectStep,loadReference,referenceMetadata} from './cad_reference';
import type {CadFile,CadProvenance,CadReference} from './cad_reference';
import {readCadManifest,checkManifestStep,checkManifestGeometry} from './cad_manifest';
import type {CadManifest} from './cad_manifest';
import {cadIndex,collectLocalCad,verifyLocalCad} from './cad_library';
import {auditLocalCad} from './cad_library_audit';
import type {CadLibraryAudit} from './cad_library_audit';
import {CAD_BACKGROUND,createCadScene,createCadRenderProbe} from './cad_scene';
import type {LocalCadEntry,LocalCadLibrary} from './cad_library';
import {nominalRelation} from './cad_library_match';
import type {CadContext} from './cad_library_match';
import type {QuarterSection} from './quarter_cut';
import type {SectionFillRequest,FillSectionStats} from './fill_section.js';
import {FillSectionLegend} from './fill_section_legend';
const initial:CadProvenance={source:'',author:'',license:'',accuracy:'unknown',expectedSha:'',localRights:false};
const accuracyLabels:Record<string,string>={unknown:'Не установлена',envelope:'Упрощённая оболочка',reference:'Справочная модель / сборка'};
const msg=(e:unknown)=>e instanceof Error?e.message:String(e);
const fmt=(n:number)=>n.toLocaleString('ru-RU',{maximumFractionDigits:4,useGrouping:false});

export function ReferenceMesh({model,slot,compact=false,quarterSpec=null,fill=null}:{model:Pick<CadReference,'geometry'>;slot:'A'|'B';compact?:boolean;quarterSpec?:QuarterSection|null;fill?:SectionFillRequest|null}){
 const host=useRef<HTMLDivElement>(null),draw=useRef<null|(()=>void)>(null);
 const drag=useRef<{x:number;y:number;yaw:number;pitch:number}|null>(null);
 const [yaw,setYaw]=useState(.85),[pitch,setPitch]=useState(.45),[zoom,setZoom]=useState(1);
 const [cut,setCut]=useState(false),[cutAxis,setCutAxis]=useState('x'),[cutOffset,setCutOffset]=useState(0);
 const [quarter,setQuarter]=useState(false);
 const [showFill,setShowFill]=useState(false);
 const savedPose=useRef<{yaw:number;pitch:number;zoom:number}|null>(null);
 const section=compact&&quarter?quarterSpec:null;
 const canFill=compact&&quarterSpec?.axis==='z'&&!!fill&&(fill.fractions.bearing!==null||fill.fractions.housing!==null);
 const fillActive=canFill&&showFill&&section?fill:null;
 function restoreFillPose(){const p=savedPose.current;savedPose.current=null;if(p){setYaw(p.yaw);setPitch(p.pitch);setZoom(p.zoom)}}
 function toggleFill(){if(showFill){setShowFill(false);restoreFillPose()}else{savedPose.current={yaw,pitch,zoom};setYaw(Math.PI/2);setPitch(.12);setZoom(1);setQuarter(true);setShowFill(true)}}
 useEffect(()=>{if(!canFill&&showFill){setShowFill(false);restoreFillPose()}},[canFill,showFill]);
 const latest=useRef({yaw,pitch,zoom,cut,cutAxis,cutOffset,quarter:section,fill:fillActive});latest.current={yaw,pitch,zoom,cut,cutAxis,cutOffset,quarter:section,fill:fillActive};
 const [fillStats,setFillStats]=useState<FillSectionStats>({bearing:0,housing:0,bearingPainted:0,housingPainted:0,detail:null});
 const [state,setState]=useState<'loading'|'ready'|'error'>('loading');
 useEffect(()=>{
   const el=host.current!;let renderer:THREE.WebGLRenderer;
   // Compact views render on demand, not in an animation loop. Preserve the
   // static drawing buffer so actual frame readback is independent of page
   // scrolling, focus, compositor repaint and PNG screenshot crop.
   try{renderer=new THREE.WebGLRenderer({antialias:true,alpha:false,preserveDrawingBuffer:compact});}catch{setState('error');return;}
   renderer.setPixelRatio(Math.min(window.devicePixelRatio,1.5));renderer.setClearColor(CAD_BACKGROUND);
   renderer.localClippingEnabled=true;
   renderer.domElement.setAttribute('aria-label','Геометрия GLB '+slot);el.appendChild(renderer.domElement);
   const scene=createCadScene(model);
   let stopped=false;
   const render=()=>{
     if(stopped||renderer.getContext().isContextLost())return;
     const w=Math.max(1,el.clientWidth),h=Math.max(1,el.clientHeight);renderer.setSize(w,h,false);
     const stats=scene.frame(latest.current,w/h);renderer.render(scene.scene,scene.camera);
     setFillStats(old=>old.bearing===stats.bearing&&old.housing===stats.housing&&old.bearingPainted===stats.bearingPainted&&old.housingPainted===stats.housingPainted&&old.detail===stats.detail?old:stats);
     el.dataset.fillBearingCells=String(stats.bearing);el.dataset.fillHousingCells=String(stats.housing);
     el.dataset.fillBearingPainted=String(stats.bearingPainted);el.dataset.fillHousingPainted=String(stats.housingPainted);
     if(renderer.getContext().isContextLost())throw Error('WebGL context lost');
     el.dataset.quarterRendered=String(!!latest.current.quarter);
   };
   const lost=(e:Event)=>{e.preventDefault();setState('error');};
   const restored=()=>{try{render();setState('ready');}catch{setState('error');}};
   renderer.domElement.addEventListener('webglcontextlost',lost);renderer.domElement.addEventListener('webglcontextrestored',restored);
   const safeDraw=()=>{try{render();}catch{setState('error');}};
   draw.current=safeDraw;const resize=new ResizeObserver(safeDraw);resize.observe(el);
   try{render();setState('ready');}catch{setState('error');}
   return ()=>{stopped=true;delete el.dataset.quarterRendered;draw.current=null;resize.disconnect();renderer.domElement.removeEventListener('webglcontextlost',lost);renderer.domElement.removeEventListener('webglcontextrestored',restored);scene.dispose();renderer.dispose();renderer.forceContextLoss();renderer.domElement.remove();};
 },[model,slot,compact]);
 useEffect(()=>{draw.current?.();},[yaw,pitch,zoom,cut,cutAxis,cutOffset,section,showFill,fill?.d,fill?.D,fill?.B,fill?.shaft,fill?.fractions.bearing,fill?.fractions.housing]);
 useEffect(()=>{const el=host.current!;const wheel=(e:WheelEvent)=>{e.preventDefault();setZoom(v=>Math.max(.5,Math.min(2,v*Math.exp(-e.deltaY*.0015))))};el.addEventListener('wheel',wheel,{passive:false});return()=>el.removeEventListener('wheel',wheel)},[]);
 return <><div className="cad-mesh interactive-cad" ref={host} data-testid="cad-mesh" data-state={state} data-camera-yaw={yaw} data-camera-pitch={pitch} data-camera-zoom={zoom} data-quarter-active={String(!!section)} data-quarter-axis={quarterSpec?.axis??''}
 onPointerDown={e=>{if(e.button!==0||state!=='ready')return;e.preventDefault();e.currentTarget.setPointerCapture(e.pointerId);drag.current={x:e.clientX,y:e.clientY,yaw,pitch}}}
 onPointerMove={e=>{const d=drag.current;if(d){setYaw(d.yaw-(e.clientX-d.x)*.008);setPitch(Math.max(-1.35,Math.min(1.35,d.pitch+(e.clientY-d.y)*.008)))}}}
 onPointerUp={()=>{drag.current=null}} onPointerCancel={()=>{drag.current=null}} onLostPointerCapture={()=>{drag.current=null}}/>{state==='error'&&<p className="notice">WebGL недоступен или потерян контекст; модель не считается визуально проверенной.</p>}
 {compact?<><div className="actions quick-cad-toolbar">{quarterSpec&&<button type="button" data-testid="quarter-cut-toggle" aria-pressed={!!section} disabled={state!=='ready'} onClick={()=>{setQuarter(v=>!v);setShowFill(false);restoreFillPose()}}>Разрез 1/4</button>}{canFill&&<button type="button" data-testid="fill-section-toggle" aria-pressed={!!fillActive} disabled={state!=='ready'} onClick={toggleFill}>Заполнение на разрезе</button>}<button type="button" onClick={()=>{setYaw(fillActive?Math.PI/2:.85);setPitch(fillActive ? .12 : .45);setZoom(1)}}>Сброс ракурса</button></div>{quarterSpec?<p className="muted quick-quarter-note" data-testid="cad-quarter-label">Разрез 1/4 — визуальная отсечка вокруг оси подшипника. Поверхности среза условны; объём полости не вычисляется.</p>:<p className="muted quick-quarter-note">Разрез недоступен: ось модели не подтверждена по габаритам подшипника.</p>}{fillActive&&<FillSectionLegend stats={fillStats} request={fillActive}/>}</>:<>
 <div className="actions"><label className="confirm"><input type="checkbox" aria-label={'Разрез CAD '+slot} checked={cut} onChange={e=>setCut(e.target.checked)}/>Визуальный разрез</label><label>Ось <select aria-label={'Ось разреза CAD '+slot} value={cutAxis} disabled={!cut} onChange={e=>setCutAxis(e.target.value)}><option value="x">X</option><option value="y">Y</option><option value="z">Z</option></select></label><label>Положение <input aria-label={'Положение разреза CAD '+slot} type="range" min={-100} max={100} value={cutOffset} disabled={!cut} onChange={e=>setCutOffset(Number(e.target.value))}/></label></div>{cut&&<p className="muted" data-testid="cad-cut-active">Визуальная отсечка по плоскости; не расчёт сечения или полости.</p>}
 <div className="actions"><button type="button" onClick={()=>setYaw(a=>a+.45)}>Повернуть влево</button><button type="button" onClick={()=>setYaw(a=>a-.45)}>Повернуть вправо</button><button type="button" onClick={()=>setPitch(a=>Math.min(1.35,a+.25))}>Выше</button><button type="button" onClick={()=>setPitch(a=>Math.max(-1.35,a-.25))}>Ниже</button><button type="button" onClick={()=>setZoom(a=>Math.min(2,a*1.15))}>Приблизить</button><button type="button" onClick={()=>setZoom(a=>Math.max(.5,a/1.15))}>Отдалить</button><button type="button" onClick={()=>{setYaw(.85);setPitch(.45);setZoom(1)}}>Сброс ракурса</button></div></>}</>;
}
function ReferenceSlot({slot,download,library,contexts}:{slot:'A'|'B';download:(name:string,data:string,mime:string)=>void;library:LocalCadLibrary;contexts:CadContext[]}){
 const [p,setP]=useState<CadProvenance>(initial),[step,setStep]=useState<CadFile|null>(null),[model,setModel]=useState<CadReference|null>(null),[busy,setBusy]=useState(false),[error,setError]=useState('');
 const [manifest,setManifest]=useState<CadManifest|null>(null);
 const [contextIndex,setContextIndex]=useState(0),[choice,setChoice]=useState(''),[libraryRights,setLibraryRights]=useState(false);
 const [association,setAssociation]=useState<null|{asset_id:string|null;manifest_sha256:string;context_label:string;report_sha256:string|null;bearing:string;housing:string;relation:string|null;geometry_verified_for_oem:false}>(null);
 const context=contexts[contextIndex]??contexts[0];
 const suggestions=cadIndex.filter(row=>!!nominalRelation(row,context));
 const selected=library.entries.find(e=>e.manifestFile.name===choice);
 const candidates=[...library.entries].sort((a,b)=>Number(!!b.registered&&!!nominalRelation(b.registered,context))-Number(!!a.registered&&!!nominalRelation(a.registered,context)));
 const generation=useRef(0);useEffect(()=>()=>{generation.current++;},[]);
 const ready=p.localRights&&!!p.source.trim()&&!!p.author.trim()&&!!p.license;
 const disabled=busy||!!model;
 const locked=disabled||!!manifest;
 function change<K extends keyof CadProvenance>(k:K,v:CadProvenance[K]){setP(old=>({...old,[k]:v}));setError('');}
 async function loadLibrary(entry:LocalCadEntry){
   if(!libraryRights||busy)return;
   const seq=++generation.current;setBusy(true);setError('');setModel(null);setStep(null);setManifest(null);setAssociation(null);
   try{
     const m=entry.manifest,result=await verifyLocalCad(entry,libraryRights),p=result.provenance,st=result.step;
     if(seq===generation.current){
       setP(p);setStep(st);setManifest(m);setModel(result);
       setAssociation({asset_id:entry.registered?.id??null,manifest_sha256:entry.manifestSha,context_label:context.label,report_sha256:context.sha,
        bearing:context.input.bearing.designation,housing:context.input.assembly?.designation??'',relation:entry.registered?nominalRelation(entry.registered,context):null,geometry_verified_for_oem:false});
     }
   }catch(e){if(seq===generation.current){setError(msg(e));setP(initial);}}
   finally{if(seq===generation.current)setBusy(false);}
 }
 async function importManifest(file:File){
   const seq=++generation.current;setBusy(true);setError('');setModel(null);setStep(null);setManifest(null);setAssociation(null);setP(initial);
   try{const result=await readCadManifest(file);if(seq===generation.current){setManifest(result);setP(result.provenance);}}
   catch(e){if(seq===generation.current)setError(msg(e));}
   finally{if(seq===generation.current)setBusy(false);}
 }
 async function read(file:File,asStep:boolean){
   const seq=++generation.current;setBusy(true);setError('');setModel(null);setAssociation(null);
   if(asStep)setStep(null);
   try{
     if(asStep){const result=await inspectStep(file);if(manifest)checkManifestStep(manifest,result);if(seq===generation.current)setStep(result);}
     else{const result=await loadReference(file,p,step);if(manifest)checkManifestGeometry(manifest,result.file,result.geometry,step);if(seq===generation.current)setModel(result);}
   }catch(e){if(seq===generation.current)setError(msg(e));}
   finally{if(seq===generation.current)setBusy(false);}
 }
 function clear(){generation.current++;setModel(null);setStep(null);setManifest(null);setAssociation(null);setP(initial);setError('');setBusy(false);setLibraryRights(false);setChoice('');}
 return <section className="panel cad-slot" data-testid={'cad-slot-'+slot}><div className="sectionhead"><h2>Справочная модель {slot}</h2><span className="tag">Не точная OEM-геометрия</span></div>
 <div className="note" data-testid="cad-context">
 <label className="field"><span>Контекст подбора</span><select aria-label={'Контекст CAD '+slot} value={contextIndex} disabled={disabled} onChange={e=>{setContextIndex(Number(e.target.value));setChoice('');setLibraryRights(false)}}>{contexts.map((c,i)=><option key={i} value={i}>{c.label}</option>)}</select></label>
 <p>{context.input.bearing.designation||'Подшипник не задан'} · {context.input.assembly?.designation||'Корпус не задан'}</p>{context.sha&&<p className="cad-hash" data-testid="cad-context-sha">SHA-256: {context.sha}</p>}
 <p>Справочные совпадения: {suggestions.length}</p>
 {suggestions.length?<ul>{suggestions.map(row=><li key={row.id} data-testid="cad-suggestion">{row.title} — {nominalRelation(row,context)}</li>)}</ul>:<p data-testid="cad-no-match">Нет подходящей модели в реестре. Не подбираем по похожему обозначению или габаритам.</p>}
 <p className="muted">Связь только для справочного просмотра; не подтверждает монтаж, исполнение, ось вала или геометрию расчёта.</p></div>
 {library.entries.length>0&&<div className="fields"><label className="field"><span>Локальная библиотека</span><select aria-label={'Модель библиотеки '+slot} value={choice} disabled={disabled} onChange={e=>{setChoice(e.target.value);setLibraryRights(false)}}><option value="">Выберите файл</option>{candidates.map(e=><option key={e.manifestFile.name} value={e.manifestFile.name}>{e.registered?.title??e.manifest.glb.name}{e.registered?nominalRelation(e.registered,context)?' · справочное совпадение':' · реестр':' · вне реестра'}</option>)}</select></label>
 {selected&&<p>{selected.registered?'CAD JSON совпал с реестром; геометрия проверяется при открытии.':'Вне реестра; связи с каталогом нет.'} · {selected.manifest.provenance.author} · {selected.manifest.provenance.license}</p>}
 <label className="confirm"><input type="checkbox" aria-label={'Право просмотра библиотеки '+slot} checked={libraryRights} disabled={disabled||!selected} onChange={e=>setLibraryRights(e.target.checked)}/>Подтверждаю право локального просмотра выбранной модели</label><button type="button" disabled={disabled||!selected||!libraryRights} onClick={()=>{if(selected)void loadLibrary(selected)}}>Открыть из библиотеки {slot}</button></div>}
 <div className="actions"><label className="filebutton">Открыть CAD JSON<input aria-label={'Открыть CAD JSON '+slot} type="file" accept=".json" disabled={disabled} onChange={e=>{const f=e.target.files?.[0];e.target.value='';if(f)void importManifest(f)}}/></label></div>
 {manifest&&<div className="note" data-testid="cad-manifest"><b>Метаданные загружены (не подписаны)</b><p>{manifest.sourceClass} · {manifest.converter??'Исходный GLB'} · {manifest.axes}</p><p>Ожидается: {manifest.step?manifest.step.name+' + ':''}{manifest.glb.name}</p><p>Лицензия и происхождение заявлены в файле. Требуется ваше подтверждение права.</p></div>}
 <div className="fields">
 <label className="field"><span>Источник / обозначение / редакция</span><input aria-label={'Источник CAD '+slot} maxLength={1000} value={p.source} disabled={locked} onChange={e=>change('source',e.target.value)}/></label>
 <label className="field"><span>Автор / правообладатель</span><input aria-label={'Автор CAD '+slot} maxLength={300} value={p.author} disabled={locked} onChange={e=>change('author',e.target.value)}/></label>
 <label className="field"><span>Лицензия по источнику</span><select aria-label={'Лицензия CAD '+slot} value={p.license} disabled={locked} onChange={e=>change('license',e.target.value)}><option value="">Не выбрана</option><option value="CC0-1.0">CC0 1.0</option><option value="CC-BY-4.0">CC BY 4.0</option><option value="local-only">Только локальный просмотр по разрешению</option></select></label>
 <label className="field"><span>Класс точности (заявленный)</span><select aria-label={'Класс CAD '+slot} value={p.accuracy} disabled={locked} onChange={e=>change('accuracy',e.target.value)}>{Object.entries(accuracyLabels).map(([v,label])=><option key={v} value={v}>{label}</option>)}</select></label>
 <label className="field"><span>Ожидаемый SHA-256 GLB (если есть манифест)</span><input aria-label={'Ожидаемый SHA CAD '+slot} maxLength={64} value={p.expectedSha} disabled={locked} onChange={e=>change('expectedSha',e.target.value)}/></label>
 </div>
 <label className="confirm"><input type="checkbox" aria-label={'Право локального просмотра CAD '+slot} checked={p.localRights} disabled={disabled} onChange={e=>change('localRights',e.target.checked)}/>Подтверждаю право на локальный просмотр. Лицензия и класс не проверяются автоматически.</label>
 <div className="actions"><label className="filebutton">Исходный STEP (необязательно)<input aria-label={'Исходный STEP '+slot} type="file" accept=".step,.stp" disabled={!ready||disabled||!!manifest&&!manifest.step} onChange={e=>{const f=e.target.files?.[0];e.target.value='';if(f)void read(f,true)}}/></label><label className="filebutton">Открыть GLB<input aria-label={'Открыть GLB '+slot} type="file" accept=".glb" disabled={!ready||disabled||!!manifest?.step&&!step} onChange={e=>{const f=e.target.files?.[0];e.target.value='';if(f)void read(f,false)}}/></label><button type="button" onClick={clear}>Очистить модель {slot}</button></div>
 {busy&&<p role="status">Чтение локального файла…</p>}{error&&<p className="notice" role="alert" data-testid="cad-error">{error}</p>}
 {step&&<div className="note" data-testid="cad-step"><b>{step.name}</b><p className="cad-hash">SHA-256: {step.sha256}</p><p>STEP: проверен только формат обмена и хеш файла. Тела не разобраны, преобразование в GLB и соответствие файлов не проверены.</p></div>}
 {model?<div data-testid="cad-loaded" data-sha={model.file.sha256}><h3>{model.file.name}</h3>
 <p className="cad-hash" data-testid="cad-sha">SHA-256: {model.file.sha256}</p>
 {association&&<div className="note" data-testid="cad-library-association"><b>{association.asset_id?'Модель из реестра':'Локальная модель вне реестра'}</b><p>Контекст при выборе: {association.context_label} · {association.bearing||'—'} · {association.housing||'—'}</p><p>{association.relation??'Нет установленной связи с каталожной записью.'}</p>{association.report_sha256&&<p className="cad-hash">{association.report_sha256}</p>}</div>}
 {manifest&&<p className="note" data-testid="cad-manifest-match">Файлы, хеши, габариты и число элементов совпали с CAD JSON. Само преобразование и права не удостоверены просмотрщиком.</p>}
 <p className="muted">{p.expectedSha.trim()?'Совпадает с введённым SHA-256.':'Хеш вычислен; эталонный хеш не задан.'} · {model.file.bytes} байт</p>
 <p>{p.source} · {p.author} · {p.license} · {accuracyLabels[p.accuracy]}</p>
 <p data-testid="cad-bounds">Габариты X × Y × Z: {model.geometry.sizeMm.map(fmt).join(' × ')} мм</p><p data-testid="cad-counts">Деталей: {model.geometry.parts.length} · вершин: {model.geometry.vertices} · треугольников: {model.geometry.triangles}</p>
 <p className="muted">Исходные координаты glTF: метры, Y вверх. Для кадрирования применяется только масштаб отображения; ориентация вала и монтаж не подтверждены. Материалы нейтральные, текстуры и движение не моделируются.</p>
 <ReferenceMesh key={model.file.sha256} model={model} slot={slot}/>
 <button type="button" onClick={()=>download('cad-reference-'+slot+'-'+model.file.sha256.slice(0,12)+'.json',JSON.stringify({...referenceMetadata(model),library_association:association,manifest_match:manifest?{schema:manifest.schema,byte_hashes_and_mesh_match:true,converter_declared:manifest.converter,source_class:manifest.sourceClass,source_file:manifest.sourceFile,archive_sha256_declared:manifest.archiveSha,axes_declared:manifest.axes,authenticated:false}:null},null,2),'application/json')}>Экспорт сведений CAD {slot}</button>
 </div>:<p className="muted">Выберите статический локальный GLB 2.0 с встроенным буфером; до 16 МиБ. STEP без GLB не отображается.</p>}
 </section>;
}
export function CadReferenceView({download,contexts}:{download:(name:string,data:string,mime:string)=>void;contexts:CadContext[]}){
 const [library,setLibrary]=useState<LocalCadLibrary>({entries:[],rejected:[]}),[busy,setBusy]=useState(false),[error,setError]=useState('');
 const [audit,setAudit]=useState<CadLibraryAudit|null>(null),[auditRights,setAuditRights]=useState(false),[auditBusy,setAuditBusy]=useState(false),[auditProgress,setAuditProgress]=useState(0);
 const cancelAudit=useRef(false);
 const generation=useRef(0);useEffect(()=>()=>{generation.current++;},[]);
 async function selectFiles(files:File[]){const seq=++generation.current;setBusy(true);setError('');setLibrary({entries:[],rejected:[]});setAudit(null);setAuditRights(false);
   try{const result=await collectLocalCad(files);if(seq===generation.current)setLibrary(result);}
   catch(e){if(seq===generation.current)setError(msg(e));}
   finally{if(seq===generation.current)setBusy(false);}
 }
 async function runAudit(){
   if(!auditRights||auditBusy||busy)return;
   const seq=++generation.current;cancelAudit.current=false;setAuditBusy(true);setAudit(null);setAuditProgress(0);setError('');
   let probe:ReturnType<typeof createCadRenderProbe>|null=null,probeError='';
   try{probe=createCadRenderProbe();}catch(e){probeError=msg(e);}
   try{
     const result=await auditLocalCad(library,{localRights:auditRights,render:probe?probe.render:()=>{throw Error('WebGL недоступен: '+probeError)},
       shouldContinue:()=>seq===generation.current&&!cancelAudit.current,progress:n=>{if(seq===generation.current)setAuditProgress(n);}});
     if(seq===generation.current)setAudit(result);
   }catch(e){if(seq===generation.current)setError(msg(e));}
   finally{probe?.dispose();if(seq===generation.current)setAuditBusy(false);}
 }
 return <div data-testid="cad-reference-view"><section className="panel"><h2>Локальный CAD-предпросмотр</h2><p className="notice">Отдельные справочные модели A/B не меняют расчёт, паспорта, каталог, монтаж и свободный объём. Это не CFD и не точная OEM-модель. Измеряются только габариты загруженной треугольной геометрии. Никаких внешних файлов, запросов или загрузки на сервер.</p><p className="muted">Файлы остаются у пользователя; просмотр и сведения хранятся только в открытом разделе. Экспорт JSON не содержит геометрию. При выходе из раздела предпросмотр сбрасывается. Оригинальные STEP/GLB не изменяются.</p></section><section className="panel" data-testid="cad-library"><h2>Локальная библиотека CAD · {cadIndex.length} записей реестра</h2><p>Распакуйте переданный CAD ZIP. Выберите папку models или все файлы отдельной группы. Геометрия не входит в установщик. Приёмка файлов при открытии, без сетевых запросов.</p>
 <div className="actions"><label className="filebutton">Выбрать папку моделей<input type="file" aria-label="Выбрать папку CAD" ref={el=>{el?.setAttribute('webkitdirectory','')}} multiple disabled={busy||auditBusy} onChange={e=>{const files=Array.from(e.target.files??[]);e.target.value='';if(files.length)void selectFiles(files)}}/></label><label className="filebutton">Выбрать файлы группы<input type="file" aria-label="Файлы библиотеки CAD" multiple accept=".json,.step,.stp,.glb" disabled={busy||auditBusy} onChange={e=>{const files=Array.from(e.target.files??[]);e.target.value='';if(files.length)void selectFiles(files)}}/></label></div>
 <p data-testid="cad-library-count">Комплектов файлов: {library.entries.length} · из реестра: {library.entries.filter(e=>!!e.registered).length}</p>{busy&&<p role="status">Чтение локальных метаданных…</p>}{error&&<p role="alert" className="notice">{error}</p>}{library.rejected.length>0&&<details data-testid="cad-library-rejected"><summary>Отклонено: {library.rejected.length}</summary><ul>{library.rejected.map((e,i)=><li key={i}>{e}</li>)}</ul></details>}
 {library.entries.length>0&&<div className="note" data-testid="cad-batch-audit"><h3>Контроль всех файлов и WebGL</h3><p>Проверка по очереди: исходные файлы, SHA-256, границы, количество элементов и два реально отрисованных ракурса 256×256. Не экспертная визуальная или юридическая приёмка.</p>
 <label className="confirm"><input type="checkbox" aria-label="Право проверки всей CAD-библиотеки" checked={auditRights} disabled={auditBusy||busy} onChange={e=>setAuditRights(e.target.checked)}/>Подтверждаю право локальной проверки всех выбранных файлов</label>
 <div className="actions"><button type="button" disabled={!auditRights||busy||auditBusy} onClick={()=>void runAudit()}>Проверить библиотеку</button>{auditBusy&&<button type="button" onClick={()=>{cancelAudit.current=true}}>Остановить после текущей модели</button>}{audit&&<button type="button" onClick={()=>download('tribolab-cad-library-audit.json',JSON.stringify(audit,null,2),'application/json')}>Экспорт проверки CAD</button>}</div>
 {auditBusy&&<p role="status">Проверено: {auditProgress} / {library.entries.length}</p>}
 {audit&&<div data-testid="cad-audit-result"><p data-testid="cad-audit-summary">Геометрия: {audit.geometry_pass}/{audit.filesets} · WebGL: {audit.render_pass}/{audit.filesets}</p><p data-testid="cad-audit-registered">Реестр: геометрия {audit.registered_geometry_pass}/{audit.registered_expected} · WebGL {audit.registered_render_pass}/{audit.registered_expected}</p>
 {!audit.complete&&<p className="notice">Проверка прервана; непроверенные файлы не засчитаны.</p>}
 {audit.missing_or_failed_registered_ids.length>0&&<p className="muted">Непроверенных или отклонённых записей реестра: {audit.missing_or_failed_registered_ids.length}</p>}
 <details><summary>Результаты по моделям ({audit.rows.length})</summary><div className="tablewrap"><table><thead><tr><th>Файл / запись</th><th>Геометрия</th><th>Два ракурса WebGL</th><th>Причина</th></tr></thead><tbody>{audit.rows.map(row=><tr key={row.manifest} data-testid="cad-audit-row"><td>{row.manifest}</td><td>{row.geometry_status==='pass'?'PASS':'FAIL'}</td><td>{row.render_status==='pass'?'PASS':row.render_status==='fail'?'FAIL':'Не проверено'}</td><td>{row.error??'—'}</td></tr>)}</tbody></table></div></details><p className="muted">Результаты не переносятся в расчёт или паспорт. Право просмотра каждой отдельной модели подтверждается отдельно.</p></div>}
 </div>}
 <details><summary>Все справочные модели ({cadIndex.length})</summary><div className="tablewrap"><table><thead><tr><th>Модель</th><th>Класс</th><th>Автор / лицензия</th></tr></thead><tbody>{cadIndex.map(row=><tr data-testid="cad-index-row" key={row.id}><td>{row.title}</td><td>{row.kind==='envelope'||row.kind==='housing'?'Габаритная':'Справочная'}</td><td>{row.author} · {row.license}</td></tr>)}</tbody></table></div></details></section>
 <div className="two cad-pair"><ReferenceSlot slot="A" download={download} library={library} contexts={contexts}/><ReferenceSlot slot="B" download={download} library={library} contexts={contexts}/></div></div>;
}
