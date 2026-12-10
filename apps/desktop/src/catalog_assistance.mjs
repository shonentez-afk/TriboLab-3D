// Exact selected catalogue revision only; never infer operating load or
// substitute reference/mechanical/oil speeds for a grease speed limit.
// This is a presentation helper, not a change to any engineering contract.
const positive=v=>typeof v==='number'&&Number.isFinite(v)&&v>0;
export function catalogAssistedLocal(row,spec){
 const out={};
 const field=k=>spec.local.find(f=>f.key===k);
 const number=(k,v,unit)=>{
  const f=field(k);
  if(f?.type==='number'&&f.unit===unit&&positive(v)&&(f.min==null||v>=f.min)&&(f.max==null||v<=f.max))out[k]=v;
 };
 if(!spec.enabled)return out;
 const exact=row.kind==='bearing'&&row.source_level==='manufacturer_web_text'&&!!row.manufacturer?.trim()&&!!row.source_url?.trim();
 // Preserve previously verified mass and Q-NSK-INIT assistance.
 if(row.source_level==='manufacturer_web_text'&&row.construction==='open'&&row.metal_cage===true)number('mass_kg',row.mass_kg,'kg');
 if(spec.id==='Q-NSK-INIT')number('nmax',row.grease_limit_rpm,'rpm');
 if(!exact)return out;
 if(spec.id==='L-FATIGUE-BASE'){
  number('c',row.dynamic_kn,'kN');
  const ball=['ball','angular','self_aligning'],roller=['cylindrical','spherical','tapered','needle'];
  const group=ball.includes(row.family)?'ball':roller.includes(row.family)?'roller':null;
  if(group&&field('exponent')?.options?.includes(group))out.exponent=group;
 }
 if(spec.id==='T-NTN-MANUAL'&&row.manufacturer.toUpperCase()==='NTN'&&row.construction==='open')number('n_limit',row.grease_limit_rpm,'rpm');
 // No open catalogue entry can supply nmax for a sealed-life method.
 return out;
}
