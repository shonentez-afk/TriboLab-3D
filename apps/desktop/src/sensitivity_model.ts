// Axis selection uses the existing audited scalar dependencies. Local axes
// are deliberately allowlisted: no interpolation of catalogue categories or
// invented OEM chart coefficients. Every point runs the same quick kernel.
import audit from './comparison_dependencies.json';
import type {GuideSpec} from './method_guide';
import type {Param} from './types';
export type SweepBase={id:string;shared:Record<string,Param>;params:Record<string,Param>;value:number;unit:string;basis:string;kind:string};
export type Axis={section:'shared'|'params';key:string;label:string;unit:string;min?:number;max?:number;current:number};
export type SweepPoint={x:number;y:number|null;status:string;note:string};
const localAxes:Record<string,string[]>={
 'Q-FILL':['capacity','fraction'],'Q-RENEW':['capacity','fraction'],
 'Q-ASSEMBLY-FILL':['bearing_volume','bearing_fraction','housing_volume','housing_fraction','additional_mass'],'Q-RENEW-ASSEMBLY':['bearing_volume','bearing_fraction','housing_volume','housing_fraction','additional_mass'],
 'Q-HOUSING-SIDE':['bearing_volume','housing_volume'],'Q-HOUSING-RING':['bearing_volume','housing_volume'],
 'Q-SNL-LOW':['bearing_volume','housing_volume','housing_fraction','additional_mass'],'Q-SNV-FILL':['bearing_volume','housing_volume','additional_mass'],'Q-SNCD-FILL':['bearing_volume','housing_volume','additional_mass'],'Q-SNR-HOUSING-FILL':['housing_volume'],
 'Q-NSK-INIT':['volume','fraction'],'Q-SNR-FILL':['volume','fraction'],'Q-NACHI-FILL':['volume','fraction'],'Q-JTEKT-FILL':['volume','fraction'],'Q-JTEKT-FILL-LOW':['volume','fraction'],'Q-KOYO-INSERT-FACTORY':['volume','fraction'],'Q-SEAL-FILL':['volume','fraction'],
 'Q-SKF-VOL':['mass_kg'],'Q-NTN-VOL':['mass_kg'],'Q-NTN-INIT':['mass_kg','fraction'],'Q-NACHI-RELUB':['inner_width'],
 'T-NKE-INITIAL':['initial_fraction'],'T-FAG-LEGACY':['life','fraction'],'T-NSK-SELF-LUBE':['life'],'T-KOYO-INSERT':['life','fraction'],'T-KLUBER-F10Q-INTERVAL':['life','fraction'],
 'Q-PURGE':['dose','multiplier'],'Q-KLUBER-PURGE-VOLUME':['dose','multiplier'],'Q-GL1':['initial_mass','fraction'],
 'PLAN-AUTO':['dose','interval'],'PLAN-FEED-DAILY':['dose','interval'],'PLAN-VOLUME-RATE':['mass_rate'],'PLAN-EQUIVALENT-LOAD':['fr','fa'],'L-FATIGUE-BASE':['c','p'],
 'Q-SCHAEFFLER-HOT-FEED':['volume','fraction'],'Q-KLUBER-CONTINUOUS':['volume'],'Q-ABB-DAILY':['dose','interval'],
 'T-STLE-CATEGORIES':['housing_temp'],'T-STLE':['housing_temp'],
};
const scalarShared:Record<string,string[]>={rpm:audit.rpm_audit.categories.scalar,temperature_c:audit.temperature_audit.categories.scalar,density:audit.material_audit.density_categories.required_scalar,bore_mm:audit.bearing_audit.dimensions.bore_mm.scalar,outer_mm:audit.bearing_audit.dimensions.outer_mm.scalar,width_mm:audit.bearing_audit.dimensions.width_mm.scalar};
const fixedGeometry=new Set(['bore_mm','outer_mm','width_mm','inner_width','mass_kg','capacity','volume','bearing_volume','housing_volume']);
export function sensitivityAxes(s:GuideSpec,base:SweepBase,teaching=false):Axis[]{
 if(!s.enabled||s.id!==base.id||!Number.isFinite(base.value))return [];
 const axes:Axis[]=[];
 for(const [section,fields] of [['shared',s.shared],['params',s.local]] as const)for(const f of fields){
  const current=base[section][f.key];
  if(f.type!=='number'||typeof current!=='number'||!Number.isFinite(current)||f.min===f.max)continue;
  if(!teaching&&fixedGeometry.has(f.key))continue;
  if(section==='shared'?!scalarShared[f.key]?.includes(base.id):!localAxes[base.id]?.includes(f.key))continue;
  axes.push({section,key:f.key,label:f.label,unit:f.unit??'',min:f.min,max:f.max,current});
 }
 const priority=['rpm','temperature_c','fraction','bearing_fraction','housing_fraction','density'];
 return axes.sort((a,b)=>(priority.includes(a.key)?priority.indexOf(a.key):99)-(priority.includes(b.key)?priority.indexOf(b.key):99));
}
export function defaultSweepRange(a:Axis):[number,number]{
 const span=a.key==='temperature_c'||a.key==='housing_temp'?15:(Math.abs(a.current)*.2||((a.max!=null&&a.min!=null)?Math.min((a.max-a.min)/4,1):1));
 let low=Math.max(a.min??-Infinity,a.current-span),high=Math.min(a.max??Infinity,a.current+span);
 if(!(low<high)){low=a.min??a.current-1;high=a.max??a.current+1}
 return [Number(low.toPrecision(10)),Number(high.toPrecision(10))];
}
export function sweepRequests(base:SweepBase,axis:Axis,low:number,high:number,count=9){
 if(!Number.isFinite(low)||!Number.isFinite(high)||!(low<high)||low<(axis.min??-Infinity)||high>(axis.max??Infinity)||!Number.isInteger(count)||count<3||count>15)throw Error('Диапазон вне числовых границ карточки.');
 if(base[axis.section][axis.key]!==axis.current)throw Error('Исходные значения изменены.');
 return Array.from({length:count},(_,i)=>{const x=i===0?low:i===count-1?high:low+(high-low)*i/(count-1);return {x,request:{id:base.id,shared:{...base.shared,...(axis.section==='shared'?{[axis.key]:x}:{})},params:{...base.params,...(axis.section==='params'?{[axis.key]:x}:{})}}}});
}
export function bearingEnvelope(d:unknown,D:unknown,B:unknown){
 if(typeof d!=='number'||typeof D!=='number'||typeof B!=='number'||![d,D,B].every(Number.isFinite)||d<=0||D<=d||B<=0)return null;
 const v=Math.PI*B*(D*D-d*d)/4000;return Number.isFinite(v)?v:null;
}
export function impossibleBearingFill(dim:Record<string,Param>,volume:unknown){
 const max=bearingEnvelope(dim.bore_mm,dim.outer_mm,dim.width_mm);
 return max!=null&&typeof volume==='number'&&Number.isFinite(volume)&&volume>max*(1+1e-9)?max:null;
}
