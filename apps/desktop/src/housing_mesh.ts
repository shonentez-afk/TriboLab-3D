/* Own G1 meshes. Coordinate mapping: semantic shaft X -> render Z, up Z -> Y.
   No mesh volume or template anchor is used as an engineering input. */
import * as THREE from 'three';
import type {Assembly,PortRoute} from './types';
const mat=(color:number,opacity=1)=>new THREE.MeshStandardMaterial({color,metalness:.28,roughness:.48,transparent:opacity<1,opacity,depthWrite:opacity>=1});
function mesh(g:THREE.Object3D,geo:THREE.BufferGeometry,m:THREE.Material,x=0,y=0,z=0){const o=new THREE.Mesh(geo,m);o.position.set(x,y,z);g.add(o);return o;}
function ring(ri:number,ro:number,w:number,cut:boolean){const s=new THREE.Shape();const start=cut?Math.PI*.2:0,end=start+Math.PI*(cut?1.52:2);s.absarc(0,0,ro,start,end,false);s.lineTo(ri*Math.cos(end),ri*Math.sin(end));s.absarc(0,0,ri,end,start,true);s.closePath();const geo=new THREE.ExtrudeGeometry(s,{depth:w,bevelEnabled:false,curveSegments:56});geo.translate(0,0,-w/2);return geo;}
function cylinder(g:THREE.Object3D,a:THREE.Vector3,b:THREE.Vector3,r:number,color:number,r2=r){const dir=b.clone().sub(a);if(dir.length()<1e-6)return;const m=mesh(g,new THREE.CylinderGeometry(r2,r,dir.length(),16),mat(color));m.position.copy(a).add(b).multiplyScalar(.5);m.quaternion.setFromUnitVectors(new THREE.Vector3(0,1,0),dir.normalize());return m;}
const v=(x:number,y:number,z:number)=>new THREE.Vector3(x,y,z);
function path(g:THREE.Object3D,points:THREE.Vector3[],color:number,confirmed:boolean,cut:boolean){
 // A transparent, depth-independent render pass follows translucent fills and
 // casing in cutaway mode. MeshBasicMaterial keeps the legend colors visible.
 // In solid view the channels remain naturally occluded.
 const paint=(m:THREE.Mesh|undefined,c:number,order:number)=>{
   if(!m)return;
   (m.material as THREE.Material).dispose();
   m.material=new THREE.MeshBasicMaterial({color:c,toneMapped:false,transparent:cut,opacity:1,depthTest:!cut,depthWrite:!cut});
   m.renderOrder=order;
 };
 const segment=(a:THREE.Vector3,b:THREE.Vector3,r:number)=>{
   paint(cylinder(g,a,b,r*1.55,0x26343e),0x26343e,100);
   paint(cylinder(g,a,b,r,color),color,101);
 };
 for(let i=1;i<points.length;i++){
   const a=points[i-1],b=points[i];
   if(confirmed)segment(a,b,.048);
   else{const n=Math.max(2,Math.ceil(a.distanceTo(b)/.19));for(let j=0;j<n;j+=2)segment(a.clone().lerp(b,j/n),a.clone().lerp(b,Math.min(1,(j+1)/n)),.042);}
 }
 const a=points[points.length-2],b=points[points.length-1],dir=b.clone().sub(a).normalize();
 paint(cylinder(g,b.clone().addScaledVector(dir,-.22),b,.12,0x26343e,.01),0x26343e,102);
 paint(cylinder(g,b.clone().addScaledVector(dir,-.19),b,.085,color,.006),color,103);
}
export function buildHousing(g:THREE.Group,a:Assembly,bore:number,w:number,cut:boolean,route:PortRoute|'unknown',automatic:boolean,sealed:boolean,fills:Record<string,number>,outerMm:number){
 const housed=a.family!=='bare'&&a.family!=='unknown',R=housed?1.32:1.04,H=Math.max(w+.76,1.3),half=H/2, shellColor=0x456473,sealColor=0x26343e;
 const casing=mat(shellColor,cut?.72:1),steel=mat(0x9ca9b9),baseMat=mat(0x435f70);
 const shaft=mesh(g,new THREE.CylinderGeometry(Math.max(.05,bore*.96),Math.max(.05,bore*.96),H+1.4,48),steel);shaft.rotation.x=Math.PI/2;
 if(housed){
  mesh(g,ring(1.02,R,H,cut),casing);
  if(a.family==='split'||a.family==='pillow'||a.family==='machine'){
   mesh(g,new THREE.BoxGeometry(3.55,.22,H+.55),baseMat,0,-1.47,0);
   for(const x of [-1.12,1.12]){mesh(g,new THREE.BoxGeometry(.61,.7,H),baseMat,x,-1.08,0);for(const z of [-half*.8,half*.8])mesh(g,new THREE.CylinderGeometry(.13,.13,.12,18),steel,x,-1.30,z);}
   if(a.family==='split'){for(const x of [-1.27,1.27]){mesh(g,new THREE.BoxGeometry(.44,.16,H+.15),baseMat,x,0,0);for(const z of [-half*.65,half*.65])mesh(g,new THREE.CylinderGeometry(.115,.115,.25,6),steel,x,.15,z);}}
   if(a.family==='machine'){for(const z of [-half*.8,-half*.4,0,half*.4,half*.8])mesh(g,ring(R,R+.11,.08,cut),mat(0x3e5969),0,0,z);}
  }else if(a.family==='flange2'||a.family==='flange4'){
   mesh(g,ring(1.04,1.64,.18,cut),baseMat,0,0,-half+.09);
   const angles=a.family==='flange2'?[0,Math.PI]:[.25*Math.PI,.75*Math.PI,1.25*Math.PI,1.75*Math.PI];for(const q of angles){const x=1.48*Math.cos(q),y=1.48*Math.sin(q);const o=mesh(g,new THREE.CylinderGeometry(.14,.14,.24,6),steel,x,y,-half);o.rotation.x=Math.PI/2;}
  }else if(a.family==='take_up'){for(const x of [-1.49,1.49])mesh(g,new THREE.BoxGeometry(.36,2.7,H+.3),baseMat,x,0,0);for(const y of [-1.25,1.25])mesh(g,new THREE.BoxGeometry(3.15,.22,H+.3),baseMat,0,y,0);}
  for(const z of [-half,half]){
   if(a.seal==='contact'||a.seal==='labyrinth'){
    const n=a.seal==='labyrinth'?3:1;for(let i=0;i<n;i++)mesh(g,ring(bore*.98,1.06,.08,cut),mat(sealColor),0,0,z+(z>0?1:-1)*i*.09);
   }
  }
  if(a.end_cover==='left'||a.end_cover==='right'){const z=a.end_cover==='left'?-half:half;mesh(g,ring(.015,1.13,.14,cut),baseMat,0,0,z);}
 }
 if(sealed)for(const z of [-w*.49,w*.49])mesh(g,ring(bore*1.04,.98,.035,cut),mat(0x343b44),0,0,z);
 // Independent symbolic sectors, never used to measure volume. The bearing
 // fill is drawn by BearingScene; these sectors lie in side/seal spaces.
 if(housed){
  const sector=(pct:number|undefined,ri:number,ro:number,width:number,z:number)=>{if(!pct||pct<=0||width<=0)return;const angle=2*Math.PI*Math.min(100,pct)/100,start=-Math.PI/2-angle/2,end=start+angle;const s=new THREE.Shape();s.absarc(0,0,ro,start,end,false);s.lineTo(ri*Math.cos(end),ri*Math.sin(end));s.absarc(0,0,ri,end,start,true);s.closePath();const geo=new THREE.ExtrudeGeometry(s,{depth:width,bevelEnabled:false,curveSegments:40});geo.translate(0,0,-width/2);mesh(g,geo,mat(0xd99425,.52),0,0,z);};
  const sideWidth=Math.max(.08,(H-w)/2-.08);sector(fills.housing_left,bore+.025,1.015,sideWidth,-(H+w)/4);sector(fills.housing_right,bore+.025,1.015,sideWidth,(H+w)/4);sector(fills.seal_left,bore+.025,1.045,.055,-half);sector(fills.seal_right,bore+.025,1.045,.055,half);
 }
 const ends:Record<PortRoute,{p:THREE.Vector3;axis:THREE.Vector3;target:THREE.Vector3;way?:THREE.Vector3}>={
  side_left:{p:v(0,R,-half*.71),axis:v(0,1,0),target:v(0,.68,-w*.58)},
  side_right:{p:v(0,R,half*.71),axis:v(0,1,0),target:v(0,.68,w*.58)},
  ring:{p:v(0,R,0),axis:v(0,1,0),target:v(0,.91,0)},
  seal_left:{p:v(.68,R*.86,-half),axis:v(.45,.89,0),target:v(.62,.42,-half)},
  seal_right:{p:v(.68,R*.86,half),axis:v(.45,.89,0),target:v(.62,.42,half)},
  escape:{p:v(.66,-R*.8,half*.7),axis:v(.45,-.89,0),target:v(.45,-.69,half*.6)}
 };
 // A removed bearing has no housing-mounted nipple; show external symbolic direction only.
 if(!housed){if(route!=='unknown'){const e=ends[route];path(g,[e.p.clone().add(v(0,.45,0)),e.target],0xffe24b,false,cut);}return;}
 for(const r of Object.keys(ends) as PortRoute[]){const anchor=ends[r],p=a.ports[r],state=p?.reference?.trim()?p.state:'unknown';if(state==='not_present'||state==='unknown'&&r!==route)continue;
  // Known coordinates are local to the bearing centre. Display them only when
  // a complete sourced position+axis exists; otherwise use a schematic anchor.
  const sourcePose=state!=='unknown'&&!!p?.reference.trim()&&p.position_mm?.length===3&&p.axis?.length===3;
  const e=sourcePose?{...anchor,p:v(p!.position_mm![1],p!.position_mm![2],p!.position_mm![0]).multiplyScalar(2/outerMm),axis:v(p!.axis![1],p!.axis![2],p!.axis![0]).normalize()}:anchor;
  const end=e.p.clone().addScaledVector(e.axis,state==='plugged'||state==='prepared'?.08:.18);const color=state==='installed'?0x148b83:state==='plugged'?0x8c4b35:state==='prepared'?0x76838c:0x9c8b73;
  cylinder(g,e.p,end,.075,color,.063);cylinder(g,end,end.clone().addScaledVector(e.axis,.08),.09,color,.045);
  if(r===route&&state!=='plugged'&&state!=='prepared'){
   const p2=e.p.clone().lerp(e.target,.55);p2.x=.06;path(g,[end,p2,e.target],0xffe24b,false,cut);
   if(automatic){const pump=v(-1.75,1.75,0);mesh(g,new THREE.BoxGeometry(.48,.6,.48),mat(0x295970),pump.x,pump.y,pump.z);path(g,[pump,v(-1.75,2.1,0),v(e.p.x,2.1,e.p.z),end],0x1b8cbd,false,cut);}
  }
  if(r==='escape'&&state==='installed')path(g,[e.target,e.p,end.clone().addScaledVector(e.axis,.3)],0xf2864a,false,cut);
 }
}
