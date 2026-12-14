import test from 'node:test';
import assert from 'node:assert/strict';
import {analyse3itt} from '../apps/desktop/src/grease_lab/own_3itt.mjs';
import {diagnoseRecovery,kineticsDemo as primary} from '../apps/desktop/src/grease_lab/recovery_fit.mjs';
import {repeatDemo as demo,repeatDemoAllowed,repeatEligibility,evaluateRecoveryRepeat as run,sharedRecoveryScale as scale} from '../apps/desktop/src/grease_lab/recovery_repeat.mjs';
const fit=diagnoseRecovery(analyse3itt(primary));
const near=(a,b,tol=1e-7)=>{assert.equal(typeof a,'number');assert.ok(Math.abs(a-b)<tol,[a,b])};
test('frozen parameters on a distinct repeat, own baselines, no refit',()=>{
 const r=run(primary,demo,fit);assert.equal(r.status,'ready');assert.equal(r.count,6);assert.equal(r.range_max_min,120);assert.equal(r.synthetic,true);
 const fixed=r.models.find(m=>m.id==='fixed'),free=r.models.find(m=>m.id==='free');
 for(const m of r.models){const f=fit.models.find(x=>x.id===m.id);assert.equal(m.tau_min,f.tau_min);assert.equal(m.amplitude_pct,f.amplitude_pct)}
 near(free.tau_min,15);near(free.amplitude_pct,70);
 const p=free.points[0];near(p.observed_pct,65*(-Math.expm1(-3/18)));near(p.predicted_pct,70*(-Math.expm1(-3/15)));
 near(free.rmse_pp,Math.sqrt(free.points.reduce((s,v)=>s+v.residual_pp**2,0)/6));assert.ok(free.rmse_pp>1&&free.rmse_pp<15);assert.ok(fixed.rmse_pp>free.rmse_pp);
 const perfect={...demo,text:[0,1,7,20,120].map(t=>t+';'+(3000+6300*(-Math.expm1(-t/15)))).join('\n')};
 near(run(primary,perfect,fit).models[1].rmse_pp,0);
 assert.equal(repeatDemoAllowed(primary),true);
 for(const k of ['engine_eligible','production_approved','report_compatible'])assert.equal(r[k],false);
});
test('require separately declared source, material and identical numeric conditions',()=>{
 for(const [patch,status] of [[{source:''},'identity_missing'],[{material:'other'},'material_mismatch'],[{source:primary.source},'same_source'],[{source:'real protocol'},'synthetic_mismatch'],[{T:41},'conditions_mismatch'],[{frequency:2},'conditions_mismatch'],[{strain:.09},'conditions_mismatch'],[{shear:101},'conditions_mismatch'],[{duration:61},'conditions_mismatch'],[{independent:false},'unconfirmed'],[{confirmed:false},'unconfirmed']]){
  assert.equal(repeatEligibility(primary,{...demo,...patch},fit),status);assert.equal(run(primary,{...demo,...patch},fit).models.length,0);
 }
 const real={...primary,material:'batch 17',source:'protocol 1'},second={...demo,material:'batch 17',source:'protocol 2'};
 assert.equal(run(real,second,fit).status,'ready');assert.equal(run(real,second,fit).synthetic,false);assert.equal(repeatDemoAllowed(real),false);
});
test('block extrapolation, missing baseline, duplicates, insufficient and invalid rows',()=>{
 assert.equal(run(primary,{...demo,text:demo.text+'\n121;9000'},fit).status,'outside');
 assert.equal(run(primary,{...demo,text:'1;3000\n2;4000\n3;5000\n4;6000'},fit).status,'baseline');
 assert.equal(run(primary,{...demo,text:'0;3000\n1;4000\n2;5000'},fit).status,'points');
 assert.equal(run(primary,{...demo,g1:1000},fit).status,'invalid_trial');
 assert.equal(run(primary,{...demo,text:demo.text+'\n120;9000'},fit).status,'invalid_trial');
 assert.equal(run(primary,{...demo,g0:primary.g0,g1:primary.g1,text:primary.text},fit).status,'duplicate');
 assert.equal(run(primary,{...demo,text:'0;3000\n0.0000001;4000\n1;5000\n2;6000'},fit).status,'numeric');
});
test('detect stale fit; do not mutate inputs or use unavailable models',()=>{
 const altered={...primary,text:primary.text+'\n121;7600'};
 assert.equal(run(altered,demo,fit).status,'fit_mismatch');
 const bad={...fit,models:fit.models.map(m=>({...m,status:'weak'}))};assert.equal(run(primary,demo,bad).status,'no_model');
 const copy=JSON.parse(JSON.stringify({primary,demo,fit}));run(primary,demo,fit);assert.deepEqual({primary,demo,fit},copy);
 const one={...fit,models:[{...fit.models[0],status:'weak'},fit.models[1]]};assert.equal(run(primary,demo,one).models.length,1);
});
test('common scales include 100, signed points, residual zero and all extremes',()=>{
 const s=scale(fit.models),r=scale(fit.models,true);assert.equal(s.lo,0);assert.equal(s.hi,100);assert.equal(s.maxT,120);assert.equal(r.lo,-r.hi);assert.ok(r.ticks.includes(0));
 const points=[{minutes:3,observed_pct:130,predicted_pct:-5,residual_pp:135},{minutes:4,observed_pct:-20,predicted_pct:50,residual_pp:-70}];
 const a=scale([{points}]),b=scale([{points}],true);assert.ok(a.lo<=-20&&a.hi>=130);assert.ok(b.lo<=-135&&b.hi>=135);assert.equal(b.lo,-b.hi);
 assert.ok(a.ticks.length<=8&&b.ticks.length===5);assert.equal(scale([],true).hi,1);
});

test('CI225 regression: a sign flip can leave RMSE almost unchanged; verify exact signed errors',()=>{
 // The nonlinear optimizer's last bits can differ between JS engines.
 // Compute an independent oracle from the declared rows and frozen A/tau;
 // never compare a fixed model's metrics against another runtime's optimum.
 const original=run(primary,demo,fit);
 const lastChanged=delta=>{
  const lines=demo.text.split('\n'),[t,g]=lines.at(-1).split(';');
  lines[lines.length-1]=t+';'+(Number(g)+delta);
  return {...demo,text:lines.join('\n')};
 };
 for(const delta of [900,-900]){
  const input=lastChanged(delta),edited=run(primary,input,fit);
  const rows=input.text.split('\n').slice(2).map(line=>line.split(';').map(Number));
  assert.equal(edited.status,'ready');assert.equal(rows.length,6);
  for(const m of edited.models){
   const before=original.models.find(x=>x.id===m.id),reference=fit.models.find(x=>x.id===m.id);
   assert.equal(m.amplitude_pct,reference.amplitude_pct);assert.equal(m.tau_min,reference.tau_min);
   const errors=rows.map(([t,g],i)=>{
    const predicted=reference.amplitude_pct*(1-Math.exp(-t/reference.tau_min));
    const observed=100*(g-input.g1)/(input.g0-input.g1);
    const residual=observed-predicted;
    near(m.points[i].observed_pct,observed,1e-8);near(m.points[i].predicted_pct,predicted,1e-8);near(m.points[i].residual_pp,residual,1e-8);
    return residual;
   });
   near(m.rmse_pp,Math.sqrt(errors.reduce((s,v)=>s+v*v,0)/errors.length),1e-8);
   near(m.mae_pp,errors.reduce((s,v)=>s+Math.abs(v),0)/errors.length,1e-8);
   near(m.bias_pp,errors.reduce((s,v)=>s+v,0)/errors.length,1e-8);
   near(m.points.at(-1).residual_pp-before.points.at(-1).residual_pp,delta/90,1e-8);
   near(m.bias_pp-before.bias_pp,delta/90/6,1e-8);
   for(let i=0;i<m.points.length-1;i++)assert.deepEqual(m.points[i],before.points[i]);
   for(let i=0;i<m.points.length;i++)assert.equal(m.points[i].predicted_pct,before.points[i].predicted_pct);
   if(m.id==='free'){
    // Exact synthetic generating parameters, with a tolerance for fit convergence.
    near(m.rmse_pp,delta===900?5.943364843010704:8.30974394379136,1e-6);
    if(delta===900){
     assert.ok(before.points.at(-1).residual_pp<0&&m.points.at(-1).residual_pp>0);
     near(m.rmse_pp-before.rmse_pp,-0.016588878922862,1e-6);
    }
   }
  }
 }
});
