import type {FieldSpec,Method,Selection} from './types';
import {operations} from './workspace_ux';
import {generalFill,shownFillFields} from './fill_scope';

// Presentation groups, not scientific applicability. Renewal paths are distinct
// from initial filling and routine relubrication (handbook section 15).
const renewalOnly=new Set(['Q-RENEW','Q-RENEW-ASSEMBLY','Q-PURGE','Q-KLUBER-PURGE-VOLUME','Q-FAG-STANDSTILL','Q-KLUBER-STANDSTILL','PLAN-SKF-RENEW']);
const renewalShared=new Set(['Q-OEM-INITIAL','Q-GL1']);
export function matchesOperation(m:Method,operation:string):boolean{
  if(!operation)return true;
  if(operation==='renewal')return renewalOnly.has(m.id)||renewalShared.has(m.id);
  if((operation==='initial'||operation==='relube')&&renewalOnly.has(m.id))return false;
  return operations[operation]?.kinds.includes(m.kind)??false;
}
export function fieldIssue(f:FieldSpec,value:unknown):'missing'|'invalid'|null{
  if(value==null||value==='')return f.optional?null:'missing';
  if(f.type==='number')return typeof value!=='number'||!Number.isFinite(value)||(f.min!=null&&value<f.min)||(f.max!=null&&value>f.max)?'invalid':null;
  if(f.type==='choice')return typeof value!=='string'||!f.options?.includes(value)?'invalid':null;
  return typeof value!=='string'||!value.trim()||Array.from(value).length>1000?'invalid':null;
}
export function checkSelection(m:Method,s:Selection){
  const blocked=m.review==='blocked_source';
  const missing:string[]=[],invalid:string[]=[];
  if(!blocked){
    const keys=new Set(m.fields.map(f=>f.key));
    for(const f of shownFillFields(m.id,m.fields,s.params)){const issue=fieldIssue(generalFill(m.id)?{...f,optional:false}:f,s.params[f.key]);if(issue==='missing')missing.push(f.label);if(issue==='invalid')invalid.push(f.label);}
    for(const key of Object.keys(s.params))if(!keys.has(key))invalid.push('Неизвестный параметр: '+key);
  }
  return {blocked,missing,invalid,unconfirmed:!blocked&&m.review!=='analytical'&&!s.conditions_confirmed};
}
