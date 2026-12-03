import {useEffect,useRef,useState} from 'react';
import * as THREE from 'three';
import type {StandInput,Assembly,PortRoute} from './types';
import {buildHousing} from './housing_mesh';
import {buildParametricBearing} from './quick_geometry';
import {readRenderer,summarizeIntervals} from './render_diagnostics';
import type {RenderDiagnostics} from './render_diagnostics';
export type CameraState={yaw:number;pitch:number;zoom:number};
type Props={input:StandInput|Pick<StandInput,'bore_mm'|'outer_mm'|'width_mm'|'rpm'>;parametric?:boolean;showCage?:boolean;fill:number|null;cut:boolean;outer:boolean;playing:boolean;camera:CameraState;onCamera:(s:CameraState)=>void;label:string;assembly?:Assembly;route?:PortRoute|'unknown';family?:string;automatic?:boolean;sealed?:boolean;zoneFills?:Record<string,number>;diagnosticDownload?:(name:string,data:string,mime:string)=>void};
function annulus(r1:number,r2:number,width:number,angle:number,start:number){
  const shape=new THREE.Shape();shape.absarc(0,0,r2,start,start+angle,false);shape.lineTo(r1*Math.cos(start+angle),r1*Math.sin(start+angle));shape.absarc(0,0,r1,start+angle,start,true);shape.closePath();
  const geo=new THREE.ExtrudeGeometry(shape,{depth:width,bevelEnabled:false,curveSegments:56});geo.translate(0,0,-width/2);return geo;
}
function release(group:THREE.Object3D){group.traverse(o=>{if(o instanceof THREE.Mesh){o.geometry.dispose();const ms=Array.isArray(o.material)?o.material:[o.material];for(const m of ms)m.dispose();}});group.clear();}
export function BearingScene(p:Props){
  const host=useRef<HTMLDivElement>(null),latest=useRef(p),refs=useRef<{scene:THREE.Scene;model:THREE.Group;shaft:THREE.Group;rollers:THREE.Group;outer:THREE.Mesh;renderer:THREE.WebGLRenderer;bounds:THREE.Sphere;box:THREE.Box3}|null>(null);latest.current=p;
  const [unavailable,setUnavailable]=useState(false),[diag,setDiag]=useState<RenderDiagnostics|null>(null);const dirty=useRef(true);
  useEffect(()=>{
    const el=host.current!;let renderer:THREE.WebGLRenderer;try{renderer=new THREE.WebGLRenderer({antialias:true,alpha:false});}catch{setUnavailable(true);return;}
    renderer.setPixelRatio(Math.min(window.devicePixelRatio,1.5));renderer.setClearColor(0xe9eef4);renderer.domElement.setAttribute('aria-label',p.label);el.appendChild(renderer.domElement);
    const gl=renderer.getContext();const observe=!!latest.current.diagnosticDownload;
    if(observe){try{setDiag(readRenderer(gl,p.label));}catch{setDiag(null);}}
    const lost=()=>{if(observe)setDiag(old=>old?{...old,context_lost:true,sample:null}:null)};
    const restored=()=>{if(observe){try{setDiag({...readRenderer(gl,p.label),viewport_css:{width:el.clientWidth,height:el.clientHeight},pixel_ratio:renderer.getPixelRatio()});}catch{setDiag(null);}}};
    renderer.domElement.addEventListener('webglcontextlost',lost);renderer.domElement.addEventListener('webglcontextrestored',restored);
    const scene=new THREE.Scene(),model=new THREE.Group(),shaft=new THREE.Group(),rollers=new THREE.Group();scene.add(model);model.add(shaft,rollers);
    const placeholder=new THREE.Mesh(new THREE.BufferGeometry(),new THREE.MeshStandardMaterial());model.add(placeholder);refs.current={scene,model,shaft,rollers,outer:placeholder,renderer,bounds:new THREE.Sphere(new THREE.Vector3(),1),box:new THREE.Box3()};
    const cam=new THREE.PerspectiveCamera(36,1,.1,100);scene.add(new THREE.HemisphereLight(0xffffff,0x596a84,2.1));const l=new THREE.DirectionalLight(0xfff8ea,2.8);l.position.set(3,5,6);scene.add(l);const back=new THREE.DirectionalLight(0xb9d9ff,1.5);back.position.set(-4,-2,3);scene.add(back);
    const resize=()=>{const w=Math.max(1,el.clientWidth),h=Math.max(1,el.clientHeight);renderer.setSize(w,h,false);cam.aspect=w/h;dirty.current=true;el.dataset.renderWidth=String(w);el.dataset.renderHeight=String(h);cam.updateProjectionMatrix();if(observe)setDiag(old=>old?{...old,canvas_px:{width:gl.drawingBufferWidth,height:gl.drawingBufferHeight},viewport_css:{width:w,height:h},pixel_ratio:renderer.getPixelRatio(),sample:null}:null);};const ro=new ResizeObserver(resize);ro.observe(el);resize();
    let last=0,frame=0,lastCamera='',lastRendered=0,sampleElapsed=0,sampleWidth=0,sampleHeight=0,intervals:number[]=[];
    const tick=(now:number)=>{const a=latest.current;
      if(observe&&(!a.playing||document.hidden||gl.isContextLost()||sampleWidth!==gl.drawingBufferWidth||sampleHeight!==gl.drawingBufferHeight)){lastRendered=0;sampleElapsed=0;intervals=[];sampleWidth=gl.drawingBufferWidth;sampleHeight=gl.drawingBufferHeight;}
const dt=Math.min(.05,Math.max(0,(now-last)/1000));last=now;const key=[a.camera.yaw,a.camera.pitch,a.camera.zoom].join(':');if(!dirty.current&&!a.playing&&key===lastCamera){frame=requestAnimationFrame(tick);return;}dirty.current=false;lastCamera=key;if(a.playing){const speed=Math.min(a.input.rpm/60,3)*Math.PI*2;shaft.rotation.z+=dt*speed;rollers.rotation.z+=dt*speed*.38;}const c=a.camera,bounds=refs.current!.bounds;
      // Exact conservative perspective fit of all eight bounding-box corners
      // along the chosen view, with margin. The sphere fit was overconservative.
      const box=refs.current!.box,dir=new THREE.Vector3(Math.sin(c.yaw)*Math.cos(c.pitch),Math.sin(c.pitch),Math.cos(c.yaw)*Math.cos(c.pitch));
      const right=new THREE.Vector3(0,1,0).cross(dir).normalize(),up=dir.clone().cross(right).normalize();
      const tv=Math.tan(THREE.MathUtils.degToRad(cam.fov/2)),th=tv*cam.aspect,margin=.88;
      let distance=.2;
      if(!box.isEmpty())for(const x of [box.min.x,box.max.x])for(const y of [box.min.y,box.max.y])for(const z of [box.min.z,box.max.z]){
        const v=new THREE.Vector3(x,y,z).sub(bounds.center);
        distance=Math.max(distance,v.dot(dir)+Math.max(Math.abs(v.dot(right))/(margin*th),Math.abs(v.dot(up))/(margin*tv))+.015);
      }
      distance=Math.max(distance,.2)*(c.zoom/4.7);
      cam.position.copy(bounds.center).addScaledVector(dir,distance);cam.lookAt(bounds.center);cam.near=Math.max(.001,distance/1000);cam.far=Math.max(100,distance+bounds.radius*4);cam.updateProjectionMatrix();cam.updateMatrixWorld();
      let fits=!box.isEmpty(),minX=1,maxX=-1,minY=1,maxY=-1;
      if(fits)for(const x of [box.min.x,box.max.x])for(const y of [box.min.y,box.max.y])for(const z of [box.min.z,box.max.z]){
        const v=new THREE.Vector3(x,y,z).project(cam);minX=Math.min(minX,v.x);maxX=Math.max(maxX,v.x);minY=Math.min(minY,v.y);maxY=Math.max(maxY,v.y);if(Math.abs(v.x)>1||Math.abs(v.y)>1||Math.abs(v.z)>1)fits=false;
      }
      el.dataset.autoFit=String(fits);el.dataset.projectedOccupancy=String(Math.max(maxX-minX,maxY-minY)/2);renderer.render(scene,cam);
      if(observe&&a.playing&&!document.hidden&&!gl.isContextLost()){
        if(lastRendered>0&&now>lastRendered){intervals.push(now-lastRendered);sampleElapsed+=now-lastRendered;}
        lastRendered=now;
        if(sampleElapsed>=3000){const sample=summarizeIntervals(intervals);if(sample)setDiag(old=>old?{...old,sample,canvas_px:{width:gl.drawingBufferWidth,height:gl.drawingBufferHeight}}:null);sampleElapsed=0;intervals=[];}
      }
      frame=requestAnimationFrame(tick);};frame=requestAnimationFrame(tick);
    let drag=false,x=0,y=0;const down=(e:PointerEvent)=>{drag=true;x=e.clientX;y=e.clientY;renderer.domElement.setPointerCapture(e.pointerId);};const move=(e:PointerEvent)=>{if(!drag)return;const c=latest.current.camera;latest.current.onCamera({...c,yaw:c.yaw+(e.clientX-x)*.008,pitch:Math.max(-1.25,Math.min(1.25,c.pitch+(e.clientY-y)*.008))});x=e.clientX;y=e.clientY;};const up=()=>{drag=false;};const wheel=(e:WheelEvent)=>{e.preventDefault();const c=latest.current.camera;latest.current.onCamera({...c,zoom:Math.max(3,Math.min(9,c.zoom+e.deltaY*.004))});};const canvas=renderer.domElement;canvas.addEventListener('pointerdown',down);canvas.addEventListener('pointermove',move);canvas.addEventListener('pointerup',up);canvas.addEventListener('pointercancel',up);canvas.addEventListener('wheel',wheel,{passive:false});
    return()=>{cancelAnimationFrame(frame);ro.disconnect();renderer.domElement.removeEventListener('webglcontextlost',lost);renderer.domElement.removeEventListener('webglcontextrestored',restored);release(scene);renderer.dispose();renderer.forceContextLoss();canvas.remove();refs.current=null;};
  },[]);
  useEffect(()=>{const r=refs.current;if(!r)return;release(r.shaft);release(r.rollers);for(const o of [...r.model.children])if(o!==r.shaft&&o!==r.rollers){release(o);r.model.remove(o);}
    const D=p.input.outer_mm,d=p.input.bore_mm,B=p.input.width_mm;const radius=1,bore=d/D,width=Math.min(3,2*B/D),gap=radius-bore,t=gap*.20,rollerRadius=gap*.22,rm=(radius+bore)/2;
    if(p.parametric){buildParametricBearing(r.model,r.shaft,r.rollers,p.input,p.family!,p.cut,p.outer,p.showCage!==false);}else{
    const metal=(c:number)=>new THREE.MeshStandardMaterial({color:c,metalness:.65,roughness:.27});const add=(parent:THREE.Group,geo:THREE.BufferGeometry,mat:THREE.Material)=>{const mesh=new THREE.Mesh(geo,mat);parent.add(mesh);return mesh;};
    add(r.shaft,annulus(bore,bore+t,width,Math.PI*2,0),metal(0x9ca9b9));if(p.outer)add(r.model,annulus(radius-t,radius,width,p.cut?Math.PI*1.52:Math.PI*2,p.cut?Math.PI*.14:0),metal(0x62758c));
    const family=p.family||'spherical',rows=family==='spherical'||family==='self_aligning'?2:1,balls=['ball','angular','self_aligning','thrust'].includes(family);
    for(let row=0;row<rows;row++)for(let i=0;i<15;i++){const a=i*2*Math.PI/15+row*.1;const len=width*(rows===2?.39:.76);const profile=[];for(let j=0;j<=12;j++){const v=j/12;profile.push(new THREE.Vector2(rollerRadius*(.77+.23*Math.sin(Math.PI*v)),(v-.5)*len));}const m=add(r.rollers,balls?new THREE.SphereGeometry(Math.min(rollerRadius,width*.28),18,12):new THREE.LatheGeometry(profile,20),metal(0xc9d2dc));m.position.set(rm*Math.cos(a),rm*Math.sin(a),rows===2?(row?1:-1)*width*.24:0);m.quaternion.setFromUnitVectors(new THREE.Vector3(0,1,0),new THREE.Vector3((row?1:-1)*Math.cos(a)*.24,(row?1:-1)*Math.sin(a)*.24,1).normalize());}
    }
    if(p.assembly){const housing=new THREE.Group();r.model.add(housing);buildHousing(housing,p.assembly,bore,width,p.cut,p.route??'unknown',p.automatic??false,p.sealed??false,p.zoneFills??{},D);}
    if(p.fill!==null&&p.fill>0){const f=Math.min(1,p.fill/100);const angle=Math.max(.02,Math.PI*2*f);r.model.add(new THREE.Mesh(annulus(bore+t*.97,radius-t*.97,width*.92,angle,-Math.PI/2-angle/2),new THREE.MeshStandardMaterial({color:0xc98626,roughness:.64,transparent:true,opacity:.46,depthWrite:false,side:THREE.DoubleSide})));}
    r.model.updateMatrixWorld(true);
    dirty.current=true;
    r.box.setFromObject(r.model);
    if(!r.box.isEmpty())r.box.getBoundingSphere(r.bounds);
  },[p.input.bore_mm,p.input.outer_mm,p.input.width_mm,p.fill,p.cut,p.outer,p.assembly,p.route,p.family,p.automatic,p.sealed,p.zoneFills,p.parametric,p.showCage]);
  return <><div className="scene" ref={host} data-testid="scene">{unavailable&&<div className="note">WebGL2 недоступен. Численные результаты сохранены.</div>}</div>{p.diagnosticDownload&&<details className="render-diagnostics note" data-testid="scene-diagnostics"><summary>Диагностика 3D · {unavailable?'WebGL2 недоступен':diag?.context??'не получена'}</summary>{diag?<><p><b>Рендерер:</b> {diag.unmasked_renderer||diag.renderer}</p><p className="muted">{diag.unmasked_vendor||diag.vendor} · {diag.version} · {diag.canvas_px.width}×{diag.canvas_px.height} px · DPR {diag.pixel_ratio}</p>{diag.software_hint&&<p className="notice">Обнаружен признак программного рендерера. Не засчитывать аппаратную приёмку.</p>}{diag.context_lost&&<p className="notice">WebGL-контекст потерян.</p>}<p data-testid="render-sample">{diag.sample?'Последний завершённый замер: '+diag.sample.fps+' кадр/с · p95 '+diag.sample.p95_ms+' мс · '+diag.sample.interval_count+' интервалов':'Запустите вращение минимум на 3 секунды для замера.'}</p><p className="muted">Интервалы кадров при видимом вращении, включая нагрузку интерфейса и оба стенда. Не GPU benchmark и не CFD. Название GPU само по себе не подтверждает аппаратное ускорение.</p><button onClick={()=>p.diagnosticDownload?.('tribolab-render-'+p.label+'.json',JSON.stringify(diag,null,2),'application/json')}>Экспорт диагностики 3D JSON</button></>:<p>Нет доступного отчёта контекста; зафиксируйте скриншот и причину.</p>}</details>}</>;
}
