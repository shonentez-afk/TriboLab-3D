// New G1 generators for the calculator only. Nothing here is an OEM drawing,
 // a measured cavity, a flow mesh or a source of numerical bearing data.
import * as THREE from 'three';
export const previewFamilies:Record<string,string>={ball:'Радиальный шариковый',angular:'Радиально-упорный шариковый',self_aligning:'Самоустанавливающийся шариковый',cylindrical:'Цилиндрический роликовый',spherical:'Сферический роликовый',tapered:'Конический роликовый',needle:'Игольчатый',thrust:'Упорный (шариковая схема)',insert:'Вставной шариковый'};
export type PreviewDimensions={bore_mm:number;outer_mm:number;width_mm:number};
export function validPreview(d:unknown,D:unknown,B:unknown,family:string):boolean{
 if(typeof d!=='number'||typeof D!=='number'||typeof B!=='number'||![d,D,B].every(Number.isFinite)||!Object.hasOwn(previewFamilies,family))return false;
 return d>0&&D>d&&B>0&&D<=6000&&d<=5000&&B<=3000&&(D-d)/D>=.02&&B/D>=.02&&B/D<=1.5;
}
function ring(ri:number,ro:number,w:number,cut:boolean,start=.16*Math.PI){
 const angle=cut?1.52*Math.PI:2*Math.PI;
 const sh=new THREE.Shape();sh.absarc(0,0,ro,start,start+angle,false);sh.lineTo(ri*Math.cos(start+angle),ri*Math.sin(start+angle));sh.absarc(0,0,ri,start+angle,start,true);sh.closePath();
 const g=new THREE.ExtrudeGeometry(sh,{depth:w,bevelEnabled:false,curveSegments:56});g.translate(0,0,-w/2);return g;
}
export function geometryLayout(dim:PreviewDimensions,family:string){
 if(!validPreview(dim.bore_mm,dim.outer_mm,dim.width_mm,family))throw Error('Размеры вне диапазона G1');
 const bore=dim.bore_mm/dim.outer_mm,w=2*dim.width_mm/dim.outer_mm,gap=1-bore,rm=(1+bore)/2;
 const rows=family==='spherical'||family==='self_aligning'?2:1,ball=['ball','angular','self_aligning','thrust','insert'].includes(family);
 const rad=Math.min(gap*(family==='needle'?.13:.245),w*(rows===2?.18:.27));
 const count=Math.max(4,Math.min(64,Math.floor(Math.PI/Math.asin(Math.min(.95,rad*1.35/rm)))));
 return {bore,w,gap,rm,rows,ball,rad,count};
}
export function buildParametricBearing(model:THREE.Group,inner:THREE.Group,rolling:THREE.Group,dim:PreviewDimensions,family:string,cut:boolean,outer:boolean,cage:boolean){
 const {bore,w,gap,rm,rows,ball,rad,count}=geometryLayout(dim,family);
 const add=(parent:THREE.Group,g:THREE.BufferGeometry,color:number,z=0)=>{const m=new THREE.Mesh(g,new THREE.MeshStandardMaterial({color,metalness:.64,roughness:.29}));m.position.z=z;parent.add(m);return m;};
 const t=gap*.18,thrust=family==='thrust';
 if(thrust){
  add(inner,ring(bore,1,w*.20,false),0x9ca9b9,-w*.40);
  if(outer)add(model,ring(bore,1,w*.20,cut),0x62758c,w*.40);
 }else{
  add(inner,ring(bore,bore+t,w,false),0x9ca9b9);
  if(outer)add(model,ring(1-t,1,w,cut),0x62758c);
  if(family==='cylindrical'||family==='tapered'||family==='angular'){
   add(inner,ring(bore+t,bore+t+gap*.07,w*.13,false),0x9ca9b9,-w*.435);
   if(outer&&family!=='tapered')add(model,ring(1-t-gap*.07,1-t,w*.13,cut),0x62758c,w*.435);
  }
 }
 for(let row=0;row<rows;row++){
  const z=rows===2?(row?1:-1)*w*.245:0,len=Math.min(w*(rows===2?.37:.69),family==='needle'?rad*10:rad*4.8);
  for(let i=0;i<count;i++){
   const angle=i*2*Math.PI/count+row*Math.PI/count;
   let geo:THREE.BufferGeometry;
   if(ball)geo=new THREE.SphereGeometry(rad,20,14);
   else if(family==='cylindrical'||family==='needle')geo=new THREE.CylinderGeometry(rad,rad,len,20);
   else if(family==='tapered')geo=new THREE.CylinderGeometry(rad*.70,rad,len,22);
   else{const prof=Array.from({length:15},(_,j)=>new THREE.Vector2(rad*(.68+.32*Math.sin(Math.PI*j/14)),len*(j/14-.5)));geo=new THREE.LatheGeometry(prof,24);}
   const m=add(rolling,geo,0xc9d2dc,z);
   m.position.x=rm*Math.cos(angle);m.position.y=rm*Math.sin(angle);
   if(!ball){const tilt=family==='tapered'?.19:family==='spherical'?(row?-.22:.22):0;m.quaternion.setFromUnitVectors(new THREE.Vector3(0,1,0),new THREE.Vector3(tilt*Math.cos(angle),tilt*Math.sin(angle),1).normalize());}
  }
  if(cage){const half=ball?rad*.80:len*.44,rail=Math.min(w*.045,rad*.28);
   for(const sign of [-1,1])add(rolling,ring(rm-rad*.83,rm+rad*.83,rail,cut),0xb48a49,z+sign*half);
  }
 }
 return {rows,count,ball};
}
