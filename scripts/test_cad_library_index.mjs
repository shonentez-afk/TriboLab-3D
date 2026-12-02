import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
import {test} from 'node:test';
import {nominalRelation} from '../apps/desktop/src/cad_library_match.ts';
const index=JSON.parse(readFileSync(new URL('../apps/desktop/src/cad_library_index.json',import.meta.url)));
const rows=index.records;
const matches=c=>rows.filter(r=>nominalRelation(r,c));
const context=(designation,family,construction,dimensions,assembly=null,kitId=null)=>({label:'QA',sha:null,kitId,input:{bearing:{designation,family,construction,bore_mm:dimensions[0],outer_mm:dimensions[1],width_mm:dimensions[2],width_kind:'B'},assembly}});
test('23 source-bound records with separate source classes and licenses',()=>{
 assert.equal(rows.length,23);assert.equal(new Set(rows.map(r=>r.id)).size,23);
 assert.equal(new Set(rows.map(r=>r.manifest_sha256)).size,23);
 assert.equal(rows.filter(r=>r.kind==='mounted').length,8);
 assert.equal(rows.filter(r=>r.kind==='bearing').length,10);
 assert.equal(rows.filter(r=>r.kind==='envelope').length,3);
 assert.equal(rows.filter(r=>r.kind==='housing').length,2);
 for(const r of rows){assert.match(r.manifest_sha256,/^[a-f0-9]{64}$/);assert.equal(r.license,['envelope','housing'].includes(r.kind)?'CC-BY-4.0':'CC0-1.0');}
});
test('exact size, family, suffix and construction required',()=>{
 const open=context('6205','ball','open',[25,52,15]),sealed=context('6205','ball','sealed',[25,52,15]);
 assert.deepEqual(matches(open).map(r=>r.id),['ball-bearing-6205-25-x-52-x-15-mm-open']);
 assert.deepEqual(matches(sealed).map(r=>r.id),['bearing-6205.preview']);
 assert.equal(matches(context('6205','ball','unknown',[25,52,15])).length,0);
 assert.equal(matches(context('6205','ball','open',[25,52,16])).length,0);
 assert.equal(matches(context('6205-2RS','ball','sealed',[25,52,15])).length,0);
 assert.equal(matches(context('6206ZZ','ball','sealed',[30,62,16])).length,1);
 assert.equal(matches(context('6206','ball','sealed',[30,62,16])).length,0);
 assert.equal(matches(context('NU 210','cylindrical','unknown',[50,90,20])).length,1);
 assert.equal(matches(context('NU 210 ECP','cylindrical','open',[50,90,20])).length,0);
 assert.equal(matches(context('22220 E','spherical','open',[100,180,46],{designation:'SNL 520-617',family:'split'})).length,0);
});
test('nominal kit analogue only with explicit curated association',()=>{
 const c=context('UC205D1','ball','sealed',[25,52,34.1],{designation:'P205D1',family:'pillow'},'ntn-ucp205d1');
 assert.deepEqual(matches(c).map(r=>r.id),['ucp205.preview']);
 assert.match(nominalRelation(matches(c)[0],c),/не OEM/);
 assert.equal(matches({...c,kitId:null}).length,0);
 assert.equal(matches({...c,input:{...c.input,assembly:{designation:'P205D1',family:'flange2'}}}).length,0);
 const h=context('UC205D1','ball','sealed',[25,52,34.1],{designation:'KP08',family:'pillow'});
 assert.deepEqual(matches(h).map(r=>r.id),['pillow-block-kp08.preview']);
});
