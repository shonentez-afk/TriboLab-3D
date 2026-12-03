import {readFileSync,readdirSync} from 'node:fs';
import {resolve} from 'node:path';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
import {test} from 'node:test';
import {selectOpenDgbb,localDgbbPath,partVisible,openDgbbType,validateDgbbParts} from '../apps/desktop/src/open_dgbb_match.ts';
const app=resolve(import.meta.dirname,'../apps/desktop');
const index=readFileSync(resolve(app,'src/CATALOG_OPEN_DGBB.json'));
const c=JSON.parse(index),models=c.models;
const query=(m,patch={})=>({assembly:false,designation:m.reference_designation,brand:m.reference_brand??'',family:openDgbbType,closure:'open',bore:'cylindrical',widthKind:'B',d:m.d_mm,D:m.D_mm,B:m.B_mm,...patch});
const get=(id)=>models.find(m=>m.id===id);
test('exact original index, all 116 assets, no substituted files',()=>{
 assert.equal(createHash('sha256').update(index).digest('hex'),'b626b6ac60603f1c9f0f10655aa12e4d9afbc8365af12ccd901d7be2be87f9fb');
 assert.equal(c.schema,'tribolab-standalone-open-dgbb-v1');assert.equal(c.use_for_cavity_calculation,false);assert.equal(c.exact_manufacturer_cad,false);
 assert.equal(models.length,116);assert.equal(new Set(models.map(m=>m.id)).size,116);
 assert.equal(models.filter(m=>!m.reference_brand).length,84);assert.equal(models.filter(m=>m.reference_brand==='Timken').length,31);assert.equal(models.filter(m=>m.reference_brand==='SKF').length,1);
 let bytes=0;
 for(const m of models){
  assert.equal(selectOpenDgbb(models,query(m)),m);
  const b=readFileSync(resolve(app,'public',localDgbbPath(m)));bytes+=b.length;
  assert.equal(createHash('sha256').update(b).digest('hex'),m.sha256.glb,m.id);
  assert.equal(b.toString('ascii',0,4),'glTF');assert.equal(b.readUInt32LE(4),2);assert.equal(b.readUInt32LE(8),b.length);
  const size=b.readUInt32LE(12);assert.equal(b.toString('ascii',16,20),'JSON');const j=JSON.parse(b.toString('utf8',20,20+size));
  assert.equal(b.toString('ascii',24+size,28+size),'BIN\0');
  assert.ok([...j.buffers,...(j.images??[])].every(x=>!Object.hasOwn(x,'uri')));
  const names=j.nodes.filter(n=>n.mesh!==undefined).map(n=>n.name);
  validateDgbbParts(m,names,[m.D_mm,m.D_mm,m.B_mm]);
  assert.equal(names.filter(n=>partVisible(n,'all')).length,names.length);
  assert.equal(names.filter(n=>partVisible(n,'no_outer')).length,names.length-1);
  assert.equal(names.filter(n=>partVisible(n,'cage')).length,m.reference_brand?1:2);
 }
 assert.equal(bytes,16797240);
 assert.equal(['60','62','63'].reduce((sum,s)=>sum+readdirSync(resolve(app,'public/open-dgbb/glb',s)).filter(n=>n.endsWith('.glb')).length,0),116);
});
test('six required positive cases and exact negative cases',()=>{
 for(const id of ['DGBB-6000','DGBB-6205','DGBB-62-22','DGBB-6326','DGBB-TIMKEN-6326MB','DGBB-SKF-6326-M']){
  const m=get(id);assert.ok(m,id);assert.equal(selectOpenDgbb(models,query(m)),m);
 }
 const b=get('DGBB-6205'),t=get('DGBB-TIMKEN-6326MB'),s=get('DGBB-SKF-6326-M'),base=get('DGBB-6326');
 for(const patch of [{designation:'6205-2RS'},{designation:'6205-ZZ'},{closure:'sealed'},{closure:'shielded'},{closure:'unknown'},{family:'ball'},{bore:'unknown'},{bore:'tapered'},{widthKind:'T'},{d:25.01},{D:53},{B:15.01},{assembly:true},{designation:''}]){
  assert.equal(selectOpenDgbb(models,query(b,patch)),null,JSON.stringify(patch));
 }
 assert.equal(selectOpenDgbb(models,query(base,{designation:'6326/C3'})),null);
 for(const brand of ['','SKF','NTN'])assert.equal(selectOpenDgbb(models,query(t,{brand})),null);
 for(const brand of ['','Timken'])assert.equal(selectOpenDgbb(models,query(s,{brand})),null);
 assert.notEqual(selectOpenDgbb(models,query(base)),selectOpenDgbb(models,query(t)));
 assert.notEqual(selectOpenDgbb(models,query(t)),selectOpenDgbb(models,query(s)));
 assert.equal(selectOpenDgbb(models,query(get('DGBB-62-22'),{designation:'62 / 22'})).id,'DGBB-62-22');
 assert.equal(selectOpenDgbb(models,query(get('DGBB-62-22'),{designation:'6222'})),null);
 assert.equal(selectOpenDgbb([b,b],query(b)),null);
 assert.throws(()=>localDgbbPath({...b,files:{glb:'../../6205.glb'}}));
 assert.throws(()=>validateDgbbParts(b,['OuterRing','CageFront'],[52,52,15]));
});
