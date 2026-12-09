import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {DEMO_FILES,DEMO_MARK,MAX_STEPS,createTeachingDraft,runTeachingDemo,teachingHtml,teachingSections} from '../apps/desktop/src/grease_lab/teaching_demo.mjs';
import {fitHB,viscosityAssessment,thermalBalance,pipeHB} from '../apps/desktop/src/grease_lab/engineering.mjs';
import {inspectMeasurementCsv} from '../apps/desktop/src/grease_lab/measurement_csv.mjs';
import study from '../apps/desktop/src/grease_lab/study_core.mjs';
const dir=new URL('../apps/desktop/src/grease_lab/',import.meta.url);
const fixtureDir=new URL('../docs/lab_demo_inputs/',import.meta.url);
const fixtures=Object.fromEntries(DEMO_FILES.map(file=>[file,readFileSync(new URL('demo_inputs/'+file,dir),'utf8')]));
const draft=createTeachingDraft(fixtures);
const hashes=['b98cc836a0d9895ee6c7e2a08259c8fc573d5353','77105ad119e402fd142e8a57910d730476265cad','f2b185198f3ef6177c5a2449f1a2956e9b5b7fcf','ce323dfacdc3eb48366a6e7680140a67f2b92a35','1e3a96bc8b73b3c39bbd02a962a6c44a64b691c5','22f3ae962999d07b6233d720f01835b2d51c55ce'];
const near=(x,y,tol=1e-8)=>assert.ok(Math.abs(x-y)<=tol,JSON.stringify({x,y,tol}));
test('all six bundled CSV are byte-identical to the original supplied fixtures',()=>{
 for(const [i,file] of DEMO_FILES.entries()){
  const b=Buffer.from(fixtures[file]);assert.deepEqual(b,readFileSync(new URL(file,fixtureDir)));
  assert.equal(createHash('sha1').update(Buffer.from('blob '+b.length+'\0')).update(b).digest('hex'),hashes[i]);
 }
 assert.deepEqual(Object.keys(fixtures),DEMO_FILES);
});
test('complete marked example uses the existing analytical, Pen, cycle and L2 kernels',()=>{
 const r=runTeachingDemo(draft,fixtures);
 assert.equal(r.schema,'tribolab.teaching-study');assert.equal(r.approved,false);assert.equal(r.evidence,'demonstration');assert.equal(r.marker,DEMO_MARK);
 assert.equal(r.operating.rpm,900);assert.equal(r.operating.T_C,70);assert.equal(r.node.d_mm,100);assert.equal(r.compatibility,'not_confirmed');
 assert.equal(r.files.length,6);assert.ok(r.files.every(x=>x.origin==='original_synthetic_fixture'&&x.raw===fixtures[x.file]));
 assert.equal(r.fits.length,4);assert.equal(r.viscosity.length,2);
 for(const [i,m] of r.material.entries())assert.deepEqual(r.viscosity[i],viscosityAssessment({d:100,D:180,rpm:900,T:70,nu40:m.nu40,nu100:m.nu100}));
 for(const x of r.fits){assert.deepEqual(x.fit,fitHB(inspectMeasurementCsv(fixtures[x.file],'hb').rows));assert.equal(x.points.length,6);assert.ok(x.fit.rmse_Pa<.01)}
 assert.deepEqual(r.pen.readings.map(x=>x.penetration_01mm),[270,200]);assert.ok(r.pen.readings.every(x=>x.exact&&x.sd_mm===2));
 near(r.physical.density[0].result.density_kg_m3,878.90625);
 assert.equal(r.physical.stability.result.delta_01mm,15);
 assert.equal(r.physical.pipe[0].result.flow_ml_min,0);
 near(r.physical.pipe[0].result.start_Pa,500000,1);
 assert.equal(r.physical.pipe[0].inputs.tau,r.fits[0].fit.tau);
 assert.deepEqual(r.physical.heat.result,thermalBalance(r.physical.heat.inputs));
 near(r.physical.heat.result.temperature_C,50.31243,1e-5);
 near(r.physical.ehl.result.h_min_m*1e6,.194129,1e-6);
 assert.equal(r.bingham.curve.length,41);near(r.bingham.curve.at(-1).stress_Pa,1100);
 for(const cy of r.cycles){assert.equal(cy.spec.evidence,'demonstration');assert.equal(cy.final.time_s,1500);assert.deepEqual(cy.spec.phases.map(p=>p.rpm),[900,0,-1200]);assert.ok(Math.abs(cy.final.energy_balance_J)<1e-7);assert.ok(Math.abs(cy.final.oil_balance_kg)<1e-12)}
 const l=r.l2.result;assert.equal(l.spec.geometry.R,.05);assert.equal(l.spec.geometry.B,.025);assert.equal(l.spec.geometry.h,.002);assert.equal(l.spec.conditions.T,70);assert.equal(l.spec.conditions.rpm,900);
 for(const [i,p] of l.spec.materials.entries()){
  assert.equal(p.evidence,'demonstration');assert.equal(p.a.tau,r.fits[i*2].fit.tau);assert.equal(p.b.K,r.fits[i*2+1].fit.K);
  near(l.results[i].time_s,.1);assert.equal(l.results[i].thickness_mm.length,144);assert.ok(Math.abs(l.results[i].balance_error_kg)<1e-10);
 }
 const pair=study.createPair(l.spec);for(let i=0;i<4;i++)study.advancePair(pair,.025,80);
 assert.deepEqual(l,study.result(pair));assert.equal(r.l2.history.length,5);
 assert.equal(teachingSections(r).length,19);
 const html=teachingHtml(r);assert.match(html,/УЧЕБНЫЕ ДАННЫЕ/);assert.match(html,/не рабочий L1/);for(const file of DEMO_FILES)assert.ok(html.includes(file));
});
test('editing common mode propagates only within teaching snapshot; reset is deterministic',()=>{
 const before=JSON.stringify(draft),original=runTeachingDemo(draft,fixtures);
 const changed=runTeachingDemo({...draft,rpm:'1200'},fixtures,5);
 assert.equal(changed.operating.rpm,1200);assert.equal(changed.physical.heat.inputs.rpm,1200);
 assert.equal(changed.l2.result.spec.conditions.rpm,1200);assert.equal(changed.cycles[0].spec.phases[0].rpm,1200);
 assert.notEqual(changed.viscosity[0].kappa,original.viscosity[0].kappa);near(changed.l2.result.results[0].time_s,.125);
 assert.equal(JSON.stringify(draft),before);
 assert.deepEqual(runTeachingDemo(createTeachingDraft(fixtures),fixtures),original);
});
test('editing HB updates the linked pipe and L2 rather than substituting hard-coded coefficients',()=>{
 const file='HB_A_T20.csv';
 const scaled=inspectMeasurementCsv(fixtures[file],'hb').rows.map(([g,t])=>g+';'+(1.1*t)).join('\n')+'\n';
 const d={...draft,[file]:scaled},r=runTeachingDemo(d,fixtures);
 assert.equal(r.files.find(x=>x.file===file).origin,'edited_synthetic_fixture');
 near(r.fits[0].fit.tau,275,.01);
 assert.equal(r.physical.pipe[0].inputs.tau,r.fits[0].fit.tau);
 assert.equal(r.l2.result.spec.materials[0].a.tau,r.fits[0].fit.tau);
 assert.equal(r.files.find(x=>x.file==='PEN_A.csv').raw,fixtures['PEN_A.csv']);
});
test('invalid input is not silently repaired, and unbounded L2 runs are rejected',()=>{
 assert.throws(()=>runTeachingDemo({...draft,T:''},fixtures),/Общая температура/);
 assert.throws(()=>runTeachingDemo({...draft,penStrokes:'59'},fixtures),/Число двойных ходов/);
 assert.throws(()=>runTeachingDemo({...draft,'PEN_B.csv':'0;0;0;0\n2;bad;2;3'},fixtures),/PEN_B.csv · Строка 2/);
 assert.throws(()=>runTeachingDemo(draft,fixtures,MAX_STEPS+1),/Учебный L2/);
 assert.throws(()=>createTeachingDraft({}),/Нет встроенного учебного файла/);
});
test('teaching implementation has no persistence transport or work setters',()=>{
 for(const file of ['teaching_demo.mjs','teaching_demo_panel.tsx']){
  const s=readFileSync(new URL(file,dir),'utf8');
  assert.doesNotMatch(s,/\b(?:rpc|fetch|localStorage|sessionStorage|indexedDB)\s*\(/);
  assert.doesNotMatch(s,/from ['"]\.\.\/(?:api|quick_catalog_model)/);
  assert.doesNotMatch(s,/\bonSaveReference\b/);
 }
});
