import test from 'node:test';
import assert from 'node:assert/strict';
import {conductionDemo,conductionScreen} from '../apps/desktop/src/grease_lab/conduction_screen.mjs';
const d=conductionDemo,screen=p=>conductionScreen({...d,...p}),row=(r,id)=>r.rows.find(x=>x.id===id),value=(r,id)=>row(r,id).value;
function near(a,b){assert.equal(typeof a,'number');assert.ok(Math.abs(a-b)<=1e-10*Math.max(1,Math.abs(b)),[a,b])}
test('synthetic slab SI conversions, signed flux and no authority',()=>{
 const r=screen({});assert.equal(r.range_state,'ready');assert.equal(r.reference_ready,true);
 assert.equal(r.scope,'ideal_stationary_layer_reference_arithmetic');for(const k of ['engine_eligible','production_approved','report_compatible'])assert.equal(r[k],false);
 for(const [id,n] of Object.entries({volume:2,delta:20,'capacity-volume':1800000,diffusivity:1/9,'resistance-area':.01,resistance:10,conductance:.1,flux:2000,power:2}))near(value(r,id),n);
 near(value(screen({T1:30,T2:50}),'power'),-2);near(value(screen({T1:40,T2:40}),'power'),0);
});
test('empty, invalid, and unknown source are never filled by another sample',()=>{
 assert.ok(conductionScreen().rows.every(r=>r.value===null));
 for(const p of [{material:''},{source:' '},{Tref:null},{Tref:NaN}]){
  const r=screen(p);assert.equal(r.reference_ready,false);near(value(r,'volume'),2);near(value(r,'delta'),20);
  for(const id of ['capacity-volume','diffusivity','resistance-area','resistance','conductance','flux','power'])assert.equal(value(r,id),null,id);
 }
 for(const k of [null,0,-1,'0.2',NaN,Infinity]){const r=screen({k});assert.equal(value(r,'diffusivity'),null);assert.equal(value(r,'power'),null);near(value(r,'capacity-volume'),1800000)}
});
test('independent outputs keep their own dependencies',()=>{
 let r=screen({rho:null,cp:null});assert.equal(value(r,'capacity-volume'),null);assert.equal(value(r,'diffusivity'),null);near(value(r,'power'),2);
 r=screen({A:null});assert.equal(value(r,'volume'),null);assert.equal(value(r,'resistance'),null);assert.equal(value(r,'conductance'),null);assert.equal(value(r,'power'),null);near(value(r,'flux'),2000);near(value(r,'resistance-area'),.01);near(value(r,'diffusivity'),1/9);
 r=screen({L:null});assert.equal(value(r,'flux'),null);assert.equal(value(r,'resistance-area'),null);near(value(r,'diffusivity'),1/9);
 r=screen({T1:null,T2:0,Tmin:0});assert.equal(value(r,'delta'),null);assert.equal(value(r,'power'),null);near(value(r,'resistance'),10);
});
test('range unknown, reversed or outside blocks only actual temperature-gradient calculation',()=>{
 for(const [p,state] of [[{Tmin:null},'missing'],[{Tmin:60,Tmax:20},'invalid'],[{T1:61},'outside'],[{Tref:70},'outside'],[{Tmax:Infinity},'invalid'],[{Tmin:'20'},'invalid']]){
  const r=screen(p);assert.equal(r.range_state,state);assert.equal(value(r,'flux'),null);assert.equal(value(r,'power'),null);near(value(r,'resistance'),10);near(value(r,'diffusivity'),1/9);
 }
 const r=screen({T1:60,T2:20});near(value(r,'power'),4);
 const zero=screen({Tmin:0,T1:0,T2:0});near(value(zero,'delta'),0);near(value(zero,'power'),0);
});
test('geometry and thermal scaling are independent, including missing dimensions',()=>{
 const r=screen({L:4,A:20});near(value(r,'volume'),8);near(value(r,'resistance'),10);near(value(r,'power'),2);near(value(r,'flux'),1000);
 for(const p of [{L:0},{A:-1},{A:Infinity},{L:'2'}])assert.equal(value(screen(p),'volume'),null);
 assert.ok(Object.isFrozen(d));const copy=structuredClone(d);conductionScreen(copy);assert.deepEqual(copy,d);
});
