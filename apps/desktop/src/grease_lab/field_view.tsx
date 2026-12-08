import {useEffect,useRef,useState} from 'react';
import * as THREE from 'three';
import type {PairResult,SampleMetrics} from './bridge';

function color(v:number,top:number){
 const t=Math.max(0,Math.min(1,v/top));
 return new THREE.Color().setRGB(.12+.84*t,.19+.54*Math.sin(t*Math.PI/2),.28-.17*t);
}
export function ScaleLegend({top}:{top:number}){
 return <svg viewBox="0 0 220 12" role="img" aria-label="Общая шкала толщины" style={{width:'100%',height:12}} preserveAspectRatio="none">{Array.from({length:22},(_,i)=><rect key={i} x={i*10} y={0} width={10} height={12} fill={'#'+color(top*i/21,top).getHexString()}/>)}</svg>
}
export function FieldMap({result:r,sample:s,top}:{result:PairResult;sample:SampleMetrics;top:number}){
 const {nt,nz}=r.spec.geometry;
 return <svg viewBox={'0 0 '+nt+' '+nz} role="img" aria-label={'Развёртка слоя '+s.name} className="gl-map" preserveAspectRatio="none">
 {s.thickness_mm.map((h,i)=><rect key={i} x={i%nt} y={Math.floor(i/nt)} width={1} height={1} fill={'#'+color(h,top).getHexString()}/>)}
 </svg>
}
type RenderState={renderer:THREE.WebGLRenderer;scene:THREE.Scene;camera:THREE.OrthographicCamera;groups:THREE.Group[];geometries:THREE.BufferGeometry[];material:THREE.MeshBasicMaterial;resize:()=>void;draw:()=>void};
export function PairScene({result:r,top}:{result:PairResult;top:number}){
 const mount=useRef<HTMLDivElement>(null),state=useRef<RenderState|null>(null),drag=useRef<{x:number;y:number;yaw:number;pitch:number}|null>(null);
 const [yaw,setYaw]=useState(.6),[pitch,setPitch]=useState(.55),[zoom,setZoom]=useState(1),[cut,setCut]=useState(false),[error,setError]=useState('');
 const {R,B,nt,nz}=r.spec.geometry;
 // Both surfaces have the same normalized geometry/camera/scale. The field is
 // shown on a cylinder, not a CAD raceway or thickness-exaggerated solid.
 useEffect(()=>{
  const host=mount.current;if(!host)return;
  let renderer:THREE.WebGLRenderer|undefined,scene:THREE.Scene|undefined,obs:ResizeObserver|undefined,material:THREE.MeshBasicMaterial|undefined;
  const geometries:THREE.BufferGeometry[]=[];
  try{
   renderer=new THREE.WebGLRenderer({antialias:false,alpha:false,powerPreference:'low-power'});
   renderer.setPixelRatio(Math.min(window.devicePixelRatio,1.5));
   renderer.setClearColor(0xe9eff4);host.appendChild(renderer.domElement);
   renderer.domElement.setAttribute('aria-label','Две цилиндрические расчётные поверхности A/B');
   scene=new THREE.Scene();const camera=new THREE.OrthographicCamera(-4,4,2,-2,.1,100);camera.position.set(0,0,12);
   material=new THREE.MeshBasicMaterial({vertexColors:true,side:THREE.DoubleSide});
   const groups:THREE.Group[]=[];
   for(let sample=0;sample<2;sample++){
    const positions:number[]=[],colors:number[]=[];
    const ring=(i:number,z:number)=>[Math.cos(i*2*Math.PI/nt),B/R*(z/nz-.5),Math.sin(i*2*Math.PI/nt)];
    for(let z=0;z<nz;z++)for(let i=0;i<nt;i++){
     positions.push(...ring(i,z),...ring(i+1,z),...ring(i+1,z+1),...ring(i,z),...ring(i+1,z+1),...ring(i,z+1));
     for(let q=0;q<6;q++)colors.push(.2,.3,.4);
    }
    const geo=new THREE.BufferGeometry();geo.setAttribute('position',new THREE.Float32BufferAttribute(positions,3));geo.setAttribute('color',new THREE.Float32BufferAttribute(colors,3));geometries.push(geo);
    const group=new THREE.Group();group.position.x=0;group.add(new THREE.Mesh(geo,material));scene.add(group);groups.push(group);
   }
   // One renderer, two equally sized viewports. Each specimen is centred
   // directly beneath its own label; a common sphere bound fits any rotation.
   let width=1,height=1;
   const draw=()=>{if(!renderer||!scene)return;renderer.setScissorTest(false);renderer.clear();renderer.setScissorTest(true);
    for(let i=0;i<2;i++){const left=Math.floor(i*width/2),right=Math.floor((i+1)*width/2);
     groups[0].visible=i===0;groups[1].visible=i===1;
     renderer.setViewport(left,0,right-left,height);renderer.setScissor(left,0,right-left,height);renderer.render(scene,camera);
    }renderer.setScissorTest(false);groups.forEach(g=>g.visible=true);
   };
   const resize=()=>{if(!renderer||!scene)return;width=Math.max(2,host.clientWidth);height=Math.max(1,host.clientHeight);const aspect=(width/2)/height,bound=Math.hypot(1,B/R/2),half=1.2*bound*Math.max(1,1/aspect);
    camera.left=-half*aspect;camera.right=half*aspect;camera.top=half;camera.bottom=-half;camera.updateProjectionMatrix();renderer.setSize(width,height,false);draw()};
   state.current={renderer,scene,camera,groups,geometries,material,resize,draw};obs=new ResizeObserver(resize);obs.observe(host);resize();setError('');
  }catch(e){setError('WebGL недоступен. Развёртки и расчёт остаются доступны.');}
  return()=>{obs?.disconnect();state.current=null;geometries.forEach(g=>g.dispose());material?.dispose();renderer?.dispose();renderer?.domElement.remove();};
 },[R,B,nt,nz]);
 useEffect(()=>{
  const s=state.current;if(!s)return;
  s.groups.forEach((g,i)=>{g.rotation.set(pitch,yaw,0);const geo=s.geometries[i],colors=geo.getAttribute('color');const index:number[]=[];
   r.results[i].thickness_mm.forEach((v,j)=>{const c=color(v,top);for(let n=0;n<6;n++)colors.setXYZ(j*6+n,c.r,c.g,c.b);if(!cut||j%nt>=Math.ceil(nt/4))for(let n=0;n<6;n++)index.push(j*6+n)});
   colors.needsUpdate=true;geo.setIndex(index);
  });s.camera.zoom=zoom;s.camera.updateProjectionMatrix();s.draw();
 },[r,top,yaw,pitch,zoom,cut]);
 return <section className="gl-visual" data-testid="gl-pair-scene" data-yaw={yaw} data-cut={String(cut)} data-zoom={zoom}>
 <div className="gl-scene-labels"><b>A · {r.results[0].name}</b><b>B · {r.results[1].name}</b></div>
 <div ref={mount} className="gl-canvas" onDoubleClick={()=>setZoom(1)} onPointerDown={e=>{e.currentTarget.setPointerCapture(e.pointerId);drag.current={x:e.clientX,y:e.clientY,yaw,pitch}}} onPointerMove={e=>{const d=drag.current;if(d){setYaw(d.yaw+(e.clientX-d.x)*.012);setPitch(Math.max(-1.5,Math.min(1.5,d.pitch+(e.clientY-d.y)*.012)))}}} onPointerUp={()=>{drag.current=null}} onPointerCancel={()=>{drag.current=null}}/>
 {error&&<p className="notice">{error}</p>}
 <div className="actions"><button type="button" onClick={()=>setYaw(y=>y-.25)}>↶ Повернуть</button><button type="button" onClick={()=>setYaw(y=>y+.25)}>Повернуть ↷</button><button type="button" onClick={()=>setZoom(z=>Math.min(3,z*1.2))}>+</button><button type="button" onClick={()=>setZoom(z=>Math.max(.5,z/1.2))}>−</button><button type="button" aria-pressed={cut} onClick={()=>setCut(c=>!c)}>Разрез</button><button type="button" onClick={()=>{setYaw(.6);setPitch(.55);setZoom(1);setCut(false)}}>Сброс вида</button></div>
 <p className="muted">Одинаковая геометрия, общий поворот и масштаб. Цвет — рассчитанная толщина прикреплённого слоя. Разрез скрывает четверть поверхности только для просмотра; на расчёт не влияет.</p>
 </section>
}
