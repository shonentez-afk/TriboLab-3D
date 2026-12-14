import test from 'node:test';
import assert from 'node:assert/strict';
import {analyse3itt,own3ittDemo} from '../apps/desktop/src/grease_lab/own_3itt.mjs';
import {diagnoseRecovery,kineticsDemo,kineticsAvailability} from '../apps/desktop/src/grease_lab/recovery_fit.mjs';
const go=(patch={})=>analyse3itt({...kineticsDemo,...patch});
const near=(v,n,tol=1e-6)=>{assert.equal(typeof v,'number');assert.ok(Math.abs(v-n)<tol,[v,n])};
test('recover exact 70 percent asymptote and 15 min time, chronological holdout',()=>{
 const r=diagnoseRecovery(go());assert.equal(r.status,'ready');assert.equal(r.train_count,6);assert.equal(r.check_count,2);
 const m=r.models[1];assert.equal(m.status,'estimated');near(m.tau_min,15);near(m.amplitude_pct,70);near(m.train_rmse_pp,0);near(m.check_rmse_pp,0);
 assert.equal(m.points[5].group,'train');assert.equal(m.points[6].group,'check');assert.equal(m.points[7].minutes,120);
 const fixed=r.models[0];assert.equal(fixed.status,'estimated');assert.equal(fixed.amplitude_pct,100);assert.ok(fixed.check_rmse_pp>10);
 for(const k of ['engine_eligible','production_approved','report_compatible'])assert.equal(r[k],false);
});
test('withheld points do not influence fitted parameters, but alter errors',()=>{
 const x=go(),a=diagnoseRecovery(x);const changed={...x,rows:x.rows.map((p,i)=>i>=7?{...p,recovered_pct:p.recovered_pct+25}:p)};
 const b=diagnoseRecovery(changed);
 for(let i=0;i<2;i++){assert.equal(a.models[i].tau_min,b.models[i].tau_min);assert.equal(a.models[i].amplitude_pct,b.models[i].amplitude_pct)}
 assert.ok(b.models[1].check_rmse_pp>24);
});
test('availability rejects unconfirmed, missing baseline, short, numeric data',()=>{
 assert.equal(kineticsAvailability(go({confirmed:false})),'conditions');
 assert.equal(kineticsAvailability(analyse3itt(own3ittDemo)),'points');
 assert.equal(kineticsAvailability(go({text:kineticsDemo.text.replace('0;2000\n','')})),'baseline');
 assert.equal(kineticsAvailability(go({text:'0;1000\n'+kineticsDemo.text.split('\n').slice(2).join('\n')})),'conditions');
 const x=go();assert.equal(kineticsAvailability({...x,rows:x.rows.map((p,i)=>i===1?{...p,recovered_pct:Infinity}:p)}),'numeric');
});
test('unidentifiable plateau, zero and linear cases do not invent times',()=>{
 const ts=[0,1,2,3,4,5,6,7,8];const build=fn=>go({text:ts.map(t=>t+';'+(2000+80*fn(t))).join('\n')});
 for(const fn of [t=>0,t=>t===0?0:100,t=>2*t]){
  const m=diagnoseRecovery(build(fn)).models[1];assert.notEqual(m.status,'estimated');assert.equal(m.tau_min,null);assert.equal(m.points.length,0);
 }
});
test('negative and over 100 observations retained; no input changes',()=>{
 const x=go(),copy=JSON.parse(JSON.stringify(x));const altered={...x,rows:x.rows.map((p,i)=>i===2?{...p,recovered_pct:-5}:i===8?{...p,recovered_pct:130}:p)};
 const r=diagnoseRecovery(altered);const m=r.models[1];assert.equal(m.status,'estimated');assert.equal(m.points[1].observed_pct,-5);assert.equal(m.points.at(-1).observed_pct,130);
 diagnoseRecovery(x);assert.deepEqual(x,copy);
});
