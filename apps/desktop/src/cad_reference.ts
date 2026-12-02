// Deliberately bounded, local geometry-only GLB 2.0 subset. No URI loader,
// dynamic code, compression decoder, texture decoding, animation, or STEP B-rep kernel.
import * as THREE from 'three';
export const MAX_CAD_BYTES=16*1024*1024;
const MAX_VERTICES=500000,MAX_TRIANGLES=500000,MAX_PARTS=128,MAX_NODES=256;
export type CadPart={name:string;positions:Float32Array;indices:Uint32Array|null;matrix:number[]};
export type CadGeometry={parts:CadPart[];vertices:number;triangles:number;min:number[];max:number[];sizeMm:number[]};
export type CadFile={name:string;bytes:number;sha256:string};
export type CadProvenance={source:string;author:string;license:string;accuracy:string;expectedSha:string;localRights:boolean};
export type CadReference={file:CadFile;geometry:CadGeometry;provenance:CadProvenance;step:CadFile|null};
function fail(message:string):never{throw Error(message);}
function check(ok:unknown,message:string):asserts ok{if(!ok)fail(message);}
function object(v:unknown){check(v!==null&&typeof v==='object'&&!Array.isArray(v),'Некорректная структура GLB');return v as Record<string,unknown>;}
function list(v:unknown,max:number,what:string){check(Array.isArray(v)&&v.length<=max,'Недопустимый список: '+what);return v as unknown[];}
function integer(v:unknown,min:number,max:number,what:string){check(typeof v==='number'&&Number.isSafeInteger(v)&&v>=min&&v<=max,'Недопустимое значение: '+what);return v;}
function vector(v:unknown,n:number,what:string){check(Array.isArray(v)&&v.length===n&&v.every(x=>typeof x==='number'&&Number.isFinite(x)),'Некорректный '+what);return v as number[];}
function item(rows:unknown[],id:unknown,what:string){return object(rows[integer(id,0,rows.length-1,what)]);}
function optional(v:unknown,max:number,what:string){return v===undefined?[]:list(v,max,what);}
function noResources(v:unknown,depth=0){
 check(depth<=48,'Слишком глубокая структура GLB');
 if(!v||typeof v!=='object')return;
 if(Array.isArray(v)){for(const x of v)noResources(x,depth+1);return;}
 for(const [k,x] of Object.entries(v)){
   check(!['uri','extensions','__proto__','prototype','constructor'].includes(k),'Внешний ресурс, расширение или неподдерживаемый ключ: '+k);
   noResources(x,depth+1);
 }
}
export async function fileEvidence(file:File,data:ArrayBuffer):Promise<CadFile>{
 check(data.byteLength===file.size&&file.size>0&&file.size<=MAX_CAD_BYTES,'Размер файла должен быть от 1 байта до 16 МиБ');
 check(!!globalThis.crypto?.subtle,'SHA-256 недоступен в этом окружении');
 const hash=new Uint8Array(await crypto.subtle.digest('SHA-256',data));
 return {name:file.name,bytes:file.size,sha256:[...hash].map(x=>x.toString(16).padStart(2,'0')).join('')};
}
// This verifies only a bounded STEP exchange-file signature and file bytes.
// It does not parse solids, tessellate, or assert correspondence to a GLB.
export async function inspectStep(file:File):Promise<CadFile>{
 check(/\.(step|stp)$/i.test(file.name)&&file.size<=MAX_CAD_BYTES,'Выберите локальный STEP до 16 МиБ');
 const data=await file.arrayBuffer();
 const text=new TextDecoder('utf-8').decode(data);
 check(text.trimStart().startsWith('ISO-10303-21;')&&text.trimEnd().endsWith('END-ISO-10303-21;'),'Не подтверждён формат обмена STEP');
 return fileEvidence(file,data);
}
export function parseReferenceGlb(data:ArrayBuffer):CadGeometry{
 check(data.byteLength>=28&&data.byteLength<=MAX_CAD_BYTES,'Недопустимый размер GLB');
 const dv=new DataView(data);
 check(dv.getUint32(0,true)===0x46546c67&&dv.getUint32(4,true)===2&&dv.getUint32(8,true)===data.byteLength,'Нужен корректный бинарный glTF 2.0');
 const jlen=dv.getUint32(12,true),binHeader=20+jlen;
 check(jlen>0&&jlen<=512*1024&&jlen%4===0&&binHeader+8<=data.byteLength&&dv.getUint32(16,true)===0x4e4f534a,'Некорректный JSON chunk GLB');
 const blen=dv.getUint32(binHeader,true),bin=binHeader+8;
 check(blen>0&&blen%4===0&&dv.getUint32(binHeader+4,true)===0x004e4942&&bin+blen===data.byteLength,'Нужен один встроенный BIN chunk GLB');
 const doc=object(JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(new Uint8Array(data,20,jlen))));
 noResources(doc);
 const asset=object(doc.asset);
 check(asset.version==='2.0'&&(asset.minVersion===undefined||asset.minVersion==='2.0'),'Версия glTF не поддерживается');
 for(const k of ['extensionsUsed','extensionsRequired','skins','animations','cameras'])check(optional(doc[k],256,k).length===0,'Поддерживается только статическая геометрия без '+k);
 const buffers=list(doc.buffers,1,'buffers');
 check(buffers.length===1,'Нужен один встроенный буфер');
 const buffer=object(buffers[0]),bytes=integer(buffer.byteLength,1,blen,'buffer.byteLength');
 check(blen-bytes<=3,'Некорректная длина BIN');
 const views=list(doc.bufferViews,512,'bufferViews'),accessors=list(doc.accessors,512,'accessors'),meshes=list(doc.meshes,MAX_PARTS,'meshes'),nodes=list(doc.nodes,MAX_NODES,'nodes'),scenes=list(doc.scenes,32,'scenes');
 // Original handoff GLBs contain embedded PNGs. Validate their bounded
 // buffer views but NEVER decode or upload images to the GPU.
 const images=optional(doc.images,128,'images'),textures=optional(doc.textures,128,'textures'),samplers=optional(doc.samplers,128,'samplers');
 for(const raw of images){
   const image=object(raw);check(image.mimeType==='image/png'||image.mimeType==='image/jpeg','Неподдерживаемый тип встроенного изображения');
   const v=item(views,image.bufferView,'image.bufferView');
   const off=integer(v.byteOffset??0,0,bytes,'image.byteOffset'),length=integer(v.byteLength,1,bytes,'image.byteLength');
   check(v.buffer===0&&v.byteStride===undefined&&off+length<=bytes,'Встроенное изображение за границами BIN');
 }
 for(const raw of textures){const t=object(raw);item(images,t.source,'texture.source');if(t.sampler!==undefined)item(samplers,t.sampler,'texture.sampler');}
 const scene=item(scenes,doc.scene??0,'scene');
 const roots=list(scene.nodes,MAX_NODES,'scene.nodes');
 check(roots.length>0,'В выбранной сцене нет деталей');
 function accessor(id:unknown,components:number,types:number[],kind:string){
   const a=item(accessors,id,'accessor');
   check(a.sparse===undefined&&a.normalized!==true&&a.type===(components===3?'VEC3':'SCALAR'),'Неподдерживаемый accessor: '+kind);
   const ct=integer(a.componentType,5121,5126,kind);
   check(types.includes(ct),'Неподдерживаемый компонент: '+kind);
   const count=integer(a.count,1,kind==='POSITION'?MAX_VERTICES:MAX_TRIANGLES*3,kind+' count');
   const v=item(views,a.bufferView,'bufferView');check(v.buffer===0,'Буфер не встроен');
   const offset=integer(v.byteOffset??0,0,bytes,'bufferView.byteOffset'),length=integer(v.byteLength,1,bytes,'bufferView.byteLength');
   check(offset+length<=bytes,'bufferView выходит за BIN');
   const elem=ct===5121?1:ct===5123?2:4,packed=components*elem;
   const start=integer(a.byteOffset??0,0,length,'accessor.byteOffset'),stride=integer(v.byteStride??packed,packed,252,'byteStride');
   check((offset+start)%elem===0&&stride%elem===0&&start+(count-1)*stride+packed<=length,'Accessor выходит за границы буфера');
   check(kind==='POSITION'||v.byteStride===undefined,'Индексы должны быть плотно упакованы');
   return {count,ct,stride,start:bin+offset+start,elem};
 }
 const parts:CadPart[]=[],visited=new Set<number>(),active=new Set<number>();
 const bounds=new THREE.Box3(),point=new THREE.Vector3();let vertices=0,triangles=0;
 function visit(raw:unknown,parent:THREE.Matrix4,depth:number){
   const id=integer(raw,0,nodes.length-1,'node');
   check(depth<=32&&!active.has(id)&&!visited.has(id),'Циклическая или повторная ссылка узла');
   active.add(id);visited.add(id);
   const n=object(nodes[id]);
   check(n.skin===undefined&&n.weights===undefined&&n.camera===undefined,'Поддерживается только статическая геометрия');
   let local:THREE.Matrix4;
   if(n.matrix!==undefined){
     check(n.translation===undefined&&n.rotation===undefined&&n.scale===undefined,'matrix и TRS нельзя смешивать');
     const m=vector(n.matrix,16,'matrix');check(m[3]===0&&m[7]===0&&m[11]===0&&m[15]===1,'Нужна аффинная матрица');
     local=new THREE.Matrix4().fromArray(m);
   }else{
     const t=vector(n.translation??[0,0,0],3,'translation'),q=vector(n.rotation??[0,0,0,1],4,'rotation'),s=vector(n.scale??[1,1,1],3,'scale');
     check(Math.abs(Math.hypot(...q)-1)<1e-4&&s.every(x=>x!==0),'Некорректный поворот или масштаб');
     local=new THREE.Matrix4().compose(new THREE.Vector3().fromArray(t),new THREE.Quaternion().fromArray(q),new THREE.Vector3().fromArray(s));
   }
   const world=parent.clone().multiply(local),det=world.determinant();
   check(world.elements.every(Number.isFinite)&&Number.isFinite(det)&&det!==0,'Некорректная трансформация');
   if(n.mesh!==undefined){
     const m=item(meshes,n.mesh,'mesh');check(m.weights===undefined,'Morph targets не поддерживаются');
     const prims=list(m.primitives,MAX_PARTS,'primitives');check(prims.length>0,'Пустой mesh');
     for(const pRaw of prims){
       const p=object(pRaw);check((p.mode??4)===4&&p.targets===undefined,'Поддерживаются только треугольники без morph targets');
       check(parts.length<MAX_PARTS,'Слишком много деталей');
       const attrs=object(p.attributes),pos=accessor(attrs.POSITION,3,[5126],'POSITION');
       const index=p.indices===undefined?null:accessor(p.indices,1,[5121,5123,5125],'indices');
       const count=index?.count??pos.count;check(count%3===0,'Неполный треугольник');
       vertices+=pos.count;triangles+=count/3;
       check(vertices<=MAX_VERTICES&&triangles<=MAX_TRIANGLES,'Превышен лимит вершин/треугольников');
       const positions=new Float32Array(pos.count*3);
       for(let i=0;i<pos.count;i++){
         const off=pos.start+i*pos.stride;
         for(let j=0;j<3;j++){const v=dv.getFloat32(off+j*4,true);check(Number.isFinite(v)&&Math.abs(v)<=1000,'Координата вне диапазона');positions[i*3+j]=v;}
         point.fromArray(positions,i*3).applyMatrix4(world);
         check(point.toArray().every(v=>Number.isFinite(v)&&Math.abs(v)<=1000),'Трансформированная координата вне диапазона');bounds.expandByPoint(point);
       }
       let indices:Uint32Array|null=null;
       if(index){
         indices=new Uint32Array(index.count);
         for(let i=0;i<index.count;i++){
           const off=index.start+i*index.stride,v=index.ct===5121?dv.getUint8(off):index.ct===5123?dv.getUint16(off,true):dv.getUint32(off,true);
           check(v<pos.count,'Индекс за пределами POSITION');indices[i]=v;
         }
       }
       const name=typeof n.name==='string'?n.name:typeof m.name==='string'?m.name:'Деталь '+(parts.length+1);
       parts.push({name:name.slice(0,160),positions,indices,matrix:[...world.elements]});
     }
   }
   for(const child of optional(n.children,MAX_NODES,'children'))visit(child,world,depth+1);
   active.delete(id);
 }
 for(const root of roots)visit(root,new THREE.Matrix4(),0);
 check(parts.length>0&&triangles>0&&!bounds.isEmpty(),'Нет треугольной геометрии');
 const size=bounds.getSize(new THREE.Vector3());
 check(Math.max(size.x,size.y,size.z)>1e-9&&Math.max(size.x,size.y,size.z)<=1000,'Недопустимый габарит геометрии');
 return {parts,vertices,triangles,min:bounds.min.toArray(),max:bounds.max.toArray(),sizeMm:size.multiplyScalar(1000).toArray()};
}
export async function loadReference(file:File,provenance:CadProvenance,step:CadFile|null):Promise<CadReference>{
 check(provenance.localRights&&!!provenance.source.trim()&&!!provenance.author.trim()&&['CC0-1.0','CC-BY-4.0','local-only'].includes(provenance.license)&&['envelope','reference','unknown'].includes(provenance.accuracy),'Укажите источник, автора, лицензию, класс и право локального просмотра');
 check(/\.glb$/i.test(file.name)&&file.size>0&&file.size<=MAX_CAD_BYTES,'Выберите GLB до 16 МиБ');
 const expected=provenance.expectedSha.trim().toLowerCase();
 check(!expected||/^[0-9a-f]{64}$/.test(expected),'Ожидаемый SHA-256 должен содержать 64 шестнадцатеричных символа');
 const data=await file.arrayBuffer(),evidence=await fileEvidence(file,data);
 check(!expected||expected===evidence.sha256,'SHA-256 GLB не совпадает с указанным');
 return {file:evidence,geometry:parseReferenceGlb(data),provenance:{...provenance},step:step?{...step}:null};
}
export function referenceMetadata(model:CadReference){
 const {file,geometry:g,provenance:p,step}=model;
 return {schema:'tribolab-cad-reference/1',file,source:p.source,author:p.author,license:p.license,
  accuracy:p.accuracy,expected_sha256:p.expectedSha.trim()||null,hash_match:p.expectedSha.trim()?true:null,
  original_step:step,step_glb_correspondence_verified:false,units:'metres',axes:'glTF Y-up, original file axes',
  mesh_parts:g.parts.length,vertices:g.vertices,triangles:g.triangles,bounds_mm:g.sizeMm,
  geometry_verified_for_oem:false,free_volume_calculated:false,production_approved:false};
}
