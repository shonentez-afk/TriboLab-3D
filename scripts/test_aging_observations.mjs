import test from 'node:test';
import assert from 'node:assert/strict';
import {agingSource as s,agingSamples as samples,agingMetrics as metrics,agingDays,agingPoint,agingComparison as compare} from '../apps/desktop/src/grease_lab/aging_observations.mjs';
test('aging observations preserve all 60 tabulated values and source conditions',()=>{
 assert.deepEqual(agingDays,[0,10,20,30]);assert.equal(samples.length,3);assert.equal(metrics.length,5);
 const actual=samples.map(p=>p.rows.map(r=>[r.bleed,r.heat,r.storage,r.strain,r.yield]));
 assert.deepEqual(actual,[
 [[30.72,1684,57.48,1.372,51.59],[30.22,2222,58.38,1.567,48.86],[30.96,1885,51.61,2.248,65.55],[30.22,1814,55.43,1.409,69.16]],
 [[35.73,2658,55.07,.6501,53.07],[34.21,2051,61.84,.6639,164.8],[34.97,2290,82.92,.6479,172.2],[35.47,2071,86.05,.5871,147]],
 [[22.98,2429,46.46,1.043,45.9],[22.98,2035,151.8,.5765,283],[23.48,1954,46.06,.6348,214.6],[25.48,1658,53.06,.863,287.6]]
 ]);
 assert.equal(s.doi,'10.1115/1.4069430');assert.equal(s.experiment_doi,'10.1115/1.4068738');assert.equal(s.license,'CC BY 4.0');
 assert.equal(s.oven_temperature_C,130);assert.equal(s.measurement_temperature_C,null);assert.equal(s.transcription_status,'text_verified_visual_pending');
 for(const p of samples){assert.equal(p.commercial_name,null);assert.equal(p.batch,null);assert.equal(p.engine_eligible,false);assert.equal(p.production_approved,false);
  for(const row of p.rows){assert.equal(row.oven_temperature_C,130);assert.equal(row.measurement_temperature_C,null);assert.equal(row.uncertainty,null);assert.equal(agingPoint(p.id,row.day),row)}
 }
});
test('aging point lookup never interpolates or maps a commercial name',()=>{
 const id=samples[0].id;
 for(const d of [5,15,29,31,-1,NaN,Infinity,'10',null])assert.equal(agingPoint(id,d),null);
 assert.equal(agingPoint('Li/M',10),null);assert.equal(agingPoint('SKF LGHP 2',10),null);assert.equal(compare('unknown'),null);
});
test('aging comparison uses each sample own fresh baseline, preserves signed changes and reversals',()=>{
 for(const m of metrics){
  const c=compare(m.id);assert.equal(c.samples.length,3);
  for(const p of c.samples){
   const fresh=agingPoint(p.id,0)[m.id];assert.equal(p.rows[0].change_pct,0);
   for(const row of p.rows){assert.equal(row.value,agingPoint(p.id,row.day)[m.id]);assert.ok(Math.abs(row.change_pct-100*(row.value/fresh-1))<1e-10)}
  }
 }
 const pu=compare('storage').samples[2];assert.equal(pu.nonmonotonic,true);assert.ok(pu.rows[1].change_pct>200);assert.ok(pu.rows[2].change_pct<0);
 assert.equal(compare('storage').samples[1].nonmonotonic,false);
 assert.equal(compare('heat').samples[2].nonmonotonic,false);assert.ok(compare('heat').samples[2].rows[3].change_pct<0);
 assert.equal(compare('bleed').samples[2].rows[1].change_pct,0);
});
test('aging data are immutable observations, not life model or operational properties',()=>{
 const snapshot=JSON.stringify(samples);
 for(const m of metrics){const c=compare(m.id);assert.ok(Object.isFrozen(c));assert.ok(Object.isFrozen(c.samples[0].rows[0]));
  for(const k of ['engine_eligible','production_approved','report_compatible','interpolation','life_prediction'])assert.equal(c[k],false);
 }
 assert.equal(s.raw_available,false);assert.equal(s.uncertainty,null);assert.equal(s.engine_eligible,false);
 assert.ok(Object.isFrozen(samples));assert.ok(Object.isFrozen(samples[0].rows));assert.ok(Object.isFrozen(samples[0].rows[0]));assert.equal(JSON.stringify(samples),snapshot);
});
