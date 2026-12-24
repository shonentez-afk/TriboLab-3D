// Persistent planning evidence is an intention, not a result or approval.
// No name-only, size-only or "closest catalogue row" matching.
const sourceRules={
 'Q-SKF-SIDE':['dose','relube_mass','open:side','g'],
 'Q-SKF-RING':['dose','relube_mass','open:ring','g'],
 'T-SKF':['interval','relube_interval','interval:open:manual','h'],
 'T-SKF-CHECKED':['interval','relube_interval','T-SKF-CHECKED','h']
};
const contextKeys=['shared','greaseProfile','selectedBearing','selectedHousing','node','housing','manualName','housingName','axialWidth','fitConditions','manualDgbb'];
// Match the existing strict PlanningReferenceSnapshot schema. Do not silently
// remove extra evidence: a source outside this subset stays session-only.
const referenceKeys=new Set('id kind manufacturer designation family dimensions_mm width_kind mass_kg insert_mass_kg unit_mass_kg dynamic_kn static_kn grease_limit_rpm oil_limit_rpm mechanical_limit_rpm reference_rpm construction metal_cage insert_designation adapter housing_style source_url source_locator source_level checked note manual_url quantities user_assembly'.split(' '));
const hex=v=>typeof v==='string'&&/^[0-9a-f]{64}$/.test(v);
const positive=v=>typeof v==='number'&&Number.isFinite(v)&&v>0;
const record=v=>v!==null&&typeof v==='object'&&!Array.isArray(v);
export function planningKey(value){
 return JSON.stringify(value,(_k,v)=>record(v)?Object.fromEntries(Object.keys(v).sort().map(k=>[k,v[k]])):v);
}
const same=(a,b)=>planningKey(a)===planningKey(b);
export function planningSnapshot(draft){
 return Object.fromEntries(contextKeys.map(k=>[k,draft[k]]));
}
function referenceSupported(row){
 return record(row)&&Object.keys(row).every(k=>referenceKeys.has(k)||row[k]===undefined)&&
  typeof row.source_url==='string'&&!!row.source_url.trim()&&typeof row.source_locator==='string'&&!!row.source_locator.trim();
}
export function catalogueEvidence(context,catalogue,nodes){
 if(!catalogue||!context?.greaseProfile||!referenceSupported(context.selectedBearing))return null;
 const b=context.selectedBearing,h=context.selectedHousing,g=context.greaseProfile,s=context.shared,fit=context.fitConditions;
 if(!fit||!context.manualDgbb||!s||context.manualName||context.housingName||context.axialWidth!=null)return null;
 if(!((context.node==='bare'&&context.housing==='bare'&&h===null)||(context.node==='split'&&context.housing==='split'&&referenceSupported(h))))return null;
 if(b.kind!=='bearing'||b.width_kind!=='B'||b.construction==='sealed'||b.construction==='shielded'||fit.construction==='sealed'||fit.construction==='shielded'||fit.serviceable==='no'||fit.route==='other')return null;
 if(s.family!==b.family||!['bore_mm','outer_mm','width_mm'].every(k=>positive(s[k])&&s[k]===b.dimensions_mm?.[k])||s.outer_mm<=s.bore_mm)return null;
 // Count by exact identifiers BEFORE comparing snapshots. A duplicated
 // identifier cannot certify one of two different live revisions.
 const matches=nodes.filter(n=>n.bearing?.id===b.id&&(n.housing?.id??null)===(h?.id??null));
 if(matches.length!==1)return null;
 const n=matches[0];
 if(!['cad','kit','dgbb','reference'].includes(n.kind)||!n.id||!n.revision||!same(n.bearing,b)||!same(n.housing,h))return null;
 if((n.kind==='reference'||n.kind==='dgbb')&&(!['manufacturer_pdf_text','manufacturer_web_text'].includes(b.source_level)||b.manufacturer==='Базовое исполнение'||b.manufacturer==='Стандартный размер'||!b.manufacturer.trim()))return null;
 if(!g.name?.trim()||!g.reference?.trim())return null;
 const materials=[
  ...(catalogue.grease??[]).map(profile=>({kind:'builtin',profile,meta:catalogue.shell_gadus_meta?.[profile.name]??null})),
  ...(catalogue.revisions??[]).filter(r=>r.kind==='grease').map(r=>({kind:'revision',id:r.id,created:r.created,profile:r.data}))
 ].filter(r=>same(r.profile,g));
 if(materials.length!==1)return null;
 const m=materials[0];
 // A duplicated user revision ID is ambiguous even if only one copy matches.
 if(m.kind==='revision'&&(catalogue.revisions??[]).filter(r=>r.id===m.id).length!==1)return null;
 return {node:planningKey({kind:n.kind,id:n.id,revision:n.revision,bearing:n.bearing,housing:n.housing}),grease:planningKey(m)};
}
export async function catalogueFingerprints(evidence){
 if(!evidence||!globalThis.crypto?.subtle)return null;
 async function digest(value){
  const bytes=new Uint8Array(await globalThis.crypto.subtle.digest('SHA-256',new TextEncoder().encode(value)));
  return Array.from(bytes,b=>b.toString(16).padStart(2,'0')).join('');
 }
 return {node_revision:await digest(evidence.node),grease_revision:await digest(evidence.grease)};
}
function exactResult(result,card){
 const rule=sourceRules[card?.id];
 return !!rule&&result?.method_id===card.id&&result.scope==='formula_only'&&result.status==='arithmetic'&&
  result.production_approved===false&&result.applicability_verified===false&&result.report_compatible===false&&
  [result.kind,result.basis,result.unit].every((v,i)=>v===rule[i+1])&&
  [card.kind,card.basis,card.unit].every((v,i)=>v===rule[i+1])&&positive(result.value)&&
  typeof card.revision==='string'&&!!card.revision&&result.source_url===card.source_url&&result.source_location===card.source_location&&
  record(result.input?.shared)&&record(result.input?.params);
}
function serviceIdentityMatches(mid,context){
 const fit=context?.fitConditions,b=context?.selectedBearing;
 return !!fit&&['bare','split'].includes(context.node)&&fit.construction==='open'&&fit.serviceable==='yes'&&['side','ring'].includes(fit.route)&&
  !['sealed','shielded'].includes(b?.construction)&&!!(b?.designation||context.manualName)?.trim()&&!!context.greaseProfile?.name?.trim()&&
  (mid!=='Q-SKF-SIDE'||fit.route==='side')&&(mid!=='Q-SKF-RING'||fit.route==='ring');
}
export function makePlanningIntent(key,result,card,context,origins,fingerprints){
 if(!exactResult(result,card)||!serviceIdentityMatches(card.id,context)||sourceRules[card.id][0]!==key||!hex(fingerprints?.node_revision)||!hex(fingerprints?.grease_revision))return null;
 return structuredClone({mid:card.id,revision:card.revision,kind:result.kind,basis:result.basis,unit:result.unit,value:result.value,
  shared:result.input.shared,params:result.input.params,origins:origins??{},source_url:result.source_url,source_location:result.source_location,
  context,catalogue:fingerprints});
}
export function intentStillMatches(intent,context,request,origins,card){
 if(!intent||!request||!card||intent.mid!==card.id||!sourceRules[intent.mid]||!serviceIdentityMatches(intent.mid,context))return false;
 return same(intent.context,context)&&same(intent.shared,request.shared)&&same(intent.params,request.params)&&same(intent.origins,origins??{})&&
  ['revision','kind','basis','unit','source_url','source_location'].every(k=>intent[k]===card[k]);
}
export function verifiedPlanningProposal(reply,sha,key,intent,fingerprints){
 if(!intent||!fingerprints||!same(intent.catalogue,fingerprints)||sourceRules[intent.mid]?.[0]!==key)return false;
 if(reply?.scope!=='planning_intent_arithmetic_check_only'||reply.source_sha256!==sha||
  !['catalogue_verified','links_activated','production_approved','applicability_verified','report_compatible'].every(k=>reply[k]===false))return false;
 const c=reply.checks?.[key];
 return c?.state==='arithmetic_match'&&c.reason==='catalogue_and_explicit_confirmation_required'&&
  ['mid','revision','kind','basis','unit','value'].every(k=>c[k]===intent[k])&&
  same(c.input,{shared:intent.shared,params:intent.params})&&same(c.origins,intent.origins)&&same(c.catalogue,fingerprints);
}
export function verifiedPlanningReplay(result,card,intent){
 return exactResult(result,card)&&card.id===intent.mid&&card.revision===intent.revision&&
  ['kind','basis','unit','value','source_url','source_location'].every(k=>result[k]===intent[k])&&
  same(result.input,{shared:intent.shared,params:intent.params});
}

