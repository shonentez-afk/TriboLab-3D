import {useEffect,useRef,useState} from 'react';
import * as THREE from 'three';
import {inspectStep,loadReference,referenceMetadata} from './cad_reference';
import type {CadFile,CadProvenance,CadReference} from './cad_reference';
import {readCadManifest,checkManifestStep,checkManifestGeometry} from './cad_manifest';
import type {CadManifest} from './cad_manifest';
const initial:CadProvenance={source:'',author:'',license:'',accuracy:'unknown',expectedSha:'',localRights:false};
const accuracyLabels:Record<string,string>={unknown:'Не установлена',envelope:'Упрощённая оболочка',reference:'Справочная модель / сборка'};
const colors=[0x8198af,0x596f85,0xb7c4ce,0x718c9b,0x9ca8af,0x52667c];
const msg=(e:unknown)=>e instanceof Error?e.message:String(e);
const fmt=(n:number)=>n.toLocaleString('ru-RU',{maximumFractionDigits:4,useGrouping:false});

function ReferenceMesh({model,slot}:{model:CadReference;slot:'A'|'B'}){
 const host=useRef<HTMLDivElement>(null),draw=useRef<null|(()=>void)>(null);
 const [yaw,setYaw]=useState(.85),[pitch,setPitch]=useState(.45),[zoom,setZoom]=useState(1);
 const [cut,setCut]=useState(false),[cutAxis,setCutAxis]=useState('x'),[cutOffset,setCutOffset]=useState(0);
 const latest=useRef({yaw,pitch,zoom,cut,cutAxis,cutOffset});latest.current={yaw,pitch,zoom,cut,cutAxis,cutOffset};
 const [state,setState]=useState<'loading'|'ready'|'error'>('loading');
 useEffect(()=>{
   const el=host.current!;let renderer:THREE.WebGLRenderer;
   try{renderer=new THREE.WebGLRenderer({antialias:true,alpha:false});}catch{setState('error');return;}
   renderer.setPixelRatio(Math.min(window.devicePixelRatio,1.5));renderer.setClearColor(0xe9eef4);
   renderer.localClippingEnabled=true;const plane=new THREE.Plane();
   renderer.domElement.setAttribute('aria-label','Геометрия GLB '+slot);el.appendChild(renderer.domElement);
   const scene=new THREE.Scene(),group=new THREE.Group(),g=model.geometry;
   const min=new THREE.Vector3().fromArray(g.min),max=new THREE.Vector3().fromArray(g.max),center=min.clone().add(max).multiplyScalar(.5);
   const scale=1.6/max.clone().sub(min).toArray().reduce((a,b)=>Math.max(a,b),0);
   group.scale.setScalar(scale);group.position.copy(center).multiplyScalar(-scale);scene.add(group);
   const geometries:THREE.BufferGeometry[]=[],materials:THREE.Material[]=[];
   for(const [i,p] of g.parts.entries()){
     const geo=new THREE.BufferGeometry();geo.setAttribute('position',new THREE.BufferAttribute(p.positions,3));
     if(p.indices)geo.setIndex(new THREE.BufferAttribute(p.indices,1));
     geo.computeVertexNormals();geo.computeBoundingBox();geo.computeBoundingSphere();geometries.push(geo);
     const material=new THREE.MeshStandardMaterial({color:colors[i%colors.length],roughness:.55,metalness:.18,side:THREE.DoubleSide,clippingPlanes:[]});materials.push(material);
     const mesh=new THREE.Mesh(geo,material);mesh.name=p.name;mesh.matrix.fromArray(p.matrix);mesh.matrixAutoUpdate=false;group.add(mesh);
   }
   scene.add(new THREE.HemisphereLight(0xffffff,0x596a84,2.2));
   const light=new THREE.DirectionalLight(0xffffff,2.8);light.position.set(3,5,6);scene.add(light);
   const back=new THREE.DirectionalLight(0xb9d9ff,1.5);back.position.set(-4,-2,3);scene.add(back);
   const camera=new THREE.PerspectiveCamera(36,1,.01,1000),radius=max.clone().sub(min).length()*scale/2;
   let stopped=false;
   const render=()=>{
     if(stopped||renderer.getContext().isContextLost())return;
     const w=Math.max(1,el.clientWidth),h=Math.max(1,el.clientHeight);renderer.setSize(w,h,false);camera.aspect=w/h;
     const v=THREE.MathUtils.degToRad(camera.fov/2),hf=Math.atan(Math.tan(v)*camera.aspect),a=latest.current;
     const distance=Math.max(radius*1.12/Math.sin(Math.min(v,hf))/a.zoom,radius*1.5);
     camera.position.set(distance*Math.sin(a.yaw)*Math.cos(a.pitch),distance*Math.sin(a.pitch),distance*Math.cos(a.yaw)*Math.cos(a.pitch));
     plane.normal.set(a.cutAxis==='x'?1:0,a.cutAxis==='y'?1:0,a.cutAxis==='z'?1:0);plane.constant=a.cutOffset*scale*max.clone().sub(min).getComponent(a.cutAxis==='x'?0:a.cutAxis==='y'?1:2)/200;
     for(const m of materials){if(m.clippingPlanes?.length!==Number(a.cut)){m.clippingPlanes=a.cut?[plane]:[];m.needsUpdate=true;}}
     camera.lookAt(0,0,0);camera.updateProjectionMatrix();renderer.render(scene,camera);
   };
   const lost=(e:Event)=>{e.preventDefault();setState('error');};
   const restored=()=>{try{render();setState('ready');}catch{setState('error');}};
   renderer.domElement.addEventListener('webglcontextlost',lost);renderer.domElement.addEventListener('webglcontextrestored',restored);
   const safeDraw=()=>{try{render();}catch{setState('error');}};
   draw.current=safeDraw;const resize=new ResizeObserver(safeDraw);resize.observe(el);
   try{render();setState('ready');}catch{setState('error');}
   return ()=>{stopped=true;draw.current=null;resize.disconnect();renderer.domElement.removeEventListener('webglcontextlost',lost);renderer.domElement.removeEventListener('webglcontextrestored',restored);for(const g of geometries)g.dispose();for(const m of materials)m.dispose();renderer.dispose();renderer.forceContextLoss();renderer.domElement.remove();scene.clear();};
 },[model,slot]);
 useEffect(()=>{draw.current?.();},[yaw,pitch,zoom,cut,cutAxis,cutOffset]);
 return <><div className="cad-mesh" ref={host} data-testid="cad-mesh" data-state={state}/>{state==='error'&&<p className="notice">WebGL недоступен или потерян контекст; модель не считается визуально проверенной.</p>}
 <div className="actions"><label className="confirm"><input type="checkbox" aria-label={'Разрез CAD '+slot} checked={cut} onChange={e=>setCut(e.target.checked)}/>Визуальный разрез</label><label>Ось <select aria-label={'Ось разреза CAD '+slot} value={cutAxis} disabled={!cut} onChange={e=>setCutAxis(e.target.value)}><option value="x">X</option><option value="y">Y</option><option value="z">Z</option></select></label><label>Положение <input aria-label={'Положение разреза CAD '+slot} type="range" min={-100} max={100} value={cutOffset} disabled={!cut} onChange={e=>setCutOffset(Number(e.target.value))}/></label></div>{cut&&<p className="muted" data-testid="cad-cut-active">Визуальная отсечка по плоскости; не расчёт сечения или полости.</p>}
 <div className="actions"><button type="button" onClick={()=>setYaw(a=>a+.45)}>Повернуть влево</button><button type="button" onClick={()=>setYaw(a=>a-.45)}>Повернуть вправо</button><button type="button" onClick={()=>setPitch(a=>Math.min(1.35,a+.25))}>Выше</button><button type="button" onClick={()=>setPitch(a=>Math.max(-1.35,a-.25))}>Ниже</button><button type="button" onClick={()=>setZoom(a=>Math.min(2,a*1.15))}>Приблизить</button><button type="button" onClick={()=>setZoom(a=>Math.max(.5,a/1.15))}>Отдалить</button><button type="button" onClick={()=>{setYaw(.85);setPitch(.45);setZoom(1)}}>Сброс ракурса</button></div></>;
}
function ReferenceSlot({slot,download}:{slot:'A'|'B';download:(name:string,data:string,mime:string)=>void}){
 const [p,setP]=useState<CadProvenance>(initial),[step,setStep]=useState<CadFile|null>(null),[model,setModel]=useState<CadReference|null>(null),[busy,setBusy]=useState(false),[error,setError]=useState('');
 const [manifest,setManifest]=useState<CadManifest|null>(null);
 const generation=useRef(0);useEffect(()=>()=>{generation.current++;},[]);
 const ready=p.localRights&&!!p.source.trim()&&!!p.author.trim()&&!!p.license;
 const disabled=busy||!!model;
 const locked=disabled||!!manifest;
 function change<K extends keyof CadProvenance>(k:K,v:CadProvenance[K]){setP(old=>({...old,[k]:v}));setError('');}
 async function importManifest(file:File){
   const seq=++generation.current;setBusy(true);setError('');setModel(null);setStep(null);setManifest(null);setP(initial);
   try{const result=await readCadManifest(file);if(seq===generation.current){setManifest(result);setP(result.provenance);}}
   catch(e){if(seq===generation.current)setError(msg(e));}
   finally{if(seq===generation.current)setBusy(false);}
 }
 async function read(file:File,asStep:boolean){
   const seq=++generation.current;setBusy(true);setError('');setModel(null);
   if(asStep)setStep(null);
   try{
     if(asStep){const result=await inspectStep(file);if(manifest)checkManifestStep(manifest,result);if(seq===generation.current)setStep(result);}
     else{const result=await loadReference(file,p,step);if(manifest)checkManifestGeometry(manifest,result.file,result.geometry,step);if(seq===generation.current)setModel(result);}
   }catch(e){if(seq===generation.current)setError(msg(e));}
   finally{if(seq===generation.current)setBusy(false);}
 }
 function clear(){generation.current++;setModel(null);setStep(null);setManifest(null);setP(initial);setError('');setBusy(false);}
 return <section className="panel cad-slot" data-testid={'cad-slot-'+slot}><div className="sectionhead"><h2>Справочная модель {slot}</h2><span className="tag">Не точная OEM-геометрия</span></div>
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
 {manifest&&<p className="note" data-testid="cad-manifest-match">Файлы, хеши, габариты и число элементов совпали с CAD JSON. Само преобразование и права не удостоверены просмотрщиком.</p>}
 <p className="muted">{p.expectedSha.trim()?'Совпадает с введённым SHA-256.':'Хеш вычислен; эталонный хеш не задан.'} · {model.file.bytes} байт</p>
 <p>{p.source} · {p.author} · {p.license} · {accuracyLabels[p.accuracy]}</p>
 <p data-testid="cad-bounds">Габариты X × Y × Z: {model.geometry.sizeMm.map(fmt).join(' × ')} мм</p><p data-testid="cad-counts">Деталей: {model.geometry.parts.length} · вершин: {model.geometry.vertices} · треугольников: {model.geometry.triangles}</p>
 <p className="muted">Исходные координаты glTF: метры, Y вверх. Для кадрирования применяется только масштаб отображения; ориентация вала и монтаж не подтверждены. Материалы нейтральные, текстуры и движение не моделируются.</p>
 <ReferenceMesh key={model.file.sha256} model={model} slot={slot}/>
 <button type="button" onClick={()=>download('cad-reference-'+slot+'-'+model.file.sha256.slice(0,12)+'.json',JSON.stringify({...referenceMetadata(model),manifest_match:manifest?{schema:manifest.schema,byte_hashes_and_mesh_match:true,converter_declared:manifest.converter,source_class:manifest.sourceClass,source_file:manifest.sourceFile,archive_sha256_declared:manifest.archiveSha,axes_declared:manifest.axes,authenticated:false}:null},null,2),'application/json')}>Экспорт сведений CAD {slot}</button>
 </div>:<p className="muted">Выберите статический локальный GLB 2.0 с встроенным буфером; до 16 МиБ. STEP без GLB не отображается.</p>}
 </section>;
}
export function CadReferenceView({download}:{download:(name:string,data:string,mime:string)=>void}){
 return <div data-testid="cad-reference-view"><section className="panel"><h2>Локальный CAD-предпросмотр</h2><p className="notice">Отдельные справочные модели A/B не меняют расчёт, паспорта, каталог, монтаж и свободный объём. Это не CFD и не точная OEM-модель. Измеряются только габариты загруженной треугольной геометрии. Никаких внешних файлов, запросов или загрузки на сервер.</p><p className="muted">Файлы остаются у пользователя; просмотр и сведения хранятся только в открытом разделе. Экспорт JSON не содержит геометрию. При выходе из раздела предпросмотр сбрасывается. Оригинальные STEP/GLB не изменяются.</p></section><div className="two cad-pair"><ReferenceSlot slot="A" download={download}/><ReferenceSlot slot="B" download={download}/></div></div>;
}
