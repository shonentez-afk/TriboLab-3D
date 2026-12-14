import test from 'node:test';
import assert from 'node:assert/strict';
import {temperatureCurveDemo as d,temperatureCurves as run,curveMaxRows} from '../apps/desktop/src/grease_lab/temperature_curves.mjs';
const go=x=>run({...d,...x});
const near=(v,n)=>{assert.equal(typeof v,'number');assert.ok(Math.abs(v-n)<=1e-11*Math.max(1,Math.abs(n)),[v,n])};
test('exact piecewise-linear knots and integrals, signed flow and energy',()=>{
 const r=go({});near(r.query.k.value,.3);near(r.query.cp.value,2200);near(r.query.rho.value,880);
 assert.equal(r.query.k.kind,'interpolated');near(r.metrics.capacity_volume,1936000);near(r.metrics.diffusivity,300000/1936000);near(r.metrics.portion_volume,100000/880);
 near(r.kIntegral.value,4.25);near(r.metrics.effective_k,.2125);near(r.metrics.flux,2125);near(r.metrics.power,2.125);near(r.metrics.specific_energy,40500);near(r.metrics.energy,4050);
 const rev=go({T1:30,T2:50});near(rev.metrics.power,-2.125);near(rev.metrics.energy,-4050);near(rev.metrics.effective_k,.2125);
 const eq=go({T1:40,T2:40});near(eq.metrics.power,0);near(eq.metrics.energy,0);assert.equal(eq.metrics.effective_k,null);
 const point=go({Tq:40});near(point.query.k.value,.2);assert.equal(point.query.k.kind,'point');
});
test('no extrapolation, no implicit interpolation, no missing-point fabrication',()=>{
 const out=go({Tq:61,T1:61});assert.equal(out.query.k.kind,'outside');assert.equal(out.metrics.power,null);assert.equal(out.metrics.energy,null);near(out.metrics.delta,31);
 const off=go({interpolate:false,Tq:40,T1:60,T2:20});near(off.query.k.value,.2);assert.equal(off.metrics.power,null);assert.equal(off.metrics.energy,null);
 assert.equal(go({interpolate:false}).query.k.value,null);
 const single=go({rows:[{T:40,k:.2}],Tq:40,T1:40,T2:40,interpolate:false});near(single.query.k.value,.2);near(single.metrics.power,0);
 assert.equal(go({rows:[{T:40,k:.2}],Tq:41}).query.k.value,null);
 assert.ok(Object.values(run().metrics).every(v=>v===null));
});
test('independent properties, bounds and geometry',()=>{
 const rows=d.rows.map(r=>({...r,cp:null}));const r=go({rows});near(r.metrics.power,2.125);assert.equal(r.metrics.energy,null);assert.equal(r.metrics.diffusivity,null);near(r.query.rho.value,880);
 const independent=go({rows:[{T:20,k:.1},{T:60,k:.4},{T:30,cp:1900},{T:50,cp:2200},{T:50,rho:880}],Tq:50});
 near(independent.metrics.power,2.5);near(independent.metrics.energy,4100);
 const a=go({A:null});assert.equal(a.metrics.power,null);near(a.metrics.flux,2125);near(a.metrics.energy,4050);
 const l=go({L:0});assert.equal(l.metrics.flux,null);near(l.metrics.energy,4050);
 const m=go({mass:null});assert.equal(m.metrics.energy,null);assert.equal(m.metrics.portion_volume,null);near(m.metrics.specific_energy,40500);
 near(go({mass:0}).metrics.energy,0);near(go({mass:0}).metrics.portion_volume,0);
});
test('reject invalid and duplicate points per property without changing inputs',()=>{
 const duplicate=go({rows:[...d.rows,{T:40,k:.3}]});assert.equal(duplicate.series.k.state,'duplicate');assert.equal(duplicate.metrics.power,null);near(duplicate.metrics.energy,4050);
 for(const k of [0,-1,'0.2',NaN,Infinity]){const r=go({rows:[...d.rows,{T:70,k}]});assert.equal(r.series.k.state,'invalid');near(r.metrics.energy,4050)}
 assert.equal(go({rows:[...d.rows,{T:null,k:.2}]}).series.k.state,'invalid');
 assert.equal(go({rows:Array.from({length:curveMaxRows+1},()=>({}))}).series.k.state,'invalid');
 const reverse=go({rows:[...d.rows].reverse()});near(reverse.metrics.power,2.125);
 const copy=JSON.parse(JSON.stringify(d));run(copy);assert.deepEqual(copy,d);assert.ok(Object.isFrozen(d.rows));
});
test('identity and authority boundaries',()=>{
 for(const patch of [{material:''},{source:' '},{source:null}]){const r=go(patch);assert.equal(r.reference_ready,false);assert.equal(r.query.k.value,null);assert.equal(r.metrics.power,null);near(r.metrics.delta,20)}
 const r=go({});assert.equal(r.scope,'declared_temperature_curve_arithmetic');for(const k of ['engine_eligible','production_approved','report_compatible'])assert.equal(r[k],false);
});
