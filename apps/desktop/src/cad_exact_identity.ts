// CAD-only identity. Never modify a calculation input or infer a shaft from
// the bearing bore. All mounted fields must come from an exact OEM kit or
// an explicit, separately confirmed visualization choice.
import type {CalcInput,OEMKit} from './types';
export type CadIdentity={
 manufacturer:string;
 housing:string|null;
 bearing:string;
 family:string;
 construction:string;
 width_kind:string;
 bore_mm:number;
 outer_mm:number;
 width_mm:number;
 adapter:string|null;
 shaft_mm:number|null;
};
const label=(v:string|null)=>v===null?null:v.toUpperCase().replace(/\s+/gu,'');
const positive=(v:unknown):v is number=>typeof v==='number'&&Number.isFinite(v)&&v>0;
const supported=(m:string)=>m==='SKF'||m==='JTEKT';
export function validCadIdentity(v:CadIdentity):boolean{
 if(!supported(v.manufacturer)||!v.bearing.trim()||v.width_kind!=='B'||
    !positive(v.bore_mm)||!positive(v.outer_mm)||!positive(v.width_mm)||v.outer_mm<=v.bore_mm)return false;
 if(v.housing===null)return v.manufacturer==='SKF'&&v.family==='spherical'&&v.construction==='open'&&v.adapter===null&&v.shaft_mm===null;
 if(!v.housing.trim()||!positive(v.shaft_mm))return false;
 if(v.adapter===null&&v.shaft_mm!==v.bore_mm)return false;
 if(v.adapter!==null&&(!v.adapter.trim()||v.shaft_mm>=v.bore_mm))return false;
 return v.manufacturer==='SKF'?v.family==='spherical'&&v.construction==='open':v.family==='ball'&&v.construction==='sealed';
}
export function sameCadIdentity(a:CadIdentity,b:CadIdentity):boolean{
 return validCadIdentity(a)&&validCadIdentity(b)&&a.manufacturer===b.manufacturer&&
  label(a.housing)===label(b.housing)&&label(a.bearing)===label(b.bearing)&&label(a.adapter)===label(b.adapter)&&
  a.family===b.family&&a.construction===b.construction&&a.width_kind===b.width_kind&&
  a.bore_mm===b.bore_mm&&a.outer_mm===b.outer_mm&&a.width_mm===b.width_mm&&a.shaft_mm===b.shaft_mm;
}
export function uniqueCadMatch<T extends CadIdentity>(rows:readonly T[],wanted:CadIdentity|null):T|null{
 if(!wanted)return null;
 const matches=rows.filter(r=>sameCadIdentity(r,wanted));
 return matches.length===1?matches[0]:null;
}
// Current persisted schemas do not have a general manufacturer/shaft field.
// Only an exact source-bound kit may supply that data automatically; a free
// text source reference containing "SKF" or the nominal size is insufficient.
export function identityFromKnownKit(input:CalcInput,kits:readonly OEMKit[]):CadIdentity|null{
 const a=input.assembly,b=input.bearing;
 if(!a||!a.designation.trim()||!a.reference.trim()||!b.reference.trim())return null;
 const candidates=kits.filter(k=>{
  const kb=k.bearing;
  if(!k.id||!supported(k.manufacturer)||a.reference!==k.draft.reference||
    a.family!==k.family||label(a.designation)!==label(k.housing)||
    b.reference!==kb.reference||label(b.designation)!==label(kb.designation)||
    b.family!==kb.family||b.construction!==kb.construction||b.width_kind!==kb.width_kind||
    b.bore_mm!==kb.bore_mm||b.outer_mm!==kb.outer_mm||b.width_mm!==kb.width_mm)return false;
  const r=a.bearing_ref;
  return !r||(r.designation===b.designation&&r.family===b.family&&r.bore_mm===b.bore_mm&&r.outer_mm===b.outer_mm&&r.width_mm===b.width_mm);
 });
 if(candidates.length!==1)return null;
 const k=candidates[0];
 if(b.bore_mm===null||b.outer_mm===null||b.width_mm===null)return null;
 const id:CadIdentity={manufacturer:k.manufacturer,housing:k.housing,bearing:b.designation,family:b.family,
  construction:b.construction,width_kind:b.width_kind,bore_mm:b.bore_mm,outer_mm:b.outer_mm,width_mm:b.width_mm,
  adapter:k.adapter,shaft_mm:k.shaft_mm};
 return validCadIdentity(id)?id:null;
}
