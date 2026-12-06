import {useEffect,useRef,useState} from 'react';
import * as THREE from 'three';
import {loadReference,MAX_CAD_BYTES} from './cad_reference';
import type {CadReference} from './cad_reference';
import {CAD_BACKGROUND,createCadScene} from './cad_scene';
import {localDgbbPath,partVisible,validateDgbbParts} from './open_dgbb_match';
import type {OpenDgbbModel,OpenDgbbViewMode} from './open_dgbb_match';
import {bearingQuarterSection} from './quarter_cut';
import {fetchLocalCad} from './local_cad_fetch';
import type {FillFractions,SectionFillRequest,FillSectionStats} from './fill_section.js';
import {FillSectionLegend} from './fill_section_legend';
const views:Record<OpenDgbbViewMode,string>={all:'В сборе',no_outer:'Без наружного кольца',cage:'Только сепаратор'};
const cameraDefault={yaw:.75,pitch:.42,zoom:1,cut:false,cutAxis:'x',cutOffset:0};
type FrameState={status:'loading'|'ready'|'error';parts:number;triangles:number;sha:string};
const initial:FrameState={status:'loading',parts:0,triangles:0,sha:''};
export function OpenDgbbView({active,model,compact=false,fractions}:{active:boolean;model:OpenDgbbModel|null;compact?:boolean;fractions?:FillFractions}){
 if(!model||!active)return <div data-testid="open-dgbb-view" data-state="unavailable" className="quick-scene-empty"><b>3D-модель недоступна</b><p>Требуется точное открытое исполнение из каталога, с совпадающими обозначением и d/D/B. Расчёт доступен без 3D.</p></div>;
 return <LoadedDgbb key={model.id+':'+model.sha256.glb} model={model} compact={compact} fractions={fractions}/>;
}
function LoadedDgbb({model,compact,fractions}:{model:OpenDgbbModel;compact:boolean;fractions?:FillFractions}){
 const host=useRef<HTMLDivElement>(null),draw=useRef<null|(()=>void)>(null);
 const [mode,setMode]=useState<OpenDgbbViewMode>('all'),[camera,setCamera]=useState(cameraDefault),[frame,setFrame]=useState<FrameState>(initial),[error,setError]=useState('');
 const [quarter,setQuarter]=useState(false),[showFill,setShowFill]=useState(false);
 const savedCamera=useRef<typeof cameraDefault|null>(null);
 const fillCamera={...cameraDefault,yaw:Math.PI/2,pitch:.12};
 const canFill=compact&&mode==='all'&&!!fractions&&fractions.bearing!==null;
 const fill:SectionFillRequest|null=canFill&&quarter&&showFill&&fractions?{d:model.d_mm,D:model.D_mm,B:model.B_mm,shaft:null,fractions:{bearing:fractions.bearing,housing:null}}:null;
 function restoreFillPose(){const p=savedCamera.current;savedCamera.current=null;if(p)setCamera(p)}
 function toggleFill(){if(showFill){setShowFill(false);restoreFillPose()}else{savedCamera.current=camera;setCamera(fillCamera);setQuarter(true);setShowFill(true)}}
 useEffect(()=>{if(!canFill&&showFill){setShowFill(false);restoreFillPose()}},[canFill,showFill]);
 const [fillStats,setFillStats]=useState<FillSectionStats>({bearing:0,housing:0,bearingPainted:0,housingPainted:0,detail:null});
 const state=useRef({mode,camera,quarter,fill});state.current={mode,camera,quarter,fill};
 const drag=useRef<{x:number;y:number;yaw:number;pitch:number}|null>(null);
 useEffect(()=>{
  let stopped=false;const abort=new AbortController();let renderer:THREE.WebGLRenderer|undefined,scene:ReturnType<typeof createCadScene>|undefined,observer:ResizeObserver|undefined;
  const el=host.current!;
  const fail=(e:unknown)=>{if(stopped)return;setFrame({status:'error',parts:0,triangles:0,sha:''});setError(e instanceof Error?e.message:String(e));if(renderer)renderer.domElement.style.visibility='hidden';};
  const lost=(e:Event)=>{e.preventDefault();fail('WebGL недоступен или потерян контекст')};
  const dispose=()=>{observer?.disconnect();delete el.dataset.quarterRendered;draw.current=null;scene?.dispose();scene=undefined;if(renderer){renderer.domElement.removeEventListener('webglcontextlost',lost);renderer.dispose();renderer.forceContextLoss();renderer.domElement.remove();renderer=undefined;}};
  async function load(){
   try{
    const path=localDgbbPath(model),url=new URL(path,document.baseURI);
    if(url.origin!==location.origin)throw Error('Только локальная модель');
    const response=await fetchLocalCad(url.href,abort.signal);
    if(!response.ok)throw Error('Локальный GLB не найден');
    const length=response.headers.get('Content-Length');if(length!==null&&Number(length)>MAX_CAD_BYTES)throw Error('GLB превышает допустимый размер');
    const data=await response.arrayBuffer();
    if(data.byteLength<=0||data.byteLength>MAX_CAD_BYTES)throw Error('Некорректный размер GLB');
    const ref:CadReference=await loadReference(new File([data],model.id+'.glb',{type:'model/gltf-binary'}),{source:model.dimensions_source,author:'TriboLab 3D: предоставленная реконструкция',license:'local-only',accuracy:'reference',expectedSha:model.sha256.glb,localRights:true},null);
    validateDgbbParts(model,ref.geometry.parts.map(p=>p.name),ref.geometry.sizeMm);
    const section=bearingQuarterSection(ref.geometry,model.D_mm,model.B_mm);
    if(!section||section.axis!=='z')throw Error('Не подтверждена ось модели DGBB');
    if(stopped)return;
    renderer=new THREE.WebGLRenderer({antialias:true,alpha:false,preserveDrawingBuffer:compact});renderer.setPixelRatio(Math.min(window.devicePixelRatio,1.5));renderer.setClearColor(CAD_BACKGROUND);renderer.localClippingEnabled=true;
    renderer.domElement.setAttribute('aria-label','3D '+model.reference_designation);renderer.domElement.addEventListener('webglcontextlost',lost);el.appendChild(renderer.domElement);
    scene=createCadScene(ref);
    const render=()=>{
      if(stopped||!renderer||!scene)return;
      try{
       if(renderer.getContext().isContextLost())throw Error('WebGL потерян');
       const w=Math.max(1,el.clientWidth),h=Math.max(1,el.clientHeight);
       if(w<=1||h<=1)return;
       const {mode,camera,quarter,fill}=state.current;let parts=0;
       scene.scene.traverse(obj=>{if(obj instanceof THREE.Mesh&&!obj.userData.fillSection){obj.visible=partVisible(obj.name,mode);if(obj.visible)parts++;}});
       renderer.setSize(w,h,false);const stats=scene.frame({...camera,quarter:compact&&quarter?section:null,fill},w/h);renderer.render(scene.scene,scene.camera);
       setFillStats(old=>old.bearing===stats.bearing&&old.housing===stats.housing&&old.bearingPainted===stats.bearingPainted&&old.housingPainted===stats.housingPainted&&old.detail===stats.detail?old:stats);
       el.dataset.fillBearingCells=String(stats.bearing);el.dataset.fillHousingCells=String(stats.housing);el.dataset.fillBearingPainted=String(stats.bearingPainted);el.dataset.fillHousingPainted=String(stats.housingPainted);
       const triangles=renderer.info.render.triangles;
       if(parts===0||triangles<=0||renderer.getContext().isContextLost())throw Error('Пустой кадр GLB');
       renderer.domElement.style.visibility='visible';
       el.dataset.quarterRendered=String(compact&&quarter);
       setFrame({status:'ready',parts,triangles,sha:ref.file.sha256});setError('');
      }catch(e){fail(e);}
    };
    draw.current=render;observer=new ResizeObserver(render);observer.observe(el);render();
   }catch(e){if(!stopped){dispose();fail(e);}}
  }
  void load();
  return ()=>{stopped=true;abort.abort();dispose()};
 },[model,compact]);
 useEffect(()=>{draw.current?.()},[mode,camera,quarter,showFill,fractions?.bearing]);
 useEffect(()=>{const el=host.current!;const wheel=(e:WheelEvent)=>{e.preventDefault();setCamera(c=>({...c,zoom:Math.max(.5,Math.min(2,c.zoom*Math.exp(-e.deltaY*.0015)))}))};el.addEventListener('wheel',wheel,{passive:false});return()=>el.removeEventListener('wheel',wheel)},[]);
 return <div data-testid="open-dgbb-view" data-state={frame.status} data-model-id={model.id} data-mode={mode} data-parts={frame.parts} data-triangles={frame.triangles} data-sha256={frame.sha}>
 <div className="sectionhead"><b>{model.reference_brand?model.reference_brand+' ':''}{model.reference_designation}</b><span className="tag">Справочная GLB</span></div>
 <div ref={host} className="cad-mesh open-dgbb-mesh interactive-cad" style={{height:320}} data-testid="quick-dgbb-canvas" data-camera-yaw={camera.yaw} data-camera-pitch={camera.pitch} data-camera-zoom={camera.zoom} data-quarter-active={String(compact&&quarter)} data-quarter-axis="z" onPointerDown={e=>{if(e.button!==0||frame.status!=='ready')return;e.preventDefault();e.currentTarget.setPointerCapture(e.pointerId);drag.current={x:e.clientX,y:e.clientY,yaw:camera.yaw,pitch:camera.pitch}}} onPointerMove={e=>{const d=drag.current;if(d)setCamera(c=>({...c,yaw:d.yaw-(e.clientX-d.x)*.008,pitch:Math.max(-1.35,Math.min(1.35,d.pitch+(e.clientY-d.y)*.008))}))}} onPointerUp={()=>{drag.current=null}} onPointerCancel={()=>{drag.current=null}} onLostPointerCapture={()=>{drag.current=null}}/>
 {frame.status==='loading'&&<p role="status">Проверка локального GLB…</p>}
 {frame.status==='error'&&<p role="alert" className="notice" data-testid="open-dgbb-error"><b>3D-модель недоступна</b> · {error}. Расчёт доступен без 3D.</p>}
 {frame.status==='ready'&&<><div className="actions" data-testid="open-dgbb-modes">{Object.entries(views).map(([v,label])=><button type="button" key={v} aria-pressed={mode===v} onClick={()=>setMode(v as OpenDgbbViewMode)}>{label}</button>)}</div>
 {compact?<><div className="actions quick-cad-toolbar"><button type="button" data-testid="quarter-cut-toggle" aria-pressed={quarter} onClick={()=>{setQuarter(v=>!v);setShowFill(false);restoreFillPose()}}>Разрез 1/4</button>{canFill&&<button type="button" data-testid="fill-section-toggle" aria-pressed={!!fill} onClick={toggleFill}>Заполнение на разрезе</button>}<button type="button" onClick={()=>setCamera(fill?fillCamera:cameraDefault)}>Сброс ракурса</button></div><p className="muted quick-quarter-note" data-testid="cad-quarter-label">Разрез 1/4 — визуальная отсечка вокруг оси подшипника; не расчёт полости.</p>{fill&&<FillSectionLegend stats={fillStats} request={fill}/>}</>:<div className="actions"><button type="button" aria-label="Повернуть 3D влево" onClick={()=>setCamera(c=>({...c,yaw:c.yaw+.45}))}>↶</button><button type="button" aria-label="Повернуть 3D вправо" onClick={()=>setCamera(c=>({...c,yaw:c.yaw-.45}))}>↷</button><button type="button" aria-label="Приблизить 3D" onClick={()=>setCamera(c=>({...c,zoom:Math.min(2,c.zoom*1.15)}))}>+</button><button type="button" aria-label="Отдалить 3D" onClick={()=>setCamera(c=>({...c,zoom:Math.max(.5,c.zoom/1.15)}))}>−</button><button type="button" onClick={()=>setCamera(cameraDefault)}>Сброс ракурса</button></div>}</>}
 <p className="muted">Габариты по каталогу; внутренняя геометрия показана схематически. {model.d_mm} × {model.D_mm} × {model.B_mm} мм. Не OEM CAD. Свободный объём смазки и зазоры из модели не рассчитываются; материал базового сепаратора не определён.</p>
 </div>
}
