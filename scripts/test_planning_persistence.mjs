import test from 'node:test';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {planningKey,planningSnapshot,catalogueEvidence,catalogueFingerprints,makePlanningIntent,intentStillMatches,verifiedPlanningProposal,verifiedPlanningReplay} from '../apps/desktop/src/planning_persistence.mjs';

const clone=structuredClone;
function fixture(){
 const bearing={id:'quick-cad-bearing:QA',kind:'bearing',manufacturer:'SKF',designation:'22220 E',family:'spherical',width_kind:'B',construction:'open',dimensions_mm:{bore_mm:100,outer_mm:180,width_mm:46},source_level:'manufacturer_pdf_text',source_url:'QA:catalogue',source_locator:'QA fixture'};
 const housing={id:'quick-cad:QA',kind:'housing',manufacturer:'SKF',designation:'SNL 520-617',family:'split',dimensions_mm:{shaft_mm:100},source_level:'manufacturer_pdf_text',source_url:'QA:catalogue',source_locator:'QA fixture'};
 const grease={name:'QA grease',reference:'QA TDS 1',density:.9,nu40:110,nu100:10};
 const context={shared:{...bearing.dimensions_mm,family:'spherical',rpm:900,temperature_c:70},greaseProfile:grease,selectedBearing:bearing,selectedHousing:housing,node:'split',housing:'split',manualName:'',housingName:'',axialWidth:null,fitConditions:{construction:'open',serviceable:'yes',route:'side',metalCage:'unknown'},manualDgbb:{confirmed:false,brand:''}};
 const catalog={grease:[clone(grease)],revisions:[],shell_gadus_meta:{'QA grease':{edition:'QA 1'}}};
 const nodes=[{kind:'cad',id:'QA',revision:{key:'QA',assets:[{sha256:'a'.repeat(64)}]},bearing:clone(bearing),housing:clone(housing)}];
 const card={id:'Q-SKF-SIDE',revision:'QA revision',kind:'relube_mass',basis:'open:side',unit:'g',source_url:'QA:method',source_location:'QA page'};
 const result={method_id:card.id,kind:card.kind,basis:card.basis,unit:card.unit,source_url:card.source_url,source_location:card.source_location,scope:'formula_only',status:'arithmetic',value:41.4,input:{shared:{outer_mm:180,width_mm:46},params:{}},production_approved:false,applicability_verified:false,report_compatible:false};
 return {context,catalog,nodes,card,result};
}
test('exact catalogue evidence hashes complete revisions and is key-order stable',async()=>{
 const {context,catalog,nodes}=fixture(),e=catalogueEvidence(context,catalog,nodes);
 assert.ok(e);
 const hashes=await catalogueFingerprints(e);
 assert.deepEqual(hashes,{node_revision:createHash('sha256').update(e.node).digest('hex'),grease_revision:createHash('sha256').update(e.grease).digest('hex')});
 const reordered=JSON.parse(planningKey({context,catalog,nodes}));
 assert.deepEqual(catalogueEvidence(reordered.context,reordered.catalog,reordered.nodes),e);
 nodes[0].revision.assets[0].sha256='b'.repeat(64);
 const changed=await catalogueFingerprints(catalogueEvidence(context,catalog,nodes));
 assert.notEqual(changed.node_revision,hashes.node_revision);
 assert.equal(changed.grease_revision,hashes.grease_revision);
 catalog.shell_gadus_meta['QA grease'].edition='QA 2';
 assert.notEqual((await catalogueFingerprints(catalogueEvidence(context,catalog,nodes))).grease_revision,hashes.grease_revision);
});
test('reject ambiguous identity, altered rows, manual geometry and nonexact TDS',()=>{
 const {context,catalog,nodes}=fixture();
 assert.equal(catalogueEvidence(context,null,nodes),null);
 assert.equal(catalogueEvidence(context,catalog,[]),null);
 assert.equal(catalogueEvidence(context,catalog,[...nodes,clone(nodes[0])]),null);
 const changed=clone(nodes);changed[0].bearing.source_locator='other page';
 assert.equal(catalogueEvidence(context,catalog,changed),null);
 for(const edit of [c=>c.shared.width_mm=47,c=>c.manualName='manual',c=>c.selectedBearing=null,c=>c.selectedHousing=null,c=>c.greaseProfile.reference='QA TDS 2',c=>c.fitConditions.construction='sealed',c=>c.fitConditions.serviceable='no',c=>c.selectedBearing.capacity_evidence_url='QA unsupported field']){
  const c=clone(context);edit(c);assert.equal(catalogueEvidence(c,catalog,nodes),null);
 }
 const dup=clone(catalog);dup.revisions=[{id:'revision',kind:'grease',created:'QA',data:clone(context.greaseProfile)}];
 assert.equal(catalogueEvidence(context,dup,nodes),null);
 const user=clone(catalog);user.grease=[];user.revisions=[{id:'rev1',kind:'grease',created:'QA',data:clone(context.greaseProfile)}];
 assert.ok(catalogueEvidence(context,user,nodes));
 user.revisions.push({...user.revisions[0],data:{...context.greaseProfile,density:1}});
 assert.equal(catalogueEvidence(context,user,nodes),null);
});
test('exact standalone source and kit; nominal and generic records remain session-only',()=>{
 const {context,catalog,nodes}=fixture();
 const kit=clone(nodes);kit[0].kind='kit';
 assert.ok(catalogueEvidence(context,catalog,kit));
 const c={...context,node:'bare',housing:'bare',selectedHousing:null};
 const n={...nodes[0],kind:'reference',housing:null};
 assert.ok(catalogueEvidence(c,catalog,[n]));
 n.bearing={...n.bearing,manufacturer:'Базовое исполнение'};
 c.selectedBearing=n.bearing;assert.equal(catalogueEvidence(c,catalog,[n]),null);
});
test('intent and replay require exact current source; preview alone never activates',async()=>{
 const {context,catalog,nodes,card,result}=fixture();
 const hashes=await catalogueFingerprints(catalogueEvidence(context,catalog,nodes));
 const intent=makePlanningIntent('dose',result,card,context,{},hashes);
 assert.ok(intent);assert.equal(intent.value,41.4);
 assert.deepEqual(planningSnapshot({...context,id:'PLAN-AUTO',objectRevision:22}),context);
 assert.equal(intentStillMatches(intent,context,result.input,{},card),true);
 assert.equal(intentStillMatches(intent,{...context,shared:{...context.shared,rpm:901}},result.input,{},card),false);
 assert.equal(intentStillMatches(intent,context,result.input,{width_mm:'other source'},card),false);
 assert.equal(intentStillMatches(intent,context,result.input,{}, {...card,revision:'old'}),false);
 assert.equal(makePlanningIntent('interval',result,card,context,{},hashes),null);
 assert.equal(makePlanningIntent('dose',{...result,report_compatible:true},card,context,{},hashes),null);
 const sha='c'.repeat(64),check={state:'arithmetic_match',reason:'catalogue_and_explicit_confirmation_required',mid:intent.mid,revision:intent.revision,kind:intent.kind,basis:intent.basis,unit:intent.unit,value:intent.value,input:result.input,origins:{},catalogue:hashes};
 const reply={scope:'planning_intent_arithmetic_check_only',source_sha256:sha,catalogue_verified:false,links_activated:false,production_approved:false,applicability_verified:false,report_compatible:false,checks:{dose:check}};
 assert.equal(verifiedPlanningProposal(reply,sha,'dose',intent,hashes),true);
 assert.equal(verifiedPlanningProposal(reply,'d'.repeat(64),'dose',intent,hashes),false);
 assert.equal(verifiedPlanningProposal({...reply,links_activated:true},sha,'dose',intent,hashes),false);
 assert.equal(verifiedPlanningProposal({...reply,checks:{dose:{...check,value:42}}},sha,'dose',intent,hashes),false);
 assert.equal(verifiedPlanningProposal(reply,sha,'dose',intent,{...hashes,node_revision:'e'.repeat(64)}),false);
 assert.equal(verifiedPlanningReplay(result,card,intent),true);
 assert.equal(verifiedPlanningReplay({...result,value:42},card,intent),false);
 assert.equal(verifiedPlanningReplay({...result,source_location:'other page'},card,intent),false);
});

import './test_service_applicability.mjs';
