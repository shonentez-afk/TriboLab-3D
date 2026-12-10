// Practical screening only. No HB inference, catalogue mutations, or archived L1/L2 results.
const valid=(v,lo,hi)=>typeof v==='number'&&Number.isFinite(v)&&v>=lo&&v<=hi;
export function optionalDecimal(raw,lo,hi){
 if(typeof raw!=='string')return {value:null,issue:'Некорректное число'};
 const t=raw.trim();
 if(!t)return {value:null,issue:null};
 if(!/^[+-]?(?:\d+(?:[.,]\d*)?|[.,]\d+)$/.test(t))return {value:null,issue:'Введите число без единиц'};
 const v=Number(t.replace(',','.'));
 return valid(v,lo,hi)?{value:v,issue:null}:{value:null,issue:'Допустимо '+lo+' … '+hi};
}
// Match the complete known material snapshot, not an alias or just a name.
// Never inherit the density temperature from a nearby material or edited TDS.
export function densityPoint(m,catalog){
 if(!m||typeof m.name!=='string'||!m.name.trim()||typeof m.reference!=='string'||!m.reference.trim()||!valid(m.density_kg_m3,10,10000))return null;
 const basic={rho_kg_m3:m.density_kg_m3,temperature_C:null,origin:'stated_density',reference:m.reference};
 if(valid(m.density_temperature_C,-100,300))return {...basic,temperature_C:m.density_temperature_C,origin:'context_density'};
 const matches=(catalog?.grease??[]).filter(g=>g.name===m.name);
 if(matches.length!==1)return basic;
 const g=matches[0],meta=catalog?.shell_gadus_meta?.[m.name];
 if(meta?.level!=='manufacturer_tds_text'||!valid(meta.density_temperature_c,-100,300)||!Array.isArray(meta.sources)||!meta.sources.some(x=>typeof x==='string'&&x.trim()))return basic;
 const map={nlgi:'nlgi',penetration_01mm:'penetration',penetration_min_01mm:'penetration_min',penetration_max_01mm:'penetration_max',nu40_mm2_s:'nu40',nu100_mm2_s:'nu100',t_min_C:'t_min',t_max_C:'t_max'};
 if(!Object.entries(map).every(([a,b])=>(m[a]??null)===(g[b]??null)))return basic;
 for(const k of ['base_oil','thickener','reference','penetration_standard'])if((m[k]??'')!==(g[k]??''))return basic;
 if(!valid(g.density,.01,10)||g.density*1000!==m.density_kg_m3)return basic;
 return {...basic,temperature_C:meta.density_temperature_c,origin:'catalog_density'};
}
export function quantities(point,mass_g,volume_cm3){
 const rho=point?.rho_kg_m3;
 if(!valid(rho,10,10000))return {volume_cm3:null,mass_g:null};
 return {volume_cm3:valid(mass_g,0,1e9)?mass_g*1000/rho:null,mass_g:valid(volume_cm3,0,1e9)?volume_cm3*rho/1000:null};
}
export function lineScreen(diameter_mm,length_m,delta_p_bar){
 const geometry=valid(diameter_mm,.001,1000)&&valid(length_m,.001,10000);
 return {
  volume_cm3:geometry?Math.PI*diameter_mm**2*length_m/4:null,
  wall_Pa:geometry&&valid(delta_p_bar,0,10000)?delta_p_bar*1e5*(diameter_mm/1000)/(4*length_m):null
 };
}
export function temperatureDifference(working_C,ambient_C){
 return valid(working_C,-100,300)&&valid(ambient_C,-100,300)?working_C-ambient_C:null;
}
