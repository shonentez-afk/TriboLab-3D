// Shared neutral reference geometry for the visible slot and batch WebGL gate.
import * as THREE from 'three';
import type {CadReference} from './cad_reference';
import type {RenderFrame} from './cad_library_audit';
import {quarterPlaneParameters} from './quarter_cut';
import type {QuarterSection} from './quarter_cut';
import {buildSectionMask,paintCount,sectionPresentation,FILL_COLOR,EMPTY_COLOR} from './fill_section.js';
import type {SectionFillRequest,SectionMask,FillSectionStats} from './fill_section.js';
const colors=[0x8198af,0x596f85,0xb7c4ce,0x718c9b,0x9ca8af,0x52667c];
export const CAD_BACKGROUND=0xe9eef4;
export type CadCamera={yaw:number;pitch:number;zoom:number;cut:boolean;cutAxis:string;cutOffset:number;quarter?:QuarterSection|null;fill?:SectionFillRequest|null};
export function createCadScene(model:Pick<CadReference,'geometry'>){
 const scene=new THREE.Scene(),group=new THREE.Group(),g=model.geometry;
 const min=new THREE.Vector3().fromArray(g.min),max=new THREE.Vector3().fromArray(g.max),center=min.clone().add(max).multiplyScalar(.5);
 const scale=1.6/Math.max(...max.clone().sub(min).toArray());
 group.scale.setScalar(scale);group.position.copy(center).multiplyScalar(-scale);scene.add(group);
 const geometries:THREE.BufferGeometry[]=[],materials:THREE.Material[]=[];
 const plane=new THREE.Plane(),quarterPlanes=[new THREE.Plane(),new THREE.Plane()];
 let mask:SectionMask|null=null,maskKey='',paintKey='';
 let fillMesh:THREE.Mesh<THREE.BufferGeometry,THREE.MeshBasicMaterial>|null=null;
 let fillStats:FillSectionStats={bearing:0,housing:0,bearingPainted:0,housingPainted:0,detail:null};
 function clearFill():FillSectionStats{if(fillMesh)fillMesh.visible=false;return {bearing:0,housing:0,bearingPainted:0,housingPainted:0,detail:null}}
 function updateFill(a:CadCamera){
  if(!a.quarter||!a.fill||a.fill.fractions.bearing===null&&a.fill.fractions.housing===null)return clearFill();
  const key=JSON.stringify([a.quarter,a.fill.d,a.fill.D,a.fill.B,a.fill.shaft]);
  if(!mask||maskKey!==key){mask=buildSectionMask(g.parts,a.quarter,a.fill);maskKey=key;paintKey='';}
  const colorsKey=JSON.stringify(a.fill.fractions);
  if(paintKey!==colorsKey){
   if(fillMesh){group.remove(fillMesh);fillMesh.geometry.dispose();fillMesh.material.dispose();fillMesh=null;}
   const verts:number[]=[],cols:number[]=[];
   fillStats={bearing:0,housing:0,bearingPainted:0,housingPainted:0,detail:sectionPresentation(mask,a.quarter,a.fill)};
   const add=(cells:SectionMask['bearing'],zone:'bearing'|'housing')=>{
    const count=paintCount(cells,a.fill!.fractions[zone]);if(count===null)return;
    fillStats[zone]=cells.length;fillStats[zone==='bearing'?'bearingPainted':'housingPainted']=count;
    cells.forEach((c,i)=>{
     const x=mask!.x,y=c.y,z=c.z,h=c.half;
     verts.push(x,y-h,z-h,x,y+h,z-h,x,y+h,z+h,x,y-h,z-h,x,y+h,z+h,x,y-h,z+h);
     const color=new THREE.Color(i<count?FILL_COLOR:EMPTY_COLOR);
     for(let k=0;k<6;k++)cols.push(color.r,color.g,color.b);
    });
   };
   add(mask.bearing,'bearing');add(mask.housing,'housing');
   if(verts.length){
    const geo=new THREE.BufferGeometry();geo.setAttribute('position',new THREE.Float32BufferAttribute(verts,3));geo.setAttribute('color',new THREE.Float32BufferAttribute(cols,3));
    const mat=new THREE.MeshBasicMaterial({vertexColors:true,side:THREE.DoubleSide,toneMapped:false});
    fillMesh=new THREE.Mesh(geo,mat);fillMesh.name='__fill_section';fillMesh.userData.fillSection=true;group.add(fillMesh);
   }
   paintKey=colorsKey;
  }
  if(fillMesh)fillMesh.visible=true;
  return fillStats;
 }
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
 function frame(a:CadCamera,aspect:number){
   camera.aspect=aspect;
   const stats=updateFill(a),focus=stats.detail?.focus;
   // Fit the visible section, not the much larger housing foot/shaft.
   // Preserve the full-envelope fit whenever no fill inspection is active.
   const target=focus?new THREE.Vector3().fromArray(focus.center).sub(center).multiplyScalar(scale):new THREE.Vector3();
   const fitRadius=focus?Math.max(radius*.30,focus.radius*scale*1.35):radius;
   const v=THREE.MathUtils.degToRad(camera.fov/2),hf=Math.atan(Math.tan(v)*camera.aspect);
   const distance=Math.max(fitRadius*1.12/Math.sin(Math.min(v,hf))/a.zoom,fitRadius*1.5);
   camera.position.set(distance*Math.sin(a.yaw)*Math.cos(a.pitch),distance*Math.sin(a.pitch),distance*Math.cos(a.yaw)*Math.cos(a.pitch)).add(target);
   plane.normal.set(a.cutAxis==='x'?1:0,a.cutAxis==='y'?1:0,a.cutAxis==='z'?1:0);
   plane.constant=a.cutOffset*scale*max.clone().sub(min).getComponent(a.cutAxis==='x'?0:a.cutAxis==='y'?1:2)/200;
   const quarter=!!a.quarter;
   if(a.quarter)quarterPlaneParameters(a.quarter,center.toArray(),scale).forEach((p,i)=>{quarterPlanes[i].normal.fromArray(p.normal);quarterPlanes[i].constant=p.constant});
   const clipping=quarter?quarterPlanes:a.cut?[plane]:[];
   for(const m of materials){
     if(m.clippingPlanes?.length!==clipping.length||m.clipIntersection!==quarter){m.clippingPlanes=clipping;m.clipIntersection=quarter;m.needsUpdate=true;}
   }
   camera.lookAt(target);camera.updateProjectionMatrix();
   return stats;
 }
 return {scene,camera,frame,dispose(){fillMesh?.geometry.dispose();fillMesh?.material.dispose();for(const g of geometries)g.dispose();for(const m of materials)m.dispose();scene.clear();}};
}
// Actual WebGL render and pixel readback, not human visual review or OEM proof.
// Use one context/target sequentially across the entire library.
export function createCadRenderProbe(){
 const width=256,height=256;
 const renderer=new THREE.WebGLRenderer({antialias:false,alpha:false});
 renderer.setPixelRatio(1);renderer.setSize(width,height,false);renderer.setClearColor(CAD_BACKGROUND);
 renderer.localClippingEnabled=true;
 const target=new THREE.WebGLRenderTarget(width,height),pixels=new Uint8Array(width*height*4),background=new Uint8Array(width*height*4);
 // Render an empty scene with the same target/camera/colour pipeline.
 // A raw clear before the first render can use a prior output colour-space
 // state, especially on the first render target of a fresh renderer.
 const empty=new THREE.Scene();
 function render(model:CadReference):RenderFrame[]{
   if(renderer.getContext().isContextLost())throw Error('Контекст WebGL потерян');
   const frame=createCadScene(model);
   try{
     const results:RenderFrame[]=[];
     renderer.setRenderTarget(target);
     for(const [yaw,pitch] of [[.85,.45],[2.1,-.35]]){
       frame.frame({yaw,pitch,zoom:1,cut:false,cutAxis:'x',cutOffset:0},1);
       renderer.render(empty,frame.camera);
       renderer.readRenderTargetPixels(target,0,0,width,height,background);
       // The baseline itself must be a uniform empty frame; fail closed if
       // the GPU is lost or readback does not represent the clear scene.
       const baselineUniform=background.every((v,i)=>v===background[i%4]);
       if(renderer.getContext().isContextLost()||!baselineUniform||renderer.info.render.triangles!==0)throw Error('WebGL: некорректный контрольный кадр без геометрии');
       renderer.render(frame.scene,frame.camera);
       renderer.readRenderTargetPixels(target,0,0,width,height,pixels);
       let count=0;
       for(let i=0;i<pixels.length;i+=4){if(Math.abs(pixels[i]-background[i])>12||Math.abs(pixels[i+1]-background[i+1])>12||Math.abs(pixels[i+2]-background[i+2])>12)count++;}
       const submitted=renderer.info.render.triangles,fraction=count/(width*height);
       if(renderer.getContext().isContextLost()||submitted<=0||fraction<.01||fraction>.95)throw Error('WebGL: пустой, некорректный или некадрированный ракурс (yaw='+yaw+', pitch='+pitch+', triangles='+submitted+', foreground='+count+'/'+(width*height)+', baseline='+Array.from(background.subarray(0,4)).join(',')+', corner='+Array.from(pixels.subarray(0,4)).join(',')+')');
       results.push({yaw,pitch,width,height,foreground_pixels:count,foreground_fraction:fraction,submitted_triangles:submitted,baseline_rgba:Array.from(background.subarray(0,4)),baseline_uniform:true});
     }
     return results;
   }finally{renderer.setRenderTarget(null);frame.dispose();}
 }
 return {render,dispose(){target.dispose();renderer.dispose();renderer.forceContextLoss();}};
}
