import type {FieldSpec,Param} from './types';
export const generalFill=(mid:string)=>mid==='Q-ASSEMBLY-FILL'||mid==='Q-RENEW-ASSEMBLY';
export const detailZoneKeys=['housing_left','housing_right','seal_left','seal_right'].flatMap(z=>[z+'_volume',z+'_fraction']);
export const detailFillKeys=new Set([...detailZoneKeys,'zones_reference','zones_confirmed']);
const aggregateFillKeys=new Set(['housing_volume','housing_fraction','additional_mass']);
export function zoneMode(mid:string,p:Record<string,Param>){return generalFill(mid)&&(p.fill_mode==='zones'||(!p.fill_mode&&[...detailFillKeys].some(k=>p[k]!=null&&p[k]!=='')))}
export function shownFillFields<T extends FieldSpec>(mid:string,fields:T[],p:Record<string,Param>,includeMode=false):T[]{
 if(!generalFill(mid))return fields;
 return fields.filter(f=>f.key==='fill_mode'?includeMode:zoneMode(mid,p)?!aggregateFillKeys.has(f.key):!detailFillKeys.has(f.key));
}
// Required by the existing engine's prepare_fill for the active zone mode.
 // This helper is for the missing-data presentation, not a new calculation guard.
export function fillModeRequired(mid:string,key:string,p:Record<string,Param>){
 return generalFill(mid)&&(zoneMode(mid,p)?detailFillKeys:aggregateFillKeys).has(key);
}
export function switchFillParams(p:Record<string,Param>,mode:'aggregate'|'zones'){
 const remove=mode==='zones'?aggregateFillKeys:detailFillKeys;
 return {...Object.fromEntries(Object.entries(p).filter(([k])=>!remove.has(k))),fill_mode:mode};
}
export function isCavitySpecificField(k:string){return detailFillKeys.has(k)||aggregateFillKeys.has(k)||k==='bearing_volume'}
