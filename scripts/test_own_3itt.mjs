import test from 'node:test';
import assert from 'node:assert/strict';
import {parse3itt,analyse3itt as run,own3ittDemo as d,max3ittPoints,miningRecoveryStudy as study,miningRecoveryObservations as obs} from '../apps/desktop/src/grease_lab/own_3itt.mjs';
const go=x=>run({...d,...x});
const near=(v,n)=>{assert.equal(typeof v,'number');assert.ok(Math.abs(v-n)<1e-10*Math.max(1,Math.abs(n)),[v,n])};
test('two normalizations differ; above 100 and negative changes are never clamped',()=>{
 const r=go({});assert.equal(r.parse_status,'ready');assert.equal(r.deficit_state,'ready');near(r.initial_loss_pct,80);
 for(const [i,p,q,l] of [[0,0,20,.5],[1,25,40,.4],[2,50,60,.3],[3,112.5,110,.2]]){near(r.rows[i].recovered_pct,p);near(r.rows[i].initial_pct,q);near(r.rows[i].tan_delta,l)}
 const neg=go({text:'0;2000\n1;1000'});near(neg.rows[1].recovered_pct,-12.5);near(neg.rows[1].initial_pct,10);
 assert.equal(neg.rows[1].tan_delta,null);
});
test('strict pasted rows, decimal comma and exponent, no silent dropped data',()=>{
 const p=parse3itt('t_min\tG_storage_Pa\tG_loss_Pa\n0\t2e3\t\n2,5\t4e3\t1600');
 assert.equal(p.status,'ready');assert.equal(p.rows[0].loss,null);near(p.rows[1].minutes,2.5);
 for(const s of ['0;2000\n0;3000','5;1\n2;2','0;2;bad','0;2\n1;','0;-2','0;1e999','0;2;3;4','0;2\n1\t2','a;b\n0;2','0;2\n2;3\n3;NaN']){const p=parse3itt(s);assert.equal(p.status,'invalid',s);assert.equal(p.rows.length,0);assert.ok(p.line!==null)}
 assert.equal(parse3itt('  ').status,'empty');assert.equal(parse3itt(Array.from({length:max3ittPoints+1},(_,i)=>i+';1').join('\n')).status,'invalid');
 assert.equal(parse3itt('0;2\n1;').line,2);
});
test('baseline and comparability guards preserve independent observations',()=>{
 for(const patch of [{g1:null},{g1:10000},{g1:11000},{g1:1000}]){
  const r=go(patch);assert.equal(r.rows[1].recovered_pct,null);near(r.rows[1].initial_pct,40);near(r.rows[1].tan_delta,.4);
 }
 const no=go({g0:null});assert.equal(no.rows[1].initial_pct,null);assert.equal(no.rows[1].recovered_pct,null);near(no.rows[1].tan_delta,.4);
 assert.equal(go({g1:1000}).deficit_state,'zero_mismatch');assert.equal(go({g1:10000}).deficit_state,'no_deficit');
 for(const patch of [{T:null},{frequency:0},{confirmed:false},{material:' '},{source:''}]){
  const r=go(patch);assert.equal(r.comparable,false);assert.equal(r.rows[1].recovered_pct,null);assert.equal(r.rows[1].initial_pct,null);assert.equal(r.rows[1].tan_delta,null);near(r.rows[1].storage,4000);
 }
 const zero=go({text:'0;0;1',g1:0});near(zero.rows[0].recovered_pct,0);assert.equal(zero.rows[0].tan_delta,null);
 assert.equal(go({text:'0;2000\n1;bad'}).rows.length,0);
});
test('published mining observations keep endpoints, provenance and no engine authority',()=>{
 assert.equal(study.temperature_C,40);assert.equal(study.load_min,480);assert.equal(study.recovery_min,60);assert.equal(study.strain_pct,.08);
 assert.equal(obs[0].minutes,19);assert.equal(obs[0].reported_full,true);assert.equal(obs[0].recovery_pct,null);
 assert.deepEqual(obs.slice(1).map(x=>x.recovery_pct),[39.7,13.1,10.9]);assert.ok(obs.every(x=>x.engine_eligible===false));assert.equal(study.raw_available,false);
 const r=go({});assert.equal(r.scope,'declared_3itt_observation_arithmetic');for(const k of ['engine_eligible','production_approved','report_compatible'])assert.equal(r[k],false);
 const x=JSON.parse(JSON.stringify(d));run(x);assert.deepEqual(x,d);
});
