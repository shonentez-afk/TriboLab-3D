import test from 'node:test';
import assert from 'node:assert/strict';
import GP from '../apps/desktop/src/grease_lab/physics_solver.mjs';
import api from '../apps/desktop/src/grease_lab/study_core.mjs';
import * as L1 from '../apps/desktop/src/grease_lab/engineering.mjs';
import {readinessMap} from '../apps/desktop/src/grease_lab/property_readiness.mjs';
import {publication,publishedProfiles,publishedPoint,publishedCurve} from '../apps/desktop/src/grease_lab/published_profiles.mjs';
import {temperatureSource,temperatureLevels,temperatureSamples,temperatureObservation,temperatureAudit} from '../apps/desktop/src/grease_lab/temperature_observations.mjs';
import {thermalSource,thermalSamples,thermalPoint,thermalPortion} from '../apps/desktop/src/grease_lab/thermal_profiles.mjs';
import {recoveryPresets,recoveryDomain,recoveryAt,recoveryCurve,recoveryStudy,recoveryObservations,recoveryObservation,recoverySourceAudit} from '../apps/desktop/src/grease_lab/rest_recovery.mjs';
import {optionalDecimal,densityPoint,quantities,lineScreen,temperatureDifference} from '../apps/desktop/src/grease_lab/practical_screen.mjs';
import {catalogAssistedLocal} from '../apps/desktop/src/catalog_assistance.mjs';
import {planningProgress,planningPrimary} from '../apps/desktop/src/planning_progress.mjs';
import {planAccepts,planSourceKey,makePlanFact,usablePlanFact,planFieldValue,sessionPlanContext} from '../apps/desktop/src/planning_handoff.mjs';
const near=(x,y,t=1e-9)=>assert.ok(Math.abs(x-y)<=t*Math.max(1,Math.abs(y)),String(x)+' != '+String(y));
const A={name:'A',source:'educational fixture',evidence:'demonstration',a:{T:20,tau:250,K:40,n:.55},b:{T:80,tau:80,K:15,n:.65},rho20:900,beta:.0006,tRec:60,kBreak:.002,residual:.5};
const sample=(nt=24,nz=6)=>({geometry:{R:.05,B:.025,h:.002,nt,nz,pattern:'patch'},conditions:{T:70,rpm:900,tilt:0,traction:.25,swirl:.25,feed:0,drain:0,feedAngle:0},materials:[A,{...A,name:'B'}]});
test('Newtonian film analytic Poiseuille and imposed shear',()=>{let h=.002,F=2000,S=12,mu=2;near(GP.flux(h,F,S,0,mu,1).q,F*h**3/(3*mu)+S*h*h/(2*mu),1e-14)});
test('Bingham zero flux below yield and signed reversal',()=>{assert.equal(GP.flux(.002,1000,0,20,10,1).q,0);near(GP.flux(.002,0,30,20,10,1).q,-GP.flux(.002,0,-30,20,10,1).q,1e-14)});
test('structure relaxation and static thermal solution',()=>{near(GP.structure(.2,0,10,60,.002),1-.8*Math.exp(-10/60));near(GP.thermal(20,5,20,1,60,0,0,10),20+Math.PI)});
test('A/B exact field equality and common clock, prescribed mass',()=>{const s=sample();s.conditions.feed=.00001;s.conditions.drain=.000005;const p=api.createPair(s);for(let i=0;i<40;i++)api.advancePair(p,.025,80);const [a,b]=api.result(p).results;near(a.time_s,1);near(a.time_s,b.time_s);assert.deepEqual(a.thickness_mm,b.thickness_mm);near(a.balance_error_kg,0,1e-12);near(b.balance_error_kg,0,1e-12);near(a.feed_kg,.00001,1e-12);assert.ok(a.thickness_mm.every(h=>h>=0));assert.ok(a.structure>=0&&a.structure<=1)});
test('different material produces difference and failed step rolls back',()=>{const s=sample();s.materials[1]={...A,name:'B',a:{...A.a,tau:100,K:20}};const p=api.createPair(s);api.advancePair(p,.025);assert.notDeepEqual(api.result(p).results[0].thickness_mm,api.result(p).results[1].thickness_mm);const before=JSON.stringify(api.result(p));assert.throws(()=>api.advancePair(p,.1,1));assert.equal(JSON.stringify(api.result(p)),before)});
test('no temperature extrapolation, no null substitution, no oversized grid',()=>{let s=sample();assert.throws(()=>api.createPair({...s,conditions:{...s.conditions,T:90}}));assert.throws(()=>api.createPair({...s,geometry:{...s.geometry,R:null}}));assert.throws(()=>api.createPair({...s,geometry:{...s.geometry,nt:128,nz:32}}));});
test('host mapping keeps zero, null, exact units and sources',()=>{const b={designation:'6205',family:'ball',bore_mm:25,outer_mm:52,width_mm:15,width_kind:'B',reference:'fixture'};const g={name:'QA',nlgi:'2',density:.9,nu40:110,nu100:10,reference:'TDS'};const c=api.fromCalcInput({bearing:b,grease:g,rpm:0,temperature_c:null},'test');assert.equal(c.material.density_kg_m3,900);assert.equal(c.material.density_temperature_C,null);assert.equal(c.operating.rpm,0);assert.equal(c.operating.temperature_C,null);assert.equal(c.operating.load_kN,null);assert.equal(c.material.reference,'TDS')});
test('L1 Walther endpoints, monotonic, kappa and blocked zero rpm',()=>{near(L1.viscosityAt(110,10,40),110);near(L1.viscosityAt(110,10,100),10);assert.ok(L1.viscosityAt(110,10,70)<110);const q={d:25,D:52,rpm:1500,T:70,nu40:110,nu100:10};const r=L1.viscosityAssessment(q);near(r.nu1_mm2_s,4500/Math.sqrt(1500*38.5));near(r.kappa,r.nu_mm2_s/r.nu1_mm2_s);assert.throws(()=>L1.viscosityAssessment({...q,rpm:0}));assert.throws(()=>L1.viscosityAt(110,10,110))});
test('L1 rheology limiting cases and synthetic fit',()=>{near(L1.flowCurve({model:'HB',tau:10,K:2,n:1},5).stress_Pa,20);near(L1.flowCurve({model:'Bingham',tau:10,K:2,n:1},5).stress_Pa,20);near(L1.flowCurve({model:'Casson',tau:0,K:2,n:1},5).stress_Pa,10);const data=[.1,.5,1,5,20,100,500].map(g=>[g,210+31*g**.66]);const r=L1.fitHB(data);near(r.tau,210,1e-6);near(r.K,31,1e-6);near(r.n,.66,1e-6);assert.ok(r.rmse_Pa<1e-5);assert.throws(()=>L1.fitHB([[1,2],[1,3],[1,4],[1,5]]))});
test('L1 pipe HB reduces to Hagen-Poiseuille and Buckingham-Reiner',()=>{const p={radius_m:.005,length_m:2,delta_p_Pa:1e6,tau:0,K:2,n:1};const q=Math.PI*p.radius_m**4*p.delta_p_Pa/(8*p.K*p.length_m);near(L1.pipeHB(p).flow_m3_s,q,1e-13);const a=.4,tau=p.delta_p_Pa*p.radius_m/(2*p.length_m)*a;near(L1.pipeHB({...p,tau}).flow_m3_s,q*(1-4*a/3+a**4/3),1e-13);assert.equal(L1.pipeHB({...p,tau:1e6}).flow_m3_s,0)});
test('L1 density, heat first law and EHL dimensional scaling',()=>{near(L1.densityAt({rho:900,Tref:20,beta:.001,T:70,Tmin:20,Tmax:80,source:'QA'}),900/1.05);const x={T0:20,Ta:20,rpm:60,torque_Nm:1,other_W:0,H_W_K:2,C_J_K:10,seconds:5};const r=L1.thermalBalance(x);near(r.temperature_C,20+Math.PI*(1-Math.exp(-1)));near(r.balance_J,0,1e-10);const e={U:1e-11,G:5000,W:1e-5,k:1,Rx_m:.01,rq1_m:1e-7,rq2_m:1e-7};const f=L1.ehlReference(e);near(L1.ehlReference({...e,Rx_m:.02}).h_min_m,2*f.h_min_m,1e-14);assert.equal(L1.penetrationChange({before:280,after:300,source:'QA'}).delta_01mm,20)});

test('practical screen computes independent values without inventing missing TDS data',()=>{
 const p={d:25,D:52,rpm:1500,T:70,nu40:110,nu100:null,reference:'QA exact TDS',tMin:-20,tMax:120};
 const a=L1.practicalScreen(p);
 near(a.dm_mm,38.5);near(a.speed_mm_rpm,57750);near(a.nu1_mm2_s,4500/Math.sqrt(1500*38.5));
 assert.equal(a.nu_mm2_s,null);assert.equal(a.kappa,null);assert.equal(a.approved,false);
 const t40=L1.practicalScreen({...p,T:40});assert.equal(t40.nu_mm2_s,110);assert.equal(t40.nu_origin,'tds40');near(t40.kappa,110/a.nu1_mm2_s);
 const t100=L1.practicalScreen({...p,T:100,nu40:null,nu100:10});assert.equal(t100.nu_origin,'tds100');near(t100.kappa,10/a.nu1_mm2_s);
 const complete=L1.practicalScreen({...p,nu100:10});const old=L1.viscosityAssessment({...p,nu100:10});near(complete.kappa,old.kappa);near(complete.nu_mm2_s,old.nu_mm2_s);
 const noNode=L1.practicalScreen({...p,d:null,D:null,nu100:10});assert.ok(noNode.nu_mm2_s>0);assert.equal(noNode.nu1_mm2_s,null);assert.equal(noNode.kappa,null);
 const zero=L1.practicalScreen({...p,rpm:0,T:40});assert.equal(zero.speed_mm_rpm,0);assert.equal(zero.nu1_mm2_s,null);assert.equal(zero.kappa,null);
 const invalid=L1.practicalScreen({...p,T:40,nu100:200});assert.equal(invalid.nu_mm2_s,null);
 assert.equal(L1.practicalScreen({...p,T:40,reference:''}).nu_mm2_s,null);
 assert.equal(L1.practicalScreen({...p,T:40,tMin:50}).kappa,null);
});
test('catalog assistance fills verified constants only, never load or another speed',()=>{
 const row={kind:'bearing',manufacturer:'NTN',family:'ball',source_level:'manufacturer_web_text',source_url:'QA exact manufacturer page',construction:'open',metal_cage:true,mass_kg:.2,dynamic_kn:21.6,grease_limit_rpm:11000,mechanical_limit_rpm:15000,oil_limit_rpm:13000,reference_rpm:14000};
 const num=(key,unit)=>({key,type:'number',unit,min:0,max:1e7});
 const life={id:'L-FATIGUE-BASE',enabled:true,local:[num('c','kN'),num('p','kN'),{key:'exponent',type:'choice',options:['ball','roller']}]};
 assert.deepEqual(catalogAssistedLocal(row,life),{c:21.6,exponent:'ball'});
 assert.deepEqual(catalogAssistedLocal({...row,source_level:'prior_reference'},life),{});
 assert.deepEqual(catalogAssistedLocal({...row,family:'thrust'},life),{c:21.6});
 const ntn={id:'T-NTN-MANUAL',enabled:true,local:[num('n_limit','rpm'),num('base_interval','h')]};
 assert.deepEqual(catalogAssistedLocal(row,ntn),{n_limit:11000});
 assert.deepEqual(catalogAssistedLocal({...row,manufacturer:'NSK'},ntn),{});
 assert.deepEqual(catalogAssistedLocal({...row,grease_limit_rpm:null},ntn),{});
 assert.deepEqual(catalogAssistedLocal({...row,construction:'sealed'},ntn),{});
 assert.deepEqual(catalogAssistedLocal(row,{id:'L-NSK-GENERAL',enabled:true,local:[num('nmax','rpm'),num('load_ratio','1')]}),{});
 assert.deepEqual(catalogAssistedLocal(row,{id:'Q-SKF-VOL',enabled:true,local:[num('mass_kg','kg')]}),{mass_kg:.2});
 assert.deepEqual(catalogAssistedLocal(row,{id:'Q-NSK-INIT',enabled:true,local:[num('nmax','rpm')]}),{nmax:11000});
});

const planSpec=(id,keys)=>({id,enabled:true,local:keys.map(k=>({key:k,label:k,type:'number',min:0,max:1e8}))});
const metric=(spec,p,k)=>planningProgress(spec,p).rows.find(x=>x.key===k);
test('independent planning outputs do not require irrelevant or invented inputs',()=>{
 const a=planSpec('PLAN-AUTO',['dose','interval','operating_hours','cartridge','stroke']);
 let p={dose:12,interval:400};
 near(metric(a,p,'feed').value,.03);assert.equal(metric(a,p,'annual').value,null);
 assert.equal(metric(a,p,'cartridge').value,null);assert.equal(metric(a,p,'strokes').value,null);
 assert.equal(metric(a,{...p,operating_hours:0},'annual').value,0);
 near(metric(a,{...p,operating_hours:8000},'annual').value,240);
 near(metric(a,{...p,cartridge:120},'cartridge').value,4000);
 near(metric(a,{dose:12,stroke:1.2},'strokes').value,10);
 assert.equal(metric(a,{...p,interval:0},'feed').value,null);
 assert.equal(metric(a,{...p,dose:0},'feed').value,null);
 assert.equal(metric(a,{...p,cartridge:0},'cartridge').value,null);
 const d=planSpec('PLAN-FEED-DAILY',['dose','interval','operating_hours','cartridge','hours_day']);
 near(metric(d,{...p,hours_day:16},'daily').value,.48);
 near(metric(d,{...p,cartridge:120,hours_day:16},'cartridge_days').value,250);
 assert.equal(metric(d,{...p,hours_day:0},'daily').value,null);
 const w=planSpec('PLAN-WORK',['interval','hours_day','annual_hours','dose','supports','ppr_days']);
 near(metric(w,{interval:600,hours_day:16},'days').value,37.5);
 assert.equal(metric(w,{interval:600,hours_day:16},'ppr_cycles').value,null);
 assert.equal(metric(w,{interval:600,hours_day:16,ppr_days:14},'ppr_cycles').value,2);
 near(metric(w,{interval:600,annual_hours:5000},'operations').value,5000/600);
 near(metric(w,{interval:600,annual_hours:5000,dose:12,supports:2},'annual').value,200);
 assert.equal(metric(w,{interval:600,annual_hours:5000,dose:12,supports:1.5},'annual').value,null);
 const s=planSpec('PLAN-STROKE',['before','after','strokes','dose','tolerance']);
 const c={before:100,after:112,strokes:10};
 near(metric(s,c,'calibration').value,1.2);
 assert.equal(metric(s,c,'strokes').value,null);
 near(metric(s,{...c,dose:12},'strokes').value,10);
 assert.equal(metric(s,{...c,dose:12},'floor_ok').value,null);
 assert.equal(metric(s,{...c,dose:12,tolerance:.1},'floor_ok').value,true);
 assert.equal(metric(s,{...c,dose:13,tolerance:.01},'floor_ok').value,false);
 assert.equal(metric(s,{...c,after:100},'calibration').value,null);
 assert.equal(metric(s,{...c,strokes:1.5},'calibration').value,null);
 assert.equal(planningProgress({...s,enabled:false},c),null);
 assert.equal(planningPrimary('Q-SKF-SIDE'),null);
 assert.equal(planningProgress(a,p).production_approved,false);
});

test('session planning handoff requires same current SKF arithmetic and exact context',()=>{
 const method={id:'Q-SKF-SIDE',name:'SKF side',kind:'relube_mass',unit:'g',basis:'open:side',revision:'qa'};
 const result={method_id:method.id,scope:'formula_only',status:'arithmetic',kind:method.kind,unit:method.unit,basis:method.basis,value:41.4,production_approved:false,applicability_verified:false,report_compatible:false};
 const identity={bearing:'22220 EK',grease:'QA material',node:'split',construction:'open',serviceable:'yes',route:'side'};
 const fact=makePlanFact(result,method,'bearing','ctx1',identity);
 assert.equal(fact?.value,41.4);assert.equal(fact?.key,'dose');
 assert.equal(usablePlanFact(fact,'ctx1',result,method),true);
 assert.equal(usablePlanFact(fact,'ctx2',result,method),false);
 assert.equal(usablePlanFact(fact,'ctx1',{...result,value:41.5},method),false);
 assert.equal(usablePlanFact(fact,'ctx1',result,{...method,revision:'other'}),false);
 assert.equal(usablePlanFact(fact,'ctx1',undefined,method),false);
 assert.equal(makePlanFact({...result,status:'missing_input'},method,'bearing','ctx1',identity),null);
 assert.equal(makePlanFact({...result,unit:'cm3'},method,'bearing','ctx1',identity),null);
 assert.equal(makePlanFact({...result,production_approved:true},method,'bearing','ctx1',identity),null);
 assert.equal(makePlanFact(result,method,'housing','ctx1',identity),null);
 assert.equal(makePlanFact(result,method,'bearing','ctx1',{...identity,route:'ring'}),null);
 assert.equal(makePlanFact(result,method,'bearing','ctx1',{...identity,serviceable:'no'}),null);
 assert.equal(makePlanFact(result,method,'bearing','ctx1',{...identity,selectedConstruction:'sealed'}),null);
 assert.equal(makePlanFact(result,method,'bearing','ctx1',{...identity,grease:''}),null);
 assert.equal(makePlanFact(result,method,'bearing','ctx1',{...identity,node:'multi'}),null);
 for(const id of ['Q-FILL','Q-NKE-W','Q-PURGE','L-NSK-GENERAL','T-NKE-LIFE','PLAN-WORK','T-DUTY','T-SNR'])assert.equal(planSourceKey(id),null);
 const t={...method,id:'T-SKF',kind:'relube_interval',unit:'h',basis:'interval:open:manual'};
 const tr={...result,method_id:t.id,kind:t.kind,unit:t.unit,basis:t.basis,value:600};
 const interval=makePlanFact(tr,t,'bearing','ctx1',identity);assert.equal(interval?.key,'interval');
 const spec={id:'PLAN-AUTO',enabled:true,local:[{key:'dose',type:'number',unit:'g',min:.001,max:100},{key:'interval',type:'number',unit:'h',min:.001,max:10000}]};
 assert.equal(planFieldValue(spec,'dose',null,fact),41.4);
 assert.equal(planFieldValue(spec,'dose',12,fact),null);
 assert.equal(planFieldValue(spec,'dose',0,fact),null);
 assert.equal(planFieldValue(spec,'dose',null,interval),null);
 assert.equal(planFieldValue(spec,'interval',null,interval),600);
 assert.equal(planFieldValue(spec,'dose',null,{...fact,value:101}),null);
 assert.equal(planFieldValue({...spec,id:'PLAN-STROKE'},'interval',null,interval),null);
 assert.equal(planFieldValue({...spec,id:'Q-FILL'},'dose',null,fact),null);
 assert.equal(planAccepts('PLAN-FEED-DAILY','dose'),true);
 assert.equal(planAccepts('PLAN-WORK','interval'),true);
 assert.equal(sessionPlanContext(JSON.stringify(['old',{}])),false);
 assert.equal(sessionPlanContext(JSON.stringify(['old',{sessionPlanning:[fact]}])),true);
});

test('practical lab never guesses temperature, identity, density or missing measurements',()=>{
 const g={name:'QA exact',nlgi:'2',penetration:null,penetration_min:265,penetration_max:295,penetration_standard:'ISO 2137',density:.9,base_oil:'Минеральное',thickener:'Литий',nu40:110,nu100:10,t_min:-20,t_max:100,reference:'QA SDS 15 C'};
 const c={grease:[g],shell_gadus_meta:{[g.name]:{level:'manufacturer_tds_text',density_temperature_c:15,sources:['https://example.invalid/fixture']}}};
 const m={name:g.name,nlgi:g.nlgi,penetration_01mm:null,penetration_min_01mm:265,penetration_max_01mm:295,penetration_standard:g.penetration_standard,density_kg_m3:900,density_temperature_C:null,base_oil:g.base_oil,thickener:g.thickener,nu40_mm2_s:110,nu100_mm2_s:10,t_min_C:-20,t_max_C:100,reference:g.reference};
 const p=densityPoint(m,c);
 assert.equal(p.temperature_C,15);assert.equal(p.origin,'catalog_density');near(p.rho_kg_m3,900);
 assert.equal(densityPoint({...m,reference:'different revision'},c).temperature_C,null);
 assert.equal(densityPoint({...m,density_kg_m3:950},c).temperature_C,null);
 assert.equal(densityPoint({...m,nu40_mm2_s:111},c).temperature_C,null);
 assert.equal(densityPoint(m,{...c,grease:[g,g]}).temperature_C,null);
 assert.equal(densityPoint(m,{...c,shell_gadus_meta:{}}).temperature_C,null);
 assert.equal(densityPoint({...m,density_temperature_C:20},c).temperature_C,20);
 assert.equal(densityPoint({...m,reference:''},c),null);
 assert.equal(densityPoint({...m,density_kg_m3:null},c),null);
 assert.equal(densityPoint(null,c),null);
 near(quantities(p,12,null).volume_cm3,12/.9);
 near(quantities(p,null,20).mass_g,18);
 assert.equal(quantities(p,0,null).volume_cm3,0);
 assert.equal(quantities(p,-1,null).volume_cm3,null);
 assert.deepEqual(quantities(null,12,20),{volume_cm3:null,mass_g:null});
 const line=lineScreen(4,2,null);near(line.volume_cm3,8*Math.PI);assert.equal(line.wall_Pa,null);
 near(lineScreen(4,2,2).wall_Pa,100);assert.equal(lineScreen(4,2,0).wall_Pa,0);
 assert.deepEqual(lineScreen(4,null,2),{volume_cm3:null,wall_Pa:null});
 assert.deepEqual(lineScreen(0,2,2),{volume_cm3:null,wall_Pa:null});
 assert.equal(temperatureDifference(60,20),40);assert.equal(temperatureDifference(20,30),-10);
 assert.equal(temperatureDifference(null,20),null);assert.equal(temperatureDifference(60,null),null);
 assert.deepEqual(optionalDecimal('',0,100),{value:null,issue:null});
 assert.deepEqual(optionalDecimal('0',0,100),{value:0,issue:null});
 assert.deepEqual(optionalDecimal(' 1,25 ',0,100),{value:1.25,issue:null});
 for(const v of ['0x10','NaN','Infinity','12 bar','1e2','-1','101']){assert.equal(optionalDecimal(v,0,100).value,null);assert.ok(optionalDecimal(v,0,100).issue)}
});

test('published grease fits retain source values and never become a material identity',()=>{
 assert.equal(publication.doi,'10.3390/fluids4010006');
 assert.equal(publication.temperature_C,25);assert.equal(publication.license,'CC BY 4.0');
 assert.equal(publication.uncertainty,null);assert.equal(publication.scope,'published_sample_fit_only');
 const rows=[
 ['al-complex','2',130,654,232,.28],
 ['lithium','2',150,448,301,.35],
 ['li-complex','2',160,626,105,.72],
 ['ca-complex','1',150,543,40,.15],
 ['polyurea','2',110,859,47,.20],
 ];
 assert.equal(publishedProfiles.length,5);assert.ok(Object.isFrozen(publishedProfiles));
 for(const [suffix,grade,oil,tau,K,n] of rows){
  const id=publication.id+':'+suffix,p=publishedProfiles.find(x=>x.id===id);
  assert.ok(p&&Object.isFrozen(p));
  assert.deepEqual([p.nlgi,p.base_oil_dynamic_cP_40,p.tau,p.K,p.n],[grade,oil,tau,K,n]);
  for(const key of ['commercial_name','batch','fit_uncertainty','density','beta','tRec','kBreak','residual'])assert.equal(p[key],null);
  assert.equal(p.production_approved,false);assert.equal(p.evidence,'published_fit');
  for(const g of [10,20,50,100]){
   const point=publishedPoint(id,25,g);
   near(point.stress_Pa,tau+K*g**n);near(point.apparent_Pa_s,(tau+K*g**n)/g);
   assert.equal(point.temperature_C,25);assert.equal(point.gamma_s_1,g);assert.equal(point.production_approved,false);
  }
  const curve=publishedCurve(id,25);assert.equal(curve.length,41);assert.equal(curve[0].gamma_s_1,10);assert.equal(curve.at(-1).gamma_s_1,100);
  assert.ok(curve.every((v,i)=>i===0||v.stress_Pa>curve[i-1].stress_Pa&&v.apparent_Pa_s<curve[i-1].apparent_Pa_s));
  for(const T of [null,24.9,40,70,'25'])assert.equal(publishedPoint(id,T,20),null);
  for(const g of [null,0,9.999,100.001,Infinity,NaN,'20'])assert.equal(publishedPoint(id,25,g),null);
  assert.deepEqual(publishedCurve(id,60),[]);
 }
 assert.equal(publishedPoint('Shell Gadus S2 V220 2',25,20),null);
 assert.deepEqual(publishedCurve('SKF LGHP 2',25),[]);
 assert.notEqual(publishedPoint(publication.id+':lithium',25,20).stress_Pa,publishedPoint(publication.id+':polyurea',25,20).stress_Pa);
});

test('multi-temperature published ranges remain separate from unverified fitted model',()=>{
 assert.equal(temperatureSource.doi,'10.3390/lubricants11070299');
 assert.equal(temperatureSource.license,'CC BY 4.0');
 assert.equal(temperatureSource.engine_eligible,false);
 assert.equal(temperatureSource.uncertainty,null);
 assert.deepEqual(temperatureLevels,[-20,20,60,100]);
 const expected=[
 [1,'Mobil SHC 461WT',[[-20,38630.3,72.9,998.98,162.71,.78],[20,14419.5,11.5,104.87,525.55,.15],[60,6466.2,5,94.62,293.92,.17],[100,4919.7,3,47.47,166.18,.26]]],
 [2,'Fuchs 585K plus',[[-20,34044.1,13.3,563.76,943.30,.68],[20,10221.6,7.5,107.90,400.06,.14],[60,4910.2,5.9,46.26,241.85,.22],[100,1630.1,4.4,31.94,149.50,.28]]],
 [3,'Haihua FCL1',[[-20,2108904,57.3,457.52,319.20,.61],[20,9283.6,6.8,69.97,235.62,.20],[60,5680.5,2.3,52.41,133.11,.11],[100,2862.2,.73,47.14,58.38,.13]]],
 ];
 assert.equal(temperatureSamples.length,3);assert.ok(Object.isFrozen(temperatureSamples));
 for(const [sample,label,rows] of expected){
  const id=temperatureSource.id+':sample-'+sample,p=temperatureSamples.find(x=>x.id===id);
  assert.equal(p.label,label);assert.equal(p.batch,null);assert.ok(Object.isFrozen(p.rows));
  assert.equal(p.rows.length,4);
  for(const [T,upper,lower,tau,K,n] of rows){
   const row=temperatureObservation(id,T);
   assert.deepEqual([row.temperature_C,row.reported_upper_Pa_s,row.reported_lower_Pa_s,row.reported_fit.tau,row.reported_fit.K,row.reported_fit.n],[T,upper,lower,tau,K,n]);
   assert.equal(row.evidence,'published_range_summary');assert.equal(row.fit_status,'review_only');assert.equal(row.engine_eligible,false);
   assert.ok(Object.isFrozen(row.reported_fit));
   const a=temperatureAudit(id,T),fit=(tau+K*100**n)/100;
   near(a.fit_at_100_Pa_s,fit);near(a.ratio_to_reported_lower,fit/lower);near(a.relative_difference_pct,(fit/lower-1)*100);
   assert.equal(a.engine_eligible,false);assert.equal(a.production_approved,false);assert.equal(a.scope,'source_consistency_check_only');
   assert.equal(publishedPoint(id,T,50),null);
  }
  for(const T of [-21,-19,0,25,40,59.9,101,NaN,null,'20']){assert.equal(temperatureObservation(id,T),null);assert.equal(temperatureAudit(id,T),null)}
  assert.equal(temperatureObservation(label,20),null);
 }
 assert.equal(temperatureObservation('SKF LGHP 2',60),null);
 assert.ok(temperatureAudit(temperatureSource.id+':sample-2',-20).ratio_to_reported_lower>10);
});

test('published heat capacities at 20 C support only local grease portion arithmetic',()=>{
 assert.equal(thermalSource.doi,'10.1007/s40544-023-0818-7');
 assert.equal(thermalSource.license,'CC BY 4.0');assert.equal(thermalSource.uncertainty,null);
 assert.equal(thermalSource.engine_eligible,false);assert.equal(thermalSource.temperature_C,20);
 const expected=[
 ['C1',2,16.1,240,.9357,.9780,2.106],['C2',2,10.6,240,.8126,.8691,1.948],['C3',2,13,48,.8299,.8734,2],
 ['C4',2,9.5,240,.8639,.9124,1.847],['C5',2,9.7,240,.9481,.9789,2.206],['C6',2,22.8,240,.8609,.9024,2.063],
 ['C7',2,19.6,240,.8498,.9441,1.997],['B1',null,null,null,1.2109,1.2318,2.245],['B2',null,null,null,.9643,.9849,2.012],['B3',null,null,null,.9205,.9414,2.144]];
 assert.equal(thermalSamples.length,10);assert.ok(Object.isFrozen(thermalSamples));
 for(const [sample,nlgi,pct,nu40,rho,rhoTheory,cp] of expected){
  const id=thermalSource.id+':'+sample,p=thermalPoint(id,20);
  assert.ok(Object.isFrozen(p));
  assert.deepEqual([p.nlgi,p.thickener_pct,p.oil_nu40_mm2_s,p.rho_g_cm3,p.theoretical_rho_g_cm3,p.cp_J_g_K],[nlgi,pct,nu40,rho,rhoTheory,cp]);
  near(p.rho_kg_m3,rho*1000);near(p.cp_J_kg_K,cp*1000);
  for(const key of ['commercial_name','batch','uncertainty','conductivity_W_m_K','cp_temperature_model','heat_transfer_W_K'])assert.equal(p[key],null);
  assert.equal(p.engine_eligible,false);assert.equal(p.production_approved,false);
  for(const q of [0,12,100,1000,1e6]){
   const m=thermalPortion(id,20,'mass',q),v=thermalPortion(id,20,'volume',q);
   near(m.mass_g,q);near(m.volume_cm3,q/rho);near(m.capacity_J_K,q*cp);
   near(v.volume_cm3,q);near(v.mass_g,q*rho);near(v.capacity_J_K,q*rho*cp);
   near(v.volumetric_capacity_J_cm3_K,rho*cp);near(m.volumetric_capacity_J_cm3_K,rho*cp);
   assert.equal(m.engine_eligible,false);assert.equal(v.production_approved,false);
   assert.equal(v.scope,'grease_portion_local_heat_capacity');
  }
  for(const bad of [null,undefined,'100',-1,NaN,Infinity,1000001]){
   const q=thermalPortion(id,20,'mass',bad);
   assert.equal(q.capacity_J_K,null);assert.equal(q.volume_cm3,null);assert.equal(q.mass_g,null);
   near(q.volumetric_capacity_J_cm3_K,rho*cp);
  }
  for(const T of [-20,19.99,20.01,25,60,100,null,'20']){
   assert.equal(thermalPoint(id,T),null);assert.equal(thermalPortion(id,T,'mass',100),null);
  }
  assert.equal(thermalPortion(id,20,'dose',100),null);
  assert.equal(publishedPoint(id,25,50),null);assert.equal(temperatureObservation(id,20),null);
  assert.equal(thermalPoint(sample,20),null);
 }
 assert.equal(thermalPoint('Shell Gadus S2 V220 2',20),null);
});

test('zero-shear rest sensitivity reuses L2 equation without a material assignment or calibration',()=>{
 assert.deepEqual(recoveryPresets.map(p=>p.half_time_min),[5,60,480]);
 assert.ok(Object.isFrozen(recoveryPresets));assert.equal(recoveryDomain.max_minutes,1440);
 assert.equal(recoveryDomain.engine_eligible,false);
 for(const p of recoveryPresets){
  const half=recoveryAt(p.id,p.half_time_min);
  near(half.restored_fraction,.5);near(half.tRec_s,p.half_time_min*60/Math.LN2);
  assert.equal(half.scope,'zero_shear_normalized_deficit_only');
  assert.equal(half.evidence,'assumed_sensitivity');assert.equal(half.material_id,null);assert.equal(half.temperature_C,null);
  assert.equal(half.engine_eligible,false);assert.equal(half.production_approved,false);
  for(const t of [0,.001,5,30,60,240,480,1440]){
   const v=recoveryAt(p.id,t);
   near(v.restored_fraction,1-2**(-t/p.half_time_min));near(v.remaining_fraction,2**(-t/p.half_time_min));
   for(const s0 of [0,.2,.6,.95]){
    const s=GP.structure(s0,0,t*60,v.tRec_s,0);
    near((s-s0)/(1-s0),v.restored_fraction);
   }
   assert.ok(v.restored_fraction>=0&&v.restored_fraction<=1);
  }
  for(const t of [-1,1440.01,null,undefined,NaN,Infinity,'60']){
   assert.equal(recoveryAt(p.id,t),null);assert.deepEqual(recoveryCurve(p.id,t),[]);
  }
  const curve=recoveryCurve(p.id,1440);assert.equal(curve.length,61);
  assert.equal(curve[0].minutes,0);assert.equal(curve.at(-1).minutes,1440);
  assert.ok(curve.every((v,i)=>i===0||v.restored_fraction>=curve[i-1].restored_fraction));
  assert.equal(recoveryCurve(p.id,0).length,1);
 }
 assert.equal(recoveryAt('SKF LGHP 2',60),null);
 assert.equal(recoveryAt('Shell Gadus S2 V220 2',60),null);
 assert.deepEqual(recoveryCurve('unknown',60),[]);
 assert.ok(recoveryAt('half-5',60).restored_fraction>recoveryAt('half-60',60).restored_fraction);
 assert.ok(recoveryAt('half-60',60).restored_fraction>recoveryAt('half-480',60).restored_fraction);
});
test('published 3ITT facts and one-exponential diagnostic are not model parameters',()=>{
 assert.equal(recoveryStudy.doi,'10.1007/s11249-014-0390-4');assert.equal(recoveryStudy.temperature_C,28);
 assert.equal(recoveryStudy.observation_kind,'storage_modulus_deficit_recovered');assert.equal(recoveryStudy.engine_eligible,false);
 assert.equal(recoveryStudy.load_duration_min,60);near(recoveryStudy.load_shear_s_1,8.1);
 assert.equal(recoveryStudy.recovery_frequency_Hz,1);near(recoveryStudy.recovery_strain_percent,.09);
 assert.deepEqual(recoveryObservations.map(o=>[o.minutes,o.recovery_percent,o.storage_modulus_Pa]),[[60,24.05,12445.83],[1440,34.92,15763.37]]);
 for(const o of recoveryObservations){
  assert.equal(recoveryObservation(recoveryStudy.id,28,o.minutes),o);assert.ok(Object.isFrozen(o));
  assert.equal(o.engine_eligible,false);assert.equal(recoveryObservation(recoveryStudy.id,60,o.minutes),null);
  assert.equal(recoveryObservation('SN-400',28,o.minutes),null);
  assert.equal(recoveryAt(recoveryStudy.id,o.minutes),null);assert.equal(thermalPoint(recoveryStudy.id,20),null);
  assert.equal(publishedPoint(recoveryStudy.id,25,50),null);
 }
 for(const t of [0,5,30,61,240,1439,1441,null,'60'])assert.equal(recoveryObservation(recoveryStudy.id,28,t),null);
 const a=recoverySourceAudit();near(a.arithmetic_increment_pp,10.87);near(a.reported_increment_percent,11.87);
 for(let i=0;i<2;i++){const o=recoveryObservations[i],p=a.implied[i];near(p.implied_tRec_min,-o.minutes/Math.log1p(-o.recovery_percent/100));near(1-Math.exp(-o.minutes/p.implied_tRec_min),o.recovery_percent/100)}
 assert.ok(a.ratio_of_implied_constants>10);assert.equal(a.calibrated,false);assert.equal(a.engine_eligible,false);assert.equal(a.production_approved,false);
 assert.equal(a.scope,'one_exponential_assumption_check_only');
});

test('property readiness uses exact material and existing independent arithmetic without research substitution',()=>{
 const b={designation:'6205',family:'ball',bore_mm:25,outer_mm:52,width_mm:15,width_kind:'B',reference:'bearing fixture'};
 const a={name:'A',nlgi:'2',density:.9,nu40:110,nu100:10,t_min:-20,t_max:120,reference:'exact A TDS'};
 const c=api.fromCalcInput({bearing:b,grease:a,rpm:1500,temperature_c:60},'QA');
 const second={...c.material,name:'B',density_kg_m3:null,nu40_mm2_s:null,nu100_mm2_s:null,reference:'exact B TDS'};
 const before=JSON.stringify([c,second]),map=readinessMap(c,second,null);
 const task=(s,id)=>s.tasks.find(x=>x.id===id);
 assert.equal(map.approved,false);assert.equal(JSON.stringify([c,second]),before);
 assert.equal(task(map.common,'dm').state,'ready');assert.equal(task(map.common,'nu1').state,'ready');
 assert.equal(task(map.sides[0],'mass-volume').state,'conditional');
 assert.equal(task(map.sides[1],'mass-volume').state,'missing');
 assert.equal(task(map.sides[0],'kappa').state,'conditional');assert.equal(task(map.sides[1],'kappa').state,'missing');
 assert.equal(map.sides[1].properties.find(x=>x.id==='density').value,null);
 assert.equal(task(map.common,'tube-volume').state,'input');
 assert.equal(map.research.length,11);
 assert.equal(readinessMap(c,null,null).sides.length,1);
 assert.equal(task(readinessMap(c,{...second,name:'A'},null).sides[1],'mass-volume').state,'missing');
 const at15={...c,material:{...c.material,density_temperature_C:15}};
 assert.match(readinessMap(at15,null,null).sides[0].properties.find(x=>x.id==='density').detail,/15 °C/);
 const missingMode={...c,operating:{...c.operating,rpm:null,temperature_C:null}};
 assert.equal(task(readinessMap(missingMode,null,null).common,'dm').state,'ready');
 assert.equal(task(readinessMap(missingMode,null,null).common,'nu1').state,'missing');
 assert.equal(task(readinessMap(missingMode,null,null).sides[0],'mass-volume').state,'conditional');
 const stopped={...c,operating:{...c.operating,rpm:0}};
 assert.equal(task(readinessMap(stopped,null,null).common,'speed').state,'ready');
 assert.equal(task(readinessMap(stopped,null,null).common,'nu1').state,'missing');
 const partial={...c,material:{...c.material,nu100_mm2_s:null}};
 assert.equal(task(readinessMap(partial,null,null).sides[0],'nu').state,'missing');
 assert.equal(task(readinessMap({...partial,operating:{...c.operating,temperature_C:40}},null,null).sides[0],'nu').state,'conditional');
 const hot={...c,operating:{...c.operating,temperature_C:130}};
 assert.equal(task(readinessMap(hot,null,null).sides[0],'kappa').state,'outside');
 assert.equal(task(readinessMap(hot,null,null).common,'nu1').state,'ready');
 const noSource={...c,material:{...c.material,reference:''}};
 assert.equal(task(readinessMap(noSource,null,null).sides[0],'nu').state,'missing');
 assert.equal(task(readinessMap(noSource,null,null).sides[0],'mass-volume').state,'missing');
 assert.equal(readinessMap(noSource,null,null).sides[0].properties.find(x=>x.id==='nu40').state,'unverified');
});
