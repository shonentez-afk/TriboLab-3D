// UI projection of audited current-engine reads, not a new domain/approval contract.
import type {CalcInput,Method} from './types';
import contract from './comparison_dependencies.json';
type Groups=Record<string,string[]>;
export type InputKey='bearing.bore_mm'|'bearing.outer_mm'|'bearing.width_mm'|'rpm'|'temperature_c'|'grease.density';
export type InputRole='formula'|'guard'|'trace'|'planning'|'optional';
export type InputField={key:InputKey;role:InputRole;label:string;unit:string;value:number|null};
function category(groups:Groups,id:string){
 const matches=Object.entries(groups).filter(([,ids])=>ids.includes(id));
 if(matches.length!==1)return null;
 return matches[0][0];
}
function role(category:string|null):InputRole|null{
 switch(category){
  case 'scalar':case 'required_scalar':return 'formula';
  case 'guard':case 'required_guard':case 'positive_guard':case 'branch_guard':case 'method_guard':return 'guard';
  case 'trace':case 'trace_or_branch':return 'trace';
  case 'planning':return 'planning';
  case 'optional_mass_equivalent':return 'optional';
  default:return null;
 }
}
export function methodInputs(m:Method,input:CalcInput):InputField[]|null{
 if(m.review==='blocked_source')return [];
 const id=m.id,b=input.bearing,g=input.grease;
 const out:InputField[]=[];
 const add=(groups:Groups,key:InputKey,label:string,unit:string,value:number|null,materialGuard=false)=>{
  const cat=category(groups,id);
  if(cat===null||cat==='blocked')return false;
  const r=role(cat)??(materialGuard?'guard':null);
  if(r)out.push({key,role:r,label,unit,value});
  return true;
 };
 for(const [key,label] of [['bore_mm','d · внутренний диаметр'],['outer_mm','D · наружный диаметр'],['width_mm',b.width_kind+' · ширина']] as const){
  if(!add(contract.bearing_audit.dimensions[key],('bearing.'+key) as InputKey,label,'мм',b[key]))return null;
 }
 if(!add(contract.rpm_audit.categories,'rpm','n · обороты','об/мин',input.rpm))return null;
 // For methods that do not directly read operating temperature, it is still
 // relevant if the user has specified material temperature limits. Manual
 // housing temperature remains a distinct method-local input.
 if(!add(contract.temperature_audit.categories,'temperature_c','T · рабочая температура','°C',input.temperature_c,g.t_min!==null||g.t_max!==null))return null;
 if(!add(contract.material_audit.density_categories,'grease.density','ρ · плотность','г/см³',g.density))return null;
 return out;
}
export function patchMethodInput(input:CalcInput,key:InputKey,value:number|null):Partial<CalcInput>{
 switch(key){
  case 'bearing.bore_mm':return {bearing:{...input.bearing,bore_mm:value}};
  case 'bearing.outer_mm':return {bearing:{...input.bearing,outer_mm:value}};
  case 'bearing.width_mm':return {bearing:{...input.bearing,width_mm:value}};
  case 'rpm':return {rpm:value};
  case 'temperature_c':return {temperature_c:value};
  case 'grease.density':return {grease:{...input.grease,density:value}};
 }
}
export const roleLabels:Record<InputRole,string>={formula:'В формуле',guard:'Проверка применимости',trace:'Проверка / ход расчёта',planning:'Дополнительный результат',optional:'Необязательный пересчёт объёма в массу'};
