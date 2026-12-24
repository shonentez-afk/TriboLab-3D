import test from 'node:test';
import assert from 'node:assert/strict';
import {fixedInsertRoute,normalizeServiceFit,serviceIssue,koyoUcp205} from '../apps/desktop/src/service_applicability.mjs';
import {makePlanFact,planFieldValue} from '../apps/desktop/src/planning_handoff.mjs';

const c={construction:'open',serviceable:'yes',route:'side',node:'split',family:'spherical',selectedConstruction:'open',fixedRoute:null};
const side={id:'Q-SKF-SIDE',kind:'relube_mass',needs:['open_serviceable','side'],unit:'g',basis:'open:side',revision:'QA'};
const ring={...side,id:'Q-SKF-RING',needs:['open_serviceable','ring'],basis:'open:ring'};
const interval={id:'T-SKF',kind:'relube_interval',needs:['open_serviceable','rpm_positive'],unit:'h',basis:'interval:open:manual',revision:'QA'};
const checked={...interval,id:'T-SKF-CHECKED',basis:'T-SKF-CHECKED'};
const oem={id:'Q-OEM-RELUBE',kind:'relube_mass',needs:[]};

test('SKF dose + interval: verified route, serviceability and construction independently gate the working result',()=>{
 for(const method of [side,interval,checked]){
  assert.equal(serviceIssue(method,c),'');
  for(const [key,value] of [['route','unknown'],['serviceable','unknown'],['serviceable','no'],['construction','unknown'],['construction','sealed'],['selectedConstruction','sealed']])assert.ok(serviceIssue(method,{...c,[key]:value}),[method.id,key,value]);
 }
 assert.ok(serviceIssue(side,{...c,route:'ring'}));
 assert.equal(serviceIssue(ring,{...c,route:'ring'}),'');
});
test('UCP205: only nipple-to-outer-ring route; generic open equations cannot become a maintenance recommendation',()=>{
 const h={manufacturer:'JTEKT',designation:'UCP205',source_url:'QA:oem'};
 const b={manufacturer:'JTEKT',designation:'UC205',source_url:'QA:oem',construction:'sealed',dimensions_mm:{bore_mm:25,outer_mm:52,width_mm:34.1}};
 assert.equal(fixedInsertRoute('insert',h,b),'ring');
 assert.equal(fixedInsertRoute('insert',{designation:'P205'},b),'ring');
 assert.equal(fixedInsertRoute('split',{designation:'SNL 520-617'},b),null);
 assert.equal(normalizeServiceFit({route:'side'},'ring').route,'unknown');
 assert.equal(normalizeServiceFit({route:'ring'},'ring').route,'ring');
 const i={...c,node:'insert',fixedRoute:'ring',route:'ring',construction:'sealed',selectedConstruction:'sealed'};
 assert.ok(serviceIssue(side,i));assert.ok(serviceIssue(ring,i));assert.ok(serviceIssue(interval,i));
 assert.ok(serviceIssue(oem,{...i,route:'unknown'}));assert.ok(serviceIssue(oem,{...i,route:'side'}));
 assert.equal(serviceIssue(oem,i),'');
 assert.ok(koyoUcp205(h,b));assert.ok(!koyoUcp205({...h,manufacturer:'NTN'},b));assert.ok(!koyoUcp205(h,{...b,dimensions_mm:{...b.dimensions_mm,width_mm:34}}));
});
test('initial fill / renewal are blocked for known nonserviceable or closed bearing',()=>{
 for(const id of ['Q-FILL','Q-RENEW']){
  const m={id,kind:'initial_mass',needs:['density']};
  assert.equal(serviceIssue(m,c),'');assert.ok(serviceIssue(m,{...c,serviceable:'no'}));assert.ok(serviceIssue(m,{...c,construction:'sealed'}));
 }
});
test('session calculation links preserve independent manual values and reject unconfirmed sources',()=>{
 for(const m of [side,ring,interval,checked]){
  const result={method_id:m.id,kind:m.kind,basis:m.basis,unit:m.unit,value:m.unit==='g'?41.4:1000,scope:'formula_only',status:'arithmetic',production_approved:false,applicability_verified:false,report_compatible:false};
  const identity={...c,route:m===ring?'ring':'side',bearing:'22220 E',grease:'QA'};
  assert.ok(makePlanFact(result,m,'bearing','key',identity));
  for(const [key,value] of [['route','unknown'],['serviceable','unknown'],['serviceable','no'],['construction','unknown'],['construction','sealed'],['node','insert']])
   assert.equal(makePlanFact(result,m,'bearing','key',{...identity,[key]:value}),null,[m.id,key]);
 }
 const spec={id:'PLAN-AUTO',enabled:true,local:[{key:'dose',type:'number',unit:'g'}]};
 const fact={key:'dose',unit:'g',value:41.4};
 assert.equal(planFieldValue(spec,'dose',null,fact),41.4);
 assert.equal(planFieldValue(spec,'dose',42,fact),null);
});

test('DEV13.1: initial SKF housing fill is gated by confirmed future route, serviceability and open split assembly',()=>{
 const fillSide={id:'Q-HOUSING-SIDE',kind:'initial_mass',needs:['open_serviceable','side','density','housing_applicable']};
 const fillRing={...fillSide,id:'Q-HOUSING-RING',needs:['open_serviceable','ring','density','housing_applicable']};
 for(const [m,route] of [[fillSide,'side'],[fillRing,'ring']]){
  const verified={...c,route,housing:'split'};
  assert.equal(serviceIssue(m,verified),'');
  for(const [key,value] of [['route',route==='side'?'ring':'side'],['route','unknown'],['route','other'],['serviceable','unknown'],['serviceable','no'],['construction','unknown'],['construction','sealed'],['selectedConstruction','sealed'],['node','bare'],['node','insert'],['node','multi'],['node','machine']]){
   assert.ok(serviceIssue(m,{...verified,[key]:value}),[m.id,key,value]);
  }
  assert.ok(serviceIssue(m,{...verified,node:'custom',housing:'unknown'}));
  assert.equal(serviceIssue(m,{...verified,node:'custom',housing:'split'}),'');
 }
 // Bearing-only fill does not acquire a future-route dependency.
 assert.equal(serviceIssue({id:'Q-FILL',kind:'initial_mass',needs:['density']},{...c,node:'bare',route:'unknown'}),'');
});
