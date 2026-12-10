// Guarded, session-only handoff. No new persisted archive fields.
// Initial coverage deliberately limited to compatible SKF open-bearing routes.
const sources={
 'Q-SKF-SIDE':{key:'dose',kind:'relube_mass',unit:'g',route:'side',basis:'open:side'},
 'Q-SKF-RING':{key:'dose',kind:'relube_mass',unit:'g',route:'ring',basis:'open:ring'},
 'T-SKF':{key:'interval',kind:'relube_interval',unit:'h',basis:'interval:open:manual'},
 'T-SKF-CHECKED':{key:'interval',kind:'relube_interval',unit:'h'},
};
const targets={'PLAN-AUTO':['dose','interval'],'PLAN-FEED-DAILY':['dose','interval'],'PLAN-WORK':['dose','interval'],'PLAN-STROKE':['dose']};
export function planAccepts(mid,key){return (targets[mid]??[]).includes(key)}
export function planSourceKey(mid){return sources[mid]?.key??null}
export function makePlanFact(result,method,scope,context,identity){
 const rule=sources[method?.id];
 if(!rule||!result||result.method_id!==method.id||result.scope!=='formula_only'||result.status!=='arithmetic'||result.production_approved!==false||result.applicability_verified!==false||result.report_compatible!==false)return null;
 if(scope!=='bearing'||result.kind!==rule.kind||method.kind!==rule.kind||result.unit!==rule.unit||method.unit!==rule.unit||rule.basis&&result.basis!==rule.basis||!method.revision||result.basis!==method.basis)return null;
 if(typeof result.value!=='number'||!Number.isFinite(result.value)||result.value<=0)return null;
 if(!identity.bearing||!identity.grease||!['bare','split'].includes(identity.node)||identity.construction==='sealed'||identity.construction==='shielded'||identity.serviceable==='no'||identity.route==='other')return null;
 if(identity.selectedConstruction==='sealed'||identity.selectedConstruction==='shielded')return null;
 if(rule.route&&identity.route!=='unknown'&&identity.route!==rule.route)return null;
 return {mid:method.id,key:rule.key,name:method.name,revision:method.revision,value:result.value,unit:rule.unit,context};
}
export function usablePlanFact(fact,context,currentResult,method){
 return !!fact&&fact.context===context&&currentResult?.method_id===fact.mid&&currentResult.status==='arithmetic'&&currentResult.scope==='formula_only'&&currentResult.value===fact.value&&currentResult.unit===fact.unit&&currentResult.production_approved===false&&currentResult.applicability_verified===false&&currentResult.report_compatible===false&&method?.revision===fact.revision;
}
export function planFieldValue(spec,key,manual,fact){
 if(!spec?.enabled||!planAccepts(spec.id,key)||manual!=null||!fact||fact.key!==key)return null;
 const f=spec.local.find(f=>f.key===key),v=fact.value;
 if(!f||f.type!=='number'||f.unit!==fact.unit||typeof v!=='number'||!Number.isFinite(v)||v<=0||f.min!=null&&v<f.min||f.max!=null&&v>f.max)return null;
 return v;
}
export function sessionPlanContext(context){
 try{const x=JSON.parse(context);return Array.isArray(x)&&!!x.at(-1)?.sessionPlanning}catch{return false}
}
