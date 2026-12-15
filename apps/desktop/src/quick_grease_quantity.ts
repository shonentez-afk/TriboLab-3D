import type {Param,FillBalance} from './types';
export type QuantityResult={fill_balance?:FillBalance;status:string;value:number|null;kind:string;unit:string;method_id:string;input:{params:Record<string,Param>;shared:Record<string,Param>}};
const amountKinds=new Set(['relube_mass','relube_volume','initial_mass','initial_volume','factory_fill_mass','seal_fill_mass']);
const positiveDensity=(x:unknown):number|null=>typeof x==='number'&&Number.isFinite(x)&&x>.01&&x<=10?x:null;
export function greaseQuantity(r:QuantityResult|undefined,selectedDensity:unknown){
 if(!r||r.status!=='arithmetic'||r.value==null||!Number.isFinite(r.value)||r.value<0)return null;
 if(r.kind==='free_volume'&&r.unit==='cm3')return {kind:'capacity' as const,label:'Свободная ёмкость',mass:null,volume:r.value,density:null,retainedUnknown:true};
 if(!amountKinds.has(r.kind)||!['g','cm3'].includes(r.unit))return null;
 const rho=positiveDensity(r.input.shared.density)??positiveDensity(selectedDensity);
 const replenishment=r.kind.startsWith('relube_');
 const label=replenishment?'Порция пополнения':r.kind==='factory_fill_mass'?'Заводская заправка':r.kind==='seal_fill_mass'?'Заправка уплотнения':'Расчётная заправка';
 return {kind:'grease' as const,label,mass:r.unit==='g'?r.value:rho!=null?r.value*rho:null,volume:r.unit==='cm3'?r.value:rho!=null?r.value/rho:null,density:rho,retainedUnknown:replenishment};
}
export function greaseZone(capacity:unknown,percent:number|null){
 if(typeof capacity!=='number'||!Number.isFinite(capacity)||capacity<0||percent==null||!Number.isFinite(percent)||percent<0||percent>100)return null;
 return capacity*percent/100;
}
