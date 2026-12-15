// Execute the actual frontend comparison code against real engine reports
// for every method, not mock numerical results or DOM-only assertions.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {build} from '../apps/desktop/node_modules/esbuild/lib/main.js';
const root=resolve(import.meta.dirname,'..');
const {outputFiles}=await build({entryPoints:[resolve(root,'apps/desktop/src/comparison_model.ts')],bundle:true,format:'esm',platform:'node',target:'node22',write:false,logLevel:'silent'});
const {collectComparison,invalidateComparison,comparisonRows}=await import('data:text/javascript;base64,'+Buffer.from(outputFiles[0].text).toString('base64'));
const evidence=JSON.parse(readFileSync(process.argv[2],'utf8')),contract=JSON.parse(readFileSync(resolve(root,'apps/desktop/src/comparison_dependencies.json'),'utf8'));
assert.equal(evidence.cases.length,100);assert.equal(evidence.manual_fields,379);
// Study UI and comparison use the same audited report revision. Test this
// before packaging, not only after reaching the full browser scenario.
const revisionBundle=await build({entryPoints:[resolve(root,'apps/desktop/src/report_revision_policy.ts')],bundle:true,format:'esm',platform:'node',target:'node22',write:false,logLevel:'silent'});
const {currentReportRevision,studyAccess}=await import('data:text/javascript;base64,'+Buffer.from(revisionBundle.outputFiles[0].text).toString('base64'));
assert.equal(currentReportRevision,contract.report_revision);
assert.equal(currentReportRevision,evidence.dev6_pilots[0].report.revision);
assert.deepEqual(studyAccess(currentReportRevision),{current:true,replayable:true});
for(const revision of contract.historical_study_revisions)assert.deepEqual(studyAccess(revision),{current:false,replayable:true});
for(const revision of ['p2-0.2.0-dev3','unknown',''])assert.deepEqual(studyAccess(revision),{current:false,replayable:false});
console.log('Study revision access: current create/import; historical import only; unknown blocked');

// Run the actual draft edit/confirmation functions before launching the GUI.
// A changed base oil must never inherit either a material decision or a
// method approval. Reconfirmation is a separate explicit edit.
const nodeContextBundle=await build({entryPoints:[resolve(root,'apps/desktop/src/node_context.ts')],bundle:true,format:'esm',platform:'node',target:'node22',write:false,logLevel:'silent'});
const {resetMaterialDecisions}=await import('data:text/javascript;base64,'+Buffer.from(nodeContextBundle.outputFiles[0].text).toString('base64'));
const draftEditBundle=await build({entryPoints:[resolve(root,'apps/desktop/src/workspace_ux.ts')],bundle:true,format:'esm',platform:'node',target:'node22',write:false,logLevel:'silent'});
const {editDraft}=await import('data:text/javascript;base64,'+Buffer.from(draftEditBundle.outputFiles[0].text).toString('base64'));
const applyMaterialEdit=(previous,patch)=>editDraft(previous,resetMaterialDecisions(previous,patch));
for(const [beforeOil,afterOil] of [['','Минеральное'],['Минеральное','Синтетическое PAO'],['Синтетическое PAO','Минеральное']]){
 const initial=structuredClone(evidence.dev6_pilots[0].report.input);
 initial.grease.base_oil=beforeOil;
 initial.same_grease=true;initial.grease_compatible=true;
 initial.methods=initial.methods.map(s=>({...s,conditions_confirmed:true}));
 const original=JSON.stringify(initial);
 assert.deepEqual(applyMaterialEdit(initial,{grease:{...initial.grease}}),initial,'no revocation for identical material');
 const changed=applyMaterialEdit(initial,{grease:{...initial.grease,base_oil:afterOil},grease_compatible:true});
 assert.equal(changed.grease.base_oil,afterOil);
 assert.equal(changed.grease_compatible,null);
 assert.equal(changed.same_grease,null);
 assert.ok(changed.methods.every(s=>s.conditions_confirmed===false));
 assert.equal(JSON.stringify(initial),original,'source immutable');
 const confirmed=applyMaterialEdit(changed,{grease_compatible:true});
 assert.equal(confirmed.grease_compatible,true);
 assert.equal(confirmed.same_grease,null);
 assert.ok(confirmed.methods.every(s=>s.conditions_confirmed===false));
}
console.log('Base-oil edit: compatibility and method approval revoked; explicit reconfirmation required PASS');
const clone=structuredClone;
let active=0,blocked=0,checks=0,manual=0;
for(const c of evidence.cases){
 const {card,report:r}=c,id=card.id,original=r.input,serial=JSON.stringify(r);
 const cache=collectComparison({},r,[card]);
 const rows=(input=original,methods=[card],historical=null,cc=cache)=>comparisonRows([id],cc,input,methods,historical);
 if(card.review==='blocked_source'){assert.equal(rows()[0].state,'pending',id);assert.equal(rows()[0].result,undefined);blocked++;continue;}
 active++;
 assert.equal(rows()[0].state,'current',id);assert.deepEqual(rows()[0].result,r.results[0]);
 function stale(mutator,label){
   const next=clone(original);mutator(next);
   const invalid=invalidateComparison(cache,next),row=rows(next,[card],null,invalid)[0];
   assert.equal(row.state,'stale',id+' '+label);assert.equal(row.result,undefined,id+' '+label);
   assert.equal(row.report.sha256,r.sha256);assert.equal(rows(original,[card],null,invalidateComparison(invalid,original))[0].state,'stale',id+' sticky '+label);
   checks++;
 }
 for(const f of c.manual_fields){
   for(const probe of f.probes)stale(n=>{n.methods[0].params[f.field.key]=probe.value},'own '+f.field.key);
   stale(n=>{delete n.methods[0].params[f.field.key]},'missing '+f.field.key);manual++;
 }
 stale(n=>{n.methods[0].conditions_confirmed=!n.methods[0].conditions_confirmed},'confirmation');
 stale(n=>{n.methods=[]},'selection removed');
 const extra=clone(original);extra.methods.push({id:'Synthetic unrelated method',params:{changed:12},conditions_confirmed:false});
 assert.equal(rows(extra,[card],null,invalidateComparison(cache,extra))[0].state,'current',id+' independent selection');
 for(const k of Object.keys(original.bearing))stale(n=>{n.bearing[k]=n.bearing[k]===null?1:null},'bearing '+k);
 for(const k of Object.keys(original.grease))stale(n=>{n.grease[k]=n.grease[k]===null?1:null},'grease '+k);
 for(const k of Object.keys(original.assembly))stale(n=>{n.assembly[k]=n.assembly[k]===null?1:null},'assembly '+k);
 for(const k of ['side_left','ring','seal_left','escape'])stale(n=>{n.assembly.ports[k]={...n.assembly.ports[k],state:n.assembly.ports[k]?.state==='plugged'?'installed':'plugged'}},'port '+k);
 stale(n=>{n.same_grease=!n.same_grease},'same grease');stale(n=>{n.grease_compatible=!n.grease_compatible},'compatible');
 const speed=clone(original);speed.rpm+=1;
 const rpmPilot=Object.hasOwn(contract.pilots,id);
 const rp=rows(speed,[card],null,invalidateComparison(cache,speed))[0];
 assert.equal(rp.state,rpmPilot?'arithmetic':'stale',id+' rpm-only');
 if(rpmPilot)assert.deepEqual(rp.result,r.results[0]);else assert.equal(rp.result,undefined);
 const heat=clone(original);heat.temperature_c+=1;
 const tempPilot=contract.temperature_audit.bounded_old_arithmetic.includes(id);
 const hp=rows(heat,[card],null,invalidateComparison(cache,heat))[0];
 assert.equal(hp.state,tempPilot?'arithmetic':'stale',id+' temperature-only');
 stale(n=>{n.rpm+=1;n.temperature_c+=1},'combined rpm/temp');
 stale(n=>{n.temperature_c=n.grease.t_max+1},'out of range');
 const changedCard={...card,source_location:card.source_location+' / changed'};
 assert.equal(rows(original,[changedCard])[0].state,'stale',id+' source');
 assert.equal(rows(original,[])[0].state,'stale',id+' missing source');
 assert.equal(rows(original,[{...card,review:'blocked_source'}])[0].state,'stale',id+' blocked source');
 const hist=rows(speed,[changedCard],r)[0];
 assert.equal(hist.state,'historical');assert.deepEqual(hist.result,r.results[0]);assert.equal(hist.report.sha256,r.sha256);
 assert.equal(JSON.stringify(r),serial,id+' original report immutable');
}
assert.equal(active,89);assert.equal(blocked,11);assert.equal(manual,379);
// The historical DEV5 audit remains exhaustive. Exercise every added DEV6
// parameter against a real current passport, including optional presence.
assert.equal(evidence.dev6_new_manual_fields,23);
assert.equal(evidence.total_registry_fields,402);
let added=0;
for(const c of evidence.dev6_cases){
 const {card,report:r}=c,id=card.id,original=r.input;
 const cache=collectComparison({},r,[card]);
 const rows=(input,cc)=>comparisonRows([id],cc,input,[card],null);
 assert.equal(rows(original,cache)[0].state,'current',id+' DEV6');
 for(const f of c.manual_fields){
  added++;
  for(const probe of [...f.probes,{remove:true}]){
   const next=clone(original);
   if(probe.remove)delete next.methods[0].params[f.field.key];else next.methods[0].params[f.field.key]=probe.value;
   const invalid=invalidateComparison(cache,next);
   assert.equal(rows(next,invalid)[0].state,'stale',id+' DEV6 '+f.field.key);
   assert.equal(rows(next,invalid)[0].result,undefined);
   assert.equal(rows(original,invalidateComparison(invalid,original))[0].state,'stale');
  }
 }
}
assert.equal(added,23);
assert.equal(evidence.dev6_pilots.length,8);
for(const {card,report:r} of evidence.dev6_pilots){
 const id=card.id,original=r.input,cache=collectComparison({},r,[card]),next=clone(original);
 next.rpm+=1;
 const row=comparisonRows([id],invalidateComparison(cache,next),next,[card],null)[0];
 assert.equal(row.state,'arithmetic',id+' current DEV6 RPM pilot');
 assert.deepEqual(row.result,r.results[0]);
}
console.log('DEV6: all 23 additional fields invalidate own evidence; current RPM pilots retained');
// New presentation projection, using the same actual registry / engine cases.
// The projection must never make hidden fields into a new scientific exemption.
const projected=await build({entryPoints:[resolve(root,'apps/desktop/src/method_input_projection.ts')],bundle:true,format:'esm',platform:'node',target:'node22',write:false,logLevel:'silent'});
const {methodInputs,patchMethodInput}=await import('data:text/javascript;base64,'+Buffer.from(projected.outputFiles[0].text).toString('base64'));
for(const c of evidence.cases){
 const input=clone(c.report.input);input.grease.t_min=null;input.grease.t_max=null;
 const id=c.card.id,fields=methodInputs(c.card,input);
 assert.ok(Array.isArray(fields),id+' known projection');
 assert.equal(new Set(fields.map(f=>f.key)).size,fields.length,id+' duplicate input');
 if(c.card.review==='blocked_source'){assert.deepEqual(fields,[]);continue;}
 for(const [key,groups,ignored] of [
  ['bearing.bore_mm',contract.bearing_audit.dimensions.bore_mm,['not_read']],
  ['bearing.outer_mm',contract.bearing_audit.dimensions.outer_mm,['not_read']],
  ['bearing.width_mm',contract.bearing_audit.dimensions.width_mm,['not_read']],
  ['rpm',contract.rpm_audit.categories,['not_read']],
  ['temperature_c',contract.temperature_audit.categories,['common_guard_only','manual_housing_temperature']],
  ['grease.density',contract.material_audit.density_categories,['not_read']],
 ]){
  const wanted=!ignored.some(category=>groups[category]?.includes(id));
  assert.equal(fields.some(f=>f.key===key),wanted,id+' '+key+' audited visibility');
 }
 for(const f of fields){
  const next={...input,...patchMethodInput(input,f.key,123)};
  const [a,b]=f.key.split('.');
  assert.equal(b?next[a][b]:next[a],123);
  assert.notDeepEqual(next,input,id+' edits through shared context');
 }
}
function keys(id){
 const c=evidence.cases.find(x=>x.card.id===id),input=clone(c.report.input);
 input.grease.t_min=null;input.grease.t_max=null;
 return methodInputs(c.card,input).map(f=>f.key);
}
assert.deepEqual(keys('Q-SKF-SIDE'),['bearing.outer_mm','bearing.width_mm']);
assert.deepEqual(keys('Q-SKF-RING'),['bearing.outer_mm','bearing.width_mm']);
assert.deepEqual(keys('Q-FILL'),['grease.density']);
assert.deepEqual(keys('PLAN-STROKE'),[]);
assert.deepEqual(keys('T-NKE-LIFE'),['bearing.bore_mm','rpm','temperature_c']);
assert.deepEqual(keys('Q-STLE-W'),[]);
const skf=evidence.cases.find(x=>x.card.id==='Q-SKF-SIDE');
const bounded=clone(skf.report.input);bounded.grease.t_max=120;
assert.equal(methodInputs(skf.card,bounded).find(f=>f.key==='temperature_c').role,'guard');
assert.equal(methodInputs({...skf.card,id:'future-method'},bounded),null);
console.log('Method input projection: all 100 cards, direct edit and negative visibility checks PASS');
console.log(JSON.stringify({active,blocked,manual_fields:manual,strict_stale_and_revert_probes:checks,old_arithmetic_rpm:8,old_arithmetic_temperature:2,status:'PASS'}));

// Recovery transport fault tests. The production function is executed, not
// a separate retry implementation; CAS mismatches and invalid input stay errors.
const recBundle=await build({entryPoints:[resolve(root,'apps/desktop/src/draft_recovery_write.ts')],bundle:true,format:'esm',platform:'node',target:'node22',write:false,logLevel:'silent'});
const {writeRecovery,LocalTransportError}=await import('data:text/javascript;base64,'+Buffer.from(recBundle.outputFiles[0].text).toString('base64'));
const rq={expected_sha256:'old',draft:{name:'next'}};
const entry=(sha256,name)=>({sha256,draft:{name}});
function fake(initial,mode){
 let saved=initial,puts=0,reads=0,packs=0;
 const call=async(method,p)=>{
  if(method==='draft.pack'){packs++;assert.deepEqual(p,rq.draft);return {sha256:'wanted',draft:p}}
  if(method==='draft.recovery.get'){reads++;if(mode==='offline')throw new LocalTransportError();return {entry:saved}}
  assert.equal(method,'draft.recovery.put');assert.deepEqual(p,rq);puts++;
  if(mode==='validation')throw Error('invalid input');
  if(mode==='cas')throw Error('CAS conflict');
  if(puts===1&&mode==='before')throw new LocalTransportError();
  if(puts===1&&mode==='after'){saved=entry('wanted','next');throw new LocalTransportError()}
  if(puts===1&&mode==='other'){saved=entry('another','external');throw new LocalTransportError()}
  if(puts===1&&mode==='offline')throw new LocalTransportError();
  if(mode==='both'){if(puts===2)saved=entry('wanted','next');throw new LocalTransportError()}
  assert.equal(saved?.sha256??null,p.expected_sha256);
  saved=entry('wanted','next');return saved;
 };
 return {call,state:()=>({saved,puts,reads,packs})};
}
for(const [mode,puts] of [['normal',1],['before',2],['after',1],['both',2]]){
 const f=fake(entry('old','base'),mode);
 assert.equal((await writeRecovery(f.call,rq)).sha256,'wanted',mode);
 assert.equal(f.state().puts,puts,mode);
}
for(const mode of ['validation','cas']){
 const f=fake(entry('old','base'),mode);
 await assert.rejects(writeRecovery(f.call,rq),mode==='validation'?/invalid input/:/CAS conflict/);
 assert.equal(f.state().puts,1);assert.equal(f.state().reads,0);assert.equal(f.state().packs,0);
}
{
 const f=fake(entry('old','base'),'other');
 await assert.rejects(writeRecovery(f.call,rq),/другим экземпляром/);
 assert.equal(f.state().puts,1);assert.equal(f.state().saved.sha256,'another');
}
{
 const f=fake(entry('old','base'),'offline');
 await assert.rejects(writeRecovery(f.call,rq),LocalTransportError);
 assert.equal(f.state().puts,1);
}
{
 const f=fake(entry('wanted','next'),'normal');
 assert.equal((await writeRecovery(f.call,rq,true)).sha256,'wanted');
 assert.equal(f.state().puts,0);
}
console.log('Draft recovery: normal, dropped request, lost response, replay response loss, CAS, validation, offline and explicit reconciliation PASS');

// Independent G1 mesh and volume helper checks, without WebGL or OEM claims.
const gBundle=await build({entryPoints:[resolve(root,'apps/desktop/src/quick_geometry.ts')],bundle:true,format:'esm',platform:'node',target:'node22',write:false,logLevel:'silent'});
const g=await import('data:text/javascript;base64,'+Buffer.from(gBundle.outputFiles[0].text).toString('base64'));
const THREE=await import('../apps/desktop/node_modules/three/build/three.module.js');
for(const family of Object.keys(g.previewFamilies)){
 const dim={bore_mm:100,outer_mm:180,width_mm:46};assert.equal(g.validPreview(dim.bore_mm,dim.outer_mm,dim.width_mm,family),true);
 const model=new THREE.Group(),inner=new THREE.Group(),rolling=new THREE.Group();model.add(inner,rolling);
 const info=g.buildParametricBearing(model,inner,rolling,dim,family,true,true,true);
 assert.equal(info.rows,['spherical','self_aligning'].includes(family)?2:1);assert.ok(info.count>=4&&info.count<=64);
 let meshes=0;model.traverse(o=>{if(o.geometry){meshes++;assert.ok(o.geometry.attributes.position.array.every(Number.isFinite));o.geometry.dispose();o.material?.dispose()}});assert.ok(meshes>=info.rows*info.count+2);
}
assert.equal(g.validPreview(100,50,20,'ball'),false);assert.equal(g.validPreview(100,180,46,''),false);assert.equal(g.validPreview(100,180,0,'ball'),false);
const vBundle=await build({entryPoints:[resolve(root,'apps/desktop/src/housing_volume_assistant.tsx')],bundle:true,format:'esm',platform:'node',target:'node22',write:false,logLevel:'silent'});
const {housingSegmentVolume}=await import('data:text/javascript;base64,'+Buffer.from(vBundle.outputFiles[0].text).toString('base64'));
assert.equal(housingSegmentVolume({diameter:100,shaft:50,length:20,other:5}),Math.PI*20*(100**2-50**2)/4000-5);
assert.equal(housingSegmentVolume({diameter:50,shaft:100,length:20,other:0}),null);assert.equal(housingSegmentVolume({diameter:100,shaft:50,length:20,other:null}),null);assert.equal(housingSegmentVolume({diameter:100,shaft:50,length:20,other:1e6}),null);
console.log('9 G1 family meshes and cylindrical internal housing volume guard PASS');

// Recommendation is only a triage; every original condition remains intact.
const fitBundle=await build({entryPoints:[resolve(root,'apps/desktop/src/quick_recommendation.ts')],bundle:true,format:'esm',platform:'node',target:'node22',write:false,logLevel:'silent'});
const {assessMethod}=await import('data:text/javascript;base64,'+Buffer.from(fitBundle.outputFiles[0].text).toString('base64'));
const fitCtx={node:'bare',housing:'unknown',family:'spherical',construction:'open',serviceable:'yes',route:'side',metalCage:'yes',operation:'relube',housingRow:null,shared:{outer_mm:180,width_mm:46},local:{}};
const card=(id)=>evidence.cases.find(x=>x.card.id===id).card;
const fields=[{key:'outer_mm',type:'number',label:'D',min:0,max:6000},{key:'width_mm',type:'number',label:'B',min:0,max:3000}];
const sideSpec={id:'Q-SKF-SIDE',enabled:true,shared:fields,local:[],conditions:['source required'],nke_rows:{},scope_info:{object:'bearing',mounting:'bare_or_mounted'}};
assert.equal(assessMethod(card('Q-SKF-SIDE'),sideSpec,fitCtx).state,'candidate');
assert.equal(assessMethod(card('Q-SKF-RING'),{...sideSpec,id:'Q-SKF-RING'},fitCtx).state,'different');
assert.equal(assessMethod(card('Q-SKF-SIDE'),sideSpec,{...fitCtx,construction:'sealed'}).state,'different');
assert.equal(assessMethod(card('Q-SKF-SIDE'),sideSpec,{...fitCtx,route:'unknown'}).state,'clarify');
assert.equal(assessMethod(card('Q-SKF-SIDE'),sideSpec,{...fitCtx,shared:{}}).missing,2);
assert.equal(assessMethod(card('Q-SKF-SIDE'),{...sideSpec,enabled:false},fitCtx).state,'blocked');
assert.deepEqual(assessMethod(card('Q-SKF-SIDE'),sideSpec,fitCtx).unverified,['source required']);
const sensBundle=await build({entryPoints:[resolve(root,'apps/desktop/src/sensitivity_model.ts')],bundle:true,format:'esm',platform:'node',target:'node22',write:false,logLevel:'silent'});
const {sensitivityAxes,sweepRequests,impossibleBearingFill,bearingEnvelope}=await import('data:text/javascript;base64,'+Buffer.from(sensBundle.outputFiles[0].text).toString('base64'));
const sweepBase={id:'Q-SKF-SIDE',shared:{outer_mm:180,width_mm:46},params:{},value:41.4,unit:'g',basis:'open:side',kind:'relube_mass'};
const originalSweep=JSON.stringify(sweepBase);
assert.deepEqual(sensitivityAxes(sideSpec,sweepBase),[],'No geometry sweep in a working calculation');
const axes=sensitivityAxes(sideSpec,sweepBase,true);assert.deepEqual(axes.map(x=>x.key),['outer_mm','width_mm']);
const requests=sweepRequests(sweepBase,axes[0],100,200);assert.equal(requests.length,9);assert.equal(requests[0].request.shared.outer_mm,100);assert.equal(requests.at(-1).request.shared.outer_mm,200);assert.ok(requests.every(x=>x.request.shared.width_mm===46));assert.equal(JSON.stringify(sweepBase),originalSweep);
assert.throws(()=>sweepRequests(sweepBase,axes[0],100,7000));assert.throws(()=>sweepRequests(sweepBase,axes[0],200,100));
assert.equal(bearingEnvelope(25,52,15),Math.PI*15*(52**2-25**2)/4000);assert.equal(impossibleBearingFill({bore_mm:25,outer_mm:52,width_mm:15},200),bearingEnvelope(25,52,15));assert.equal(impossibleBearingFill({bore_mm:25,outer_mm:52,width_mm:15},10),null);assert.equal(impossibleBearingFill({bore_mm:null,outer_mm:52,width_mm:15},200),null);
console.log('Recommendation triage, single-axis immutable requests and envelope sanity PASS');

// User-material choice preserves unknowns and explicit provenance; saved context is not approval.
const qcatBundle=await build({entryPoints:[resolve(root,'apps/desktop/src/quick_catalog_model.ts')],bundle:true,format:'esm',platform:'node',target:'node22',write:false,logLevel:'silent'});
const qc=await import('data:text/javascript;base64,'+Buffer.from(qcatBundle.outputFiles[0].text).toString('base64'));
const sampleGrease={...qc.blankGrease(),name:'QA',reference:'TDS',nlgi:'2',base_oil:'Синтетическое PAO',density:null};
assert.equal(qc.greaseIssue(sampleGrease),null);assert.deepEqual(qc.greaseInputs(sampleGrease),{density:null,base_oil:'Синтетическое'});
const updated=qc.effectiveGrease(sampleGrease,{density:.92,base_oil:'Синтетическое'});
assert.equal(updated.density,.92);assert.equal(updated.base_oil,'Синтетическое PAO');assert.match(updated.reference,/изменена вручную/);assert.equal(sampleGrease.density,null);
assert.equal(qc.effectiveGrease(sampleGrease,{density:null,base_oil:'Синтетическое'}).reference,'TDS');
assert.notEqual(qc.greaseIssue({...sampleGrease,penetration:200}),null);
assert.notEqual(qc.greaseIssue({...sampleGrease,t_min:100,t_max:0}),null);
assert.notEqual(qc.greaseIssue({...sampleGrease,reference:''}),null);
assert.equal(qc.oilCategory('Литиевая'),null);
const refBearing={designation:'QA',family:'tapered',bore_mm:25,outer_mm:52,width_mm:16};
const bound=qc.userBoundBearing({designation:'QA-H',bearing_ref:refBearing,reference:'QA'});
assert.equal(bound.width_kind,'T');assert.equal(bound.dimensions_mm.width_mm,16);assert.equal(bound.construction,undefined);
assert.equal(qc.userBoundBearing({designation:'QA-H',bearing_ref:{...refBearing,outer_mm:20},reference:'QA'}),null);
const ownRows=qc.userReferenceRows({revisions:[{id:'one',kind:'bearing',created:'2026-12-03',data:{...refBearing,width_kind:'T',construction:'unknown',reference:'QA'}}]});
assert.equal(ownRows[0].id,'user:one');assert.equal(ownRows[0].source_level,'user_revision');
console.log('Quick material unknown/override and user catalogue binding PASS');

// Primary-source graphs are not generated from synthetic inputs. Coverage of all
// active fields that explicitly consume graph readings, plus STLE factors.
const chartBundle=await build({entryPoints:[resolve(root,'apps/desktop/src/source_chart_catalog.ts')],bundle:true,format:'esm',platform:'node',target:'node22',write:false,logLevel:'silent'});
const {sourceChartsFor,needsSourceChart}=await import('data:text/javascript;base64,'+Buffer.from(chartBundle.outputFiles[0].text).toString('base64'));
const graphFields=new Set(['base_interval','fb','f10','v_ref','gpf']);
for(const {card:m} of evidence.cases){if(m.review==='blocked_source')continue; if((m.fields??[]).some(f=>graphFields.has(f.key)||(f.key==='c'&&f.unit==='g/mm2')))assert.ok(needsSourceChart(m.id),'Missing original chart: '+m.id);}
assert.equal(needsSourceChart('Q-SKF-SIDE'),false);assert.equal(needsSourceChart('Q-FILL'),false);
assert.equal(sourceChartsFor('PLAN-SNR-PAIR').length,2);assert.equal(sourceChartsFor('T-NTN-MANUAL')[0].review,'page_reviewed');assert.equal(sourceChartsFor('Q-SNR')[0].review,'text_only');assert.equal(sourceChartsFor('T-KLUBER-F10Q')[0].review,'pending');
console.log('OEM source chart coverage and separate review levels PASS');

// Exact source evidence for capacity; no substitute mass from another maker, suffix, or size.
const capacityBundle=await build({entryPoints:[resolve(root,'apps/desktop/src/bearing_capacity_evidence.ts')],bundle:true,format:'esm',platform:'node',target:'node22',write:false,logLevel:'silent'});
const {bearingCapacityEvidence,bearingCapacityForInput}=await import('data:text/javascript;base64,'+Buffer.from(capacityBundle.outputFiles[0].text).toString('base64'));
const dimCap={bore_mm:80,outer_mm:140,width_mm:33};
const exactCap={id:'oem:SKF:22216 EK',kind:'bearing',manufacturer:'SKF',designation:'22216 EK',family:'spherical',width_kind:'B',construction:'open',metal_cage:true,dimensions_mm:dimCap,mass_kg:2.05,source_level:'manufacturer_web_text',source_url:'https://www.skf.com/ng/products/rolling-bearings/roller-bearings/spherical-roller-bearings/productid-22216%20EK'};
const cadCap={...exactCap,id:'quick-cad-bearing:example',source_level:'manufacturer_pdf_text',mass_kg:undefined,metal_cage:undefined};
assert.equal(bearingCapacityEvidence(cadCap,[exactCap],dimCap),exactCap);
assert.equal(bearingCapacityEvidence(cadCap,[exactCap],dimCap,{construction:'open',metalCage:'unknown'}),exactCap);
for(const fit of [{construction:'sealed',metalCage:'yes'},{construction:'unknown',metalCage:'yes'},{construction:'open',metalCage:'no'}])assert.equal(bearingCapacityEvidence(cadCap,[exactCap],dimCap,fit),null);
assert.equal(bearingCapacityForInput(202.09478038524355),202.09);
assert.equal(bearingCapacityForInput(.001),.001);
assert.equal(bearingCapacityEvidence({...cadCap,designation:'22216 E'},[exactCap],dimCap),null);
assert.equal(bearingCapacityEvidence({...cadCap,manufacturer:'NSK'},[exactCap],dimCap),null);
assert.equal(bearingCapacityEvidence(cadCap,[exactCap],{...dimCap,bore_mm:70}),null);
assert.equal(bearingCapacityEvidence({...cadCap,construction:'sealed'},[exactCap],dimCap),null);
assert.equal(bearingCapacityEvidence({...cadCap,source_level:'nominal'},[exactCap],dimCap),null);
assert.equal(bearingCapacityEvidence(cadCap,[{...exactCap,metal_cage:false}],dimCap),null);
assert.equal(bearingCapacityEvidence(cadCap,[exactCap,{...exactCap,mass_kg:2.10}],dimCap),null);
console.log('Exact bearing capacity source matching and conflict guards PASS');


// The browser uses diagnostic HTTP; Windows uses a strict Rust allowlist.
// Every public renderer RPC must be present in both routes, with no wildcard.
const nativeBridge=readFileSync(resolve(root,'apps/desktop/src-tauri/src/main.rs'),'utf8');
const rendererApi=readFileSync(resolve(root,'apps/desktop/src/api.ts'),'utf8');
const allowExpression=nativeBridge.match(/if !matches!\(method,([^)]*)\)\{return Err\("Method not permitted"/);
const routeExpression=rendererApi.match(/const routes:Record<string,string>=\{([^}]+)\};/);
assert.ok(allowExpression,'Missing explicit Rust RPC allowlist');
assert.ok(routeExpression,'Missing renderer route dictionary');
const bridgeMethods=new Set([...allowExpression[1].matchAll(/"([^"]+)"/g)].map(m=>m[1]));
const rendererMethods=new Set([...routeExpression[1].matchAll(/'([^']+)':'\/api\//g)].map(m=>m[1]));
for(const name of ['desktop.hello','report.load','stand.load'])rendererMethods.add(name);
assert.ok(rendererMethods.size>=40,'Renderer RPC inventory unexpectedly incomplete');
for(const op of ['status','get','save','fetch','remove'])assert.ok(rendererMethods.has('source.chart.'+op),'Missing source library RPC: '+op);
assert.deepEqual([...bridgeMethods].sort(),[...rendererMethods].sort(),'Native RPC allowlist differs from renderer routes');
console.log('Native RPC allowlist matches renderer routes: '+bridgeMethods.size+' exact operations PASS');


// The clipping planes intersect in the radial quadrant, through the bearing
// centre even when the displayed housing envelope is asymmetric.
const quarterBundle=await build({entryPoints:[resolve(root,'apps/desktop/src/quarter_cut.ts')],bundle:true,format:'esm',platform:'node',target:'node22',write:false,logLevel:'silent'});
const {bearingQuarterSection,quarterPlaneParameters}=await import('data:text/javascript;base64,'+Buffer.from(quarterBundle.outputFiles[0].text).toString('base64'));
const qGeometry={min:[-.09,-.09,-.023],max:[.09,.09,.023],sizeMm:[180,180,46]};
const qSection=bearingQuarterSection(qGeometry,180,46);
assert.deepEqual(qSection,{axis:'z',center:[0,0,0]});
assert.equal(bearingQuarterSection(qGeometry,180,44),null);
assert.equal(bearingQuarterSection({min:[0,0,0],max:[.1,.1,.1],sizeMm:[100,100,100]},100,100),null);
assert.deepEqual(bearingQuarterSection({min:[-.023,-.09,-.09],max:[.023,.09,.09],sizeMm:[46,180,180]},180,46),{axis:'x',center:[0,0,0]});
const qPlanes=quarterPlaneParameters(qSection,[0,-.05,0],2);
assert.deepEqual(qPlanes,[{normal:[-1,0,0],constant:0},{normal:[0,-1,0],constant:.1}]);
const qClipped=p=>qPlanes.every(v=>v.normal.reduce((a,n,i)=>a+n*p[i],v.constant)<0);
assert.equal(qClipped([.2,.3,0]),true);
for(const p of [[-.2,.3,0],[.2,-.1,0],[-.2,-.1,0]])assert.equal(qClipped(p),false);
console.log('Bearing-centred quarter clipping planes and ambiguity guards PASS');


// The two quantities come from the SAME catalogue row and reference density.
// This derived estimate does not replace the OEM dose or the real cavity.
const houseBundle=await build({entryPoints:[resolve(root,'apps/desktop/src/housing_capacity_evidence.ts')],bundle:true,format:'esm',platform:'node',target:'node22',write:false,logLevel:'silent'});
const {capacityFromPairedFill,housingCapacityEvidence,housingCapacityOrigin,housingCapacityForInput,housingFillPairs}=await import('data:text/javascript;base64,'+Buffer.from(houseBundle.outputFiles[0].text).toString('base64'));
assert.equal(Object.keys(housingFillPairs).length,18);
const hEstimate=capacityFromPairedFill(390,630,.95);
assert.ok(Math.abs(hEstimate.cm3-1263.157894736842)<1e-8);
assert.equal(hEstimate.constantMass,150);
assert.equal(housingCapacityForInput(hEstimate),1263);
for(const [designation,pair] of Object.entries(housingFillPairs)){
 const estimate=capacityFromPairedFill(pair[0],pair[1],.95);
 assert.ok(estimate,designation);
 assert.ok(Math.abs(.95*estimate.cm3*.2+estimate.constantMass-pair[0])<1e-8,designation);
 assert.ok(Math.abs(.95*estimate.cm3*.4+estimate.constantMass-pair[1])<1e-8,designation);
 assert.ok(Math.abs(housingCapacityForInput(estimate)-estimate.cm3)<=.5,designation);
}
assert.equal(.95*hEstimate.cm3*.2+150,390);
assert.equal(.95*hEstimate.cm3*.4+150,630);
for(const [a,b,rho] of [[0,630,.95],[390,390,.95],[390,630,0],[390,800,.95],[390,630,NaN]])assert.equal(capacityFromPairedFill(a,b,rho),null);
const hChoice={key:'SKF:SNL520_617__B22220_EK:TSN520L_SNL520_617_90',kind:'split',manufacturer:'SKF',housing:'SNL 520-617',assembly:'SNL 520-617 + 22220 EK + H 320',housingFamily:'split',bearing:'22220 EK',family:'spherical',construction:'open',width_kind:'B',bore_mm:100,outer_mm:180,width_mm:46,shaft_mm:90,adapter:'H 320',seal:'TSN 520 L',locatingRing:'FRB 12/180',assets:[]};
const hContext={node:'split',housingFamily:'split',bearingName:'22220 EK',bearingManufacturer:'SKF',housingName:'SNL 520-617',housingManufacturer:'SKF',family:'spherical',construction:'open',widthKind:'B',d:100,D:180,B:46,shaft:90,adapter:'H 320',seal:'contact',sealArticle:'TSN 520 L',endCover:'none'};
assert.deepEqual(housingCapacityEvidence(hChoice,hContext),hEstimate);
assert.ok(housingCapacityOrigin(hChoice,hEstimate).includes('m20=390 г, m40=630 г'));
assert.ok(housingCapacityOrigin(hChoice,hEstimate).includes('подставлено 1263 см³'));
for(const patch of [{shaft:100},{d:90},{construction:'sealed'},{construction:'unknown'},{adapter:null},{sealArticle:null},{endCover:'unknown'},{housingManufacturer:'FAG'},{housingName:'SNL 520-617 VU'},{node:'bare'}])assert.equal(housingCapacityEvidence(hChoice,{...hContext,...patch}),null,JSON.stringify(patch));
assert.equal(housingCapacityEvidence({...hChoice,seal:null},{...hContext,sealArticle:null,seal:'none'}),null);
assert.equal(housingCapacityEvidence({...hChoice,housing:'SONL 234-534'},{...hContext,housingName:'SONL 234-534'}),null);
assert.equal(housingCapacityEvidence({...hChoice,housing:'SNL 534'},{...hContext,housingName:'SNL 534'}),null);
assert.notDeepEqual(housingFillPairs['SE 508-607'],[35,60],'Do not mix legacy SNL numbers with SE');
console.log('18 catalogue-based housing estimates, paired mass reconstruction and exact context rejection PASS');

const fetchBundle=await build({entryPoints:[resolve(root,'apps/desktop/src/local_cad_fetch.ts')],bundle:true,format:'esm',platform:'node',target:'node22',write:false,logLevel:'silent'});
const {fetchLocalCad}=await import('data:text/javascript;base64,'+Buffer.from(fetchBundle.outputFiles[0].text).toString('base64'));
let cadAttempts=0;
const cadSignal=new AbortController().signal;
assert.equal((await fetchLocalCad('/local.glb',cadSignal,async()=>{if(++cadAttempts===1)throw new TypeError('transport');return new Response('ok')})).status,200);
assert.equal(cadAttempts,2);
cadAttempts=0;
assert.equal((await fetchLocalCad('/local.glb',cadSignal,async()=>{cadAttempts++;return new Response('',{status:404})})).status,404);
assert.equal(cadAttempts,1);
cadAttempts=0;
await assert.rejects(fetchLocalCad('/local.glb',cadSignal,async()=>{cadAttempts++;throw new TypeError('transport')}),TypeError);
assert.equal(cadAttempts,3);
const abortedCad=new AbortController();abortedCad.abort();
await assert.rejects(fetchLocalCad('/local.glb',abortedCad.signal,async()=>{throw Error('must not fetch')}),{name:'AbortError'});
console.log('Bounded local CAD transport retry PASS');


// Actual GLBs parsed by the existing bounded parser, not fabricated CAD
// volumes. Check that real contour masks exist and share no cells.
const sliceBundle=await build({entryPoints:[resolve(root,'apps/desktop/src/fill_section.js')],bundle:true,format:'esm',platform:'node',target:'node22',write:false,logLevel:'silent'});
const {buildSectionMask,paintCount,sectionPresentation}=await import('data:text/javascript;base64,'+Buffer.from(sliceBundle.outputFiles[0].text).toString('base64'));
const parserBundle=await build({entryPoints:[resolve(root,'apps/desktop/src/cad_reference.ts')],bundle:true,format:'esm',platform:'node',target:'node22',write:false,logLevel:'silent'});
const {parseReferenceGlb}=await import('data:text/javascript;base64,'+Buffer.from(parserBundle.outputFiles[0].text).toString('base64'));
const readCadParts=p=>{const b=readFileSync(resolve(root,'apps/desktop/public',p));return parseReferenceGlb(b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength)).parts};
const fillDgbbParts=readCadParts('open-dgbb/glb/62/DGBB-6205.glb');
const fillSnlParts=['SNL520_617','B22220_EK','SNL520_617__B22220_EK','TSN520L_SNL520_617_90'].flatMap(n=>readCadParts('snl-range/'+n+'.glb'));
const sliceSpec={axis:'z',center:[0,0,0]},fillSpec={d:100,D:180,B:46,shaft:90,fractions:{bearing:30,housing:20}};
const fillDgbb=buildSectionMask(fillDgbbParts,sliceSpec,{d:25,D:52,B:15,shaft:null,fractions:{bearing:30,housing:null}});
const fillSnl=buildSectionMask(fillSnlParts,sliceSpec,fillSpec);
assert.ok(fillDgbb.bearing.length>=20);assert.equal(fillDgbb.housing.length,0);
assert.ok(fillSnl.bearing.length>=20&&fillSnl.housing.length>=20,JSON.stringify([fillSnl.bearing.length,fillSnl.housing.length]));
const bearingCoords=new Set(fillSnl.bearing.map(c=>c.y+','+c.z));
assert.ok(fillSnl.housing.every(c=>!bearingCoords.has(c.y+','+c.z)));
assert.equal(buildSectionMask(fillSnlParts.filter(p=>p.name!=='SealLeft'),sliceSpec,fillSpec).housing.length,0);
assert.equal(buildSectionMask(fillDgbbParts,{axis:'x',center:[0,0,0]},{d:25,D:52,B:15,shaft:null}).bearing.length,0);
for(const cells of [fillDgbb.bearing,fillSnl.bearing,fillSnl.housing]){
 assert.equal(paintCount(cells,null),null);assert.equal(paintCount(cells,101),null);assert.equal(paintCount(cells,0),0);assert.equal(paintCount(cells,100),cells.length);assert.ok(Math.abs(paintCount(cells,30)-cells.length*.3)<=.5);
}
console.log('Reference mesh section masks (not volume): DGBB='+fillDgbb.bearing.length+', SNL bearing='+fillSnl.bearing.length+', housing='+fillSnl.housing.length);


// A detail drawing uses exactly the same known-zone cells and GLB contours.
// It must neither fill unknown zones nor change the estimated volumes.
const fillDetail=sectionPresentation(fillSnl,sliceSpec,fillSpec);
assert.equal(fillDetail.views.length,2);
assert.equal(fillDetail.views[0].cells,fillSnl.bearing.length+fillSnl.housing.length);
assert.equal(fillDetail.views[0].painted,paintCount(fillSnl.bearing,30)+paintCount(fillSnl.housing,20));
assert.equal(fillDetail.views[1].cells,fillSnl.bearing.length);
for(const view of fillDetail.views){
 const b=view.viewBox.split(' ').map(Number);
 assert.ok(b.length===4&&b.every(Number.isFinite)&&b[2]>0&&b[3]>0);
 assert.ok(view.contours.length>0&&view.grease.length>0&&view.empty.length>0);
 assert.equal((view.grease.match(/M/g)??[]).length,view.painted);
 assert.equal((view.empty.match(/M/g)??[]).length,view.cells-view.painted);
}
assert.ok(fillDetail.focus.radius>0&&fillDetail.focus.center.every(Number.isFinite));
assert.equal(sectionPresentation(fillSnl,sliceSpec,{...fillSpec,fractions:{bearing:null,housing:null}}),null);
const justBearing=sectionPresentation(fillSnl,sliceSpec,{...fillSpec,fractions:{bearing:30,housing:null}});
assert.equal(justBearing.views.length,1);
assert.equal(justBearing.views[0].cells,fillSnl.bearing.length);
const allEmpty=sectionPresentation(fillSnl,sliceSpec,{...fillSpec,fractions:{bearing:0,housing:null}});
assert.equal(allEmpty.views[0].grease,'');
const allFull=sectionPresentation(fillSnl,sliceSpec,{...fillSpec,fractions:{bearing:100,housing:null}});
assert.equal(allFull.views[0].empty,'');
console.log('Section focus and enlarged same-contour drawing, 0/100/unknown guards PASS');


// Validate the real kernel-produced JSON on source and native runs.
const cavityBundle=await build({entryPoints:[resolve(root,'apps/desktop/src/cavity_report_model.js')],bundle:true,format:'esm',platform:'node',target:'node22',write:false,logLevel:'silent'});
const {parseCavityReport,makeCavityBinding,sameBinding,cavityTemplate,isStepOrigin,stripStepInputs}=await import('data:text/javascript;base64,'+Buffer.from(cavityBundle.outputFiles[0].text).toString('base64'));
// Pure test fixture for rejection branches; actual report also used in E2E.
const sampleZone={envelope_mm3:1000,occupied_mm3:800,free_mm3:200,free_cm3:.2,occupied_increment_mm3:[600,200],balance_tolerance_mm3:.001,max_step_balance_error_mm3:0,final_balance_error_mm3:0,max_residual_intersection_mm3:0};
const sampleFile={name:'part.step',bytes:100,sha256:'a'.repeat(64),solids:1,roots:1,bounds_mm:[0,0,0,10,10,10]};
const bareBinding=makeCavityBinding({node:'bare',housingFamily:'bare',bearingName:'QA STEP RING',bearingManufacturer:null,housingName:'',housingManufacturer:null,family:'ball',construction:'open',widthKind:'B',d:10,D:25.4,B:25.4},null,null,null,'unknown','');
assert.ok(bareBinding);
const sample={schema:'tribolab-cavity-report/1',algorithm:'closed B-rep envelopes minus sequential occupied solid union',context:'Synthetic QA',source:'QA',author:'QA',license:'CC0-1.0',local_rights_declared:true,common_coordinates_declared:true,boundaries_declared:true,components_declared:true,physical_confirmation_required:true,geometry_verified_for_oem:false,production_approved:false,auto_apply_allowed:false,kernel:{package:'cadquery-ocp-novtk',version:'7.8.1.1.post1',transfer_unit:'mm',triangulation:false,boolean_api:'BOPAlgo_BOP',warnings_rejected:true},calculator_binding:bareBinding,input_files:{occupants:{...sampleFile,name:'metal.step',solids:2},bearing:sampleFile},zones:{bearing:sampleZone},total_free_cm3:.2,zone_overlap_mm3:0,zone_overlap_tolerance_mm3:0};
assert.equal(parseCavityReport(sample).zones.bearing.free_cm3,.2);
assert.ok(sameBinding(parseCavityReport(sample).calculator_binding,bareBinding));
assert.equal(sameBinding(bareBinding,{...bareBinding,D:26}),false);
assert.equal(sameBinding(bareBinding,null),false);
assert.equal(parseCavityReport({...sample,calculator_binding:undefined}).calculator_binding,null);
assert.equal(cavityTemplate(bareBinding).local_rights,false);
for(const patch of [{production_approved:true},{total_free_cm3:200},{zone_overlap_mm3:1},{zones:{bearing:{...sampleZone,free_cm3:200}}},{zones:{bearing:{...sampleZone,max_residual_intersection_mm3:10}}},{input_files:{...sample.input_files,bearing:{...sampleFile,sha256:'bad'}}},{calculator_binding:{...bareBinding,construction:'sealed'}}])assert.throws(()=>parseCavityReport({...sample,...patch}));
const origin='Подшипник: STEP отчёт (локальный, не утверждён); test';
assert.equal(isStepOrigin(origin),true);
assert.deepEqual(stripStepInputs({m:{capacity:4,density:.9}},{m:{capacity:origin,density:'manual'}}),{local:{m:{density:.9}},origins:{m:{density:'manual'}}});
console.log('STEP report integrity, identity, tampering and stale input guards PASS');
