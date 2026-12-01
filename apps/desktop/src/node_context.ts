import type {Assembly,Bearing,BearingRef,CalcInput} from './types';
import {sameValue} from './workspace_ux';

// Exact identity uses the same five fields checked by Python check_context.
// A text search never constitutes an identity match or a route confirmation.
const families=new Set(['ball','angular','self_aligning','cylindrical','spherical','tapered','needle','thrust']);
export function bearingReference(b:Bearing):BearingRef|null{
  const {designation,family,bore_mm,outer_mm,width_mm}=b;
  if(!designation.trim()||designation.length>100||!families.has(family)||bore_mm==null||outer_mm==null||width_mm==null||
     ![bore_mm,outer_mm,width_mm].every(Number.isFinite)||bore_mm<=0||outer_mm<=bore_mm||width_mm<=0||
     bore_mm>5000||outer_mm>6000||width_mm>3000||b.width_kind!==(family==='tapered'?'T':family==='thrust'?'H':'B'))return null;
  return {designation,family,bore_mm,outer_mm,width_mm};
}
export function assemblyBinding(a:Assembly,b:Bearing):'matching'|'unbound'|'mismatch'{
  if(!a.bearing_ref)return 'unbound';
  const ref=bearingReference(b);
  return ref&&sameValue(ref,a.bearing_ref)?'matching':'mismatch';
}
export function canTransferVolumes(a:Assembly,b:Bearing):boolean{
  return a.family!=='unknown'&&a.origin!=='unknown'&&!!a.reference.trim()&&assemblyBinding(a,b)==='matching';
}
// Changing bearing/material/assembly may change actual factory grease and
// compatibility. Never carry the previous tri-state decisions automatically.
// Method confirmations are handled independently by editDraft.
export function resetMaterialDecisions(previous:CalcInput,patch:Partial<CalcInput>):Partial<CalcInput>{
  const next={...previous,...patch};
  if(!sameValue(previous.bearing,next.bearing)||!sameValue(previous.grease,next.grease)||!sameValue(previous.assembly,next.assembly)){
    return {...patch,same_grease:null,grease_compatible:null};
  }
  return patch;
}
// Only a search key. Do not normalize the stored designation, suffix or identity.
export function searchKey(s:string):string{
  return s.toLocaleLowerCase('ru-RU').replace(/[‐‑‒–—−]/g,'-').replace(/\s+/gu,'');
}
