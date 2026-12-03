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

/** Exact catalog choices for the quick calculator. All shaft and adapter data
 * originate in an explicit catalog combination, never in the calculation bore.
 * An incomplete manual context may OFFER a choice, but must not auto-select it.
 */
export type CadAsset={directory:'mounted-cad'|'snl-range';file:string;bytes:number;sha256:string;source:string;role:'housing'|'bearing'|'mount'|'seal'};
type MountedAsset={name:string;bytes:number;sha256:string;source:string};
type RangeAsset={id:string;file:string;bytes:number;sha256:string;source:string};
export type MountedRegistry={housings:{id:string;family:string;asset:MountedAsset;combinations:{assembly:string;bearing:string;adapter:string|null;shaft_diameter_mm:number;nominal_insert_bore_mm:number;insert_outer_mm:number;insert_width_mm:number;required_width_kind:string;catalogue_support:string}[]}[];inserts:Record<string,MountedAsset>};
export type RangeRegistry={bearings:(RangeAsset&{bearing:string;d:number;D:number;B:number;bore:string})[];housings:(RangeAsset&{designation:string;kind:string})[];pairs:(RangeAsset&{housing:string;bearing:string;housingId:string;bearingId:string;adapter:string|null;shaft:number;frb:string;sealId:string|null})[];seals:(RangeAsset&{article:string;shaft:number})[]};
export type QuickCadChoice=CadIdentity&{key:string;kind:'bearing'|'insert'|'split';housingFamily:string;assembly:string|null;seal:string|null;locatingRing:string|null;assets:CadAsset[]};
export type QuickCadContext={node:string;housingFamily:string;bearingName:string;bearingManufacturer:string|null;housingName:string;housingManufacturer:string|null;family:string;construction:string;widthKind:string;d:number|null;D:number|null;B:number|null;shaft?:number|null;adapter?:string|null;seal?:string;sealArticle?:string|null;endCover?:string};
function asset(directory:CadAsset['directory'],file:string,r:{bytes:number;sha256:string;source:string},role:CadAsset['role']):CadAsset{
 return {directory,file,bytes:r.bytes,sha256:r.sha256,source:r.source,role};
}
function validAsset(a:CadAsset){return /^[A-Z0-9_]+\.glb$/.test(a.file)&&Number.isSafeInteger(a.bytes)&&a.bytes>0&&a.bytes<=16*1024*1024&&/^[0-9a-f]{64}$/.test(a.sha256)&&!!a.source.trim();}
const maker=(v:string|null):string|null=>{
 if(v===null||!v.trim())return null;
 const n=label(v);
 return n==='KOYO'||n==='JTEKT/KOYO'||n==='JTEKT(KOYO)'?'JTEKT':n;
};
export function buildQuickCadChoices(m:MountedRegistry,r:RangeRegistry):QuickCadChoice[]{
 const out:QuickCadChoice[]=[];
 const add=(choice:QuickCadChoice)=>{if(validCadIdentity(choice)&&choice.assets.length&&choice.assets.every(validAsset))out.push(choice);};
 for(const h of m.housings)for(const c of h.combinations){
  const b=m.inserts[c.bearing];
  if(!b||c.required_width_kind!=='B'||!['catalog_table','catalog_example'].includes(c.catalogue_support))continue;
  add({key:'JTEKT:'+h.id+':'+c.assembly+':'+(c.adapter??'direct')+':'+c.shaft_diameter_mm,kind:'insert',manufacturer:'JTEKT',housing:h.id,assembly:c.assembly,housingFamily:h.family,bearing:c.bearing,family:'ball',construction:'sealed',width_kind:'B',bore_mm:c.nominal_insert_bore_mm,outer_mm:c.insert_outer_mm,width_mm:c.insert_width_mm,adapter:c.adapter,shaft_mm:c.shaft_diameter_mm,seal:null,locatingRing:null,assets:[asset('mounted-cad',h.asset.name,h.asset,'housing'),asset('mounted-cad',b.name,b,'bearing')]});
 }
 const bearing=(b:RangeRegistry['bearings'][number]):CadIdentity=>({manufacturer:'SKF',housing:null,bearing:b.bearing,family:'spherical',construction:'open',width_kind:'B',bore_mm:b.d,outer_mm:b.D,width_mm:b.B,adapter:null,shaft_mm:null});
 for(const b of r.bearings){
  if(!['cylindrical','taper_1_12'].includes(b.bore))continue;
  add({...bearing(b),key:'SKF:'+b.id,kind:'bearing',housingFamily:'bare',assembly:null,seal:null,locatingRing:null,assets:[asset('snl-range',b.file,b,'bearing')]});
 }
 for(const p of r.pairs){
  const bearings=r.bearings.filter(b=>b.id===p.bearingId&&label(b.bearing)===label(p.bearing));
  const housings=r.housings.filter(h=>h.id===p.housingId&&label(h.designation)===label(p.housing)&&h.kind==='grease');
  if(bearings.length!==1||housings.length!==1)continue;
  const b=bearings[0],h=housings[0];
  if(!(b.bore==='cylindrical'&&p.adapter===null&&p.shaft===b.d||b.bore==='taper_1_12'&&p.adapter!==null&&p.shaft<b.d))continue;
  const base:QuickCadChoice={...bearing(b),key:'SKF:'+p.id+':none',kind:'split',housing:h.designation,assembly:h.designation+' + '+b.bearing+(p.adapter?' + '+p.adapter:''),housingFamily:'split',adapter:p.adapter,shaft_mm:p.shaft,seal:null,locatingRing:p.frb,assets:[asset('snl-range',h.file,h,'housing'),asset('snl-range',b.file,b,'bearing'),asset('snl-range',p.file,p,'mount')]};
  add(base);
  if(p.sealId){
   const seals=r.seals.filter(s=>s.id===p.sealId&&s.shaft===p.shaft);
   if(seals.length===1){const s=seals[0];add({...base,key:'SKF:'+p.id+':'+s.id,seal:s.article,assets:[...base.assets,asset('snl-range',s.file,s,'seal')]});}
  }
 }
 const counts=new Map<string,number>();
 for(const c of out)counts.set(c.key,(counts.get(c.key)??0)+1);
 return out.filter(c=>counts.get(c.key)===1);
}
export function availableQuickCadChoices(rows:readonly QuickCadChoice[],q:QuickCadContext):QuickCadChoice[]{
 if(!q.bearingName.trim()||q.widthKind!=='B'||!positive(q.d)||!positive(q.D)||!positive(q.B)||q.D<=q.d)return [];
 if(!['bare','split','insert','custom'].includes(q.node)||q.endCover&& !['none','unknown'].includes(q.endCover))return [];
 const bm=maker(q.bearingManufacturer),hm=maker(q.housingManufacturer);
 return rows.filter(c=>{
  if(!validCadIdentity(c)||label(c.bearing)!==label(q.bearingName)||c.family!==q.family||
   (q.construction!=='unknown'&&q.construction!==c.construction)||c.bore_mm!==q.d||c.outer_mm!==q.D||c.width_mm!==q.B||bm!==null&&c.manufacturer!==bm)return false;
  if(q.node==='bare')return c.kind==='bearing'&&c.housing===null&&q.shaft==null&&q.adapter==null&&!q.housingName.trim();
  if(c.kind==='bearing'||c.housingFamily!==q.housingFamily||q.node==='split'&&c.kind!=='split'||q.node==='insert'&&c.kind!=='insert'||hm!==null&&c.manufacturer!==hm)return false;
  if(q.housingName.trim()){
   const names=[c.housing,c.assembly,c.housing&&c.adapter?c.housing+'+'+c.adapter:null,c.assembly&&c.kind==='insert'&&c.adapter?c.assembly+'+'+c.adapter:null];
   if(!names.some(n=>n!==null&&label(n)===label(q.housingName)))return false;
  }
  if(q.shaft!=null&&c.shaft_mm!==q.shaft||q.adapter!==undefined&&label(c.adapter)!==label(q.adapter))return false;
  if(q.sealArticle!==undefined&&label(q.sealArticle)!==label(c.seal))return false;
  if(q.seal&&q.seal!=='unknown'){
   if(q.seal==='none'&&c.seal!==null)return false;
   if(q.seal==='contact'&&c.seal===null)return false;
   if(!['none','contact'].includes(q.seal))return false;
  }
  return true;
 });
}
export function explicitQuickCadChoice(rows:readonly QuickCadChoice[],q:QuickCadContext,key:string):QuickCadChoice|null{
 const exact=availableQuickCadChoices(rows,q).filter(c=>c.key===key);
 return exact.length===1?exact[0]:null;
}
export function automaticQuickCadChoice(rows:readonly QuickCadChoice[],q:QuickCadContext):QuickCadChoice|null{
 if(maker(q.bearingManufacturer)===null||q.construction==='unknown')return null;
 if(q.node!=='bare'&&(!q.housingName.trim()||maker(q.housingManufacturer)===null||!positive(q.shaft)||q.adapter===undefined||
    !(q.seal==='none'||!!q.sealArticle)||q.endCover!=='none'))return null;
 const exact=availableQuickCadChoices(rows,q);
 return exact.length===1?exact[0]:null;
}
