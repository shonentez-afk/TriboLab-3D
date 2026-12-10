// Reference heat capacity of studied grease portions at 20 C only.
// Adapted from Ahme, Kuhn & Delgado, Friction 12 (2024), 780–795,
// Tables 1 and 4 (printed pp. 782, 786); CC BY 4.0, authors (2023).
// https://creativecommons.org/licenses/by/4.0/
// Adaptations: Russian descriptors, IDs, SI conversion and portion arithmetic.
// Never a commercial material provider, temperature prediction, or L2 input.
export const thermalSource=Object.freeze({
 id:'ahme-2024-friction-12-780',revision:'table-1-4-v1',
 authors:'L. Ahme, E. Kuhn, M. Á. Delgado',
 title:'An approach of the internal friction-dependent temperature changes for conventional and pure biogenic lubricating greases',
 doi:'10.1007/s40544-023-0818-7',url:'https://doi.org/10.1007/s40544-023-0818-7',
 publication:'Friction 12 (2024), 780–795; online 20.12.2023',
 locator:'§2.1, Table 1 (p.782); Table 4 (p.786); §3.4, Eqs.3.2–3.4',
 license:'CC BY 4.0',license_url:'https://creativecommons.org/licenses/by/4.0/',
 temperature_C:20,uncertainty:null,engine_eligible:false
});
const entries=[
 ['C1','Литиевая · касторовое масло',2,16.1,240,.9357,.9780,2.106],
 ['C2','Литиевая · ПАО',2,10.6,240,.8126,.8691,1.948],
 ['C3','Литиевая · ПАО',2,13,48,.8299,.8734,2.000],
 ['C4','Литиевая · минеральное масло',2,9.5,240,.8639,.9124,1.847],
 ['C5','Кальциевая · касторовое масло',2,9.7,240,.9481,.9789,2.206],
 ['C6','Кальциевая · ПАО',2,22.8,240,.8609,.9024,2.063],
 ['C7','Полимочевинная · ПАО',2,19.6,240,.8498,.9441,1.997],
 ['B1','Биогенный образец',null,null,null,1.2109,1.2318,2.245],
 ['B2','Биогенный образец',null,null,null,.9643,.9849,2.012],
 ['B3','Биогенный образец',null,null,null,.9205,.9414,2.144],
];
export const thermalSamples=Object.freeze(entries.map(([sample,label,nlgi,thickener_pct,oil_nu40_mm2_s,rho_g_cm3,theoretical_rho_g_cm3,cp_J_g_K])=>Object.freeze({
 id:thermalSource.id+':'+sample,sample,label,nlgi,thickener_pct,oil_nu40_mm2_s,
 rho_g_cm3,theoretical_rho_g_cm3,cp_J_g_K,rho_kg_m3:rho_g_cm3*1000,cp_J_kg_K:cp_J_g_K*1000,
 temperature_C:20,source_id:thermalSource.id,evidence:'published_table_values',
 commercial_name:null,batch:null,uncertainty:null,conductivity_W_m_K:null,cp_temperature_model:null,heat_transfer_W_K:null,
 engine_eligible:false,production_approved:false
})));
export function thermalPoint(id,temperature_C){
 if(temperature_C!==thermalSource.temperature_C)return null;
 return thermalSamples.find(p=>p.id===id)??null;
}
export function thermalPortion(id,temperature_C,kind,amount){
 const p=thermalPoint(id,temperature_C);
 if(!p||!['mass','volume'].includes(kind))return null;
 const v=typeof amount==='number'&&Number.isFinite(amount)&&amount>=0&&amount<=1e6?amount:null;
 const mass_g=v===null?null:kind==='mass'?v:v*p.rho_g_cm3;
 const volume_cm3=v===null?null:kind==='volume'?v:v/p.rho_g_cm3;
 return Object.freeze({profile_id:p.id,temperature_C:20,kind,
 mass_g,volume_cm3,capacity_J_K:mass_g===null?null:mass_g*p.cp_J_g_K,
 volumetric_capacity_J_cm3_K:p.rho_g_cm3*p.cp_J_g_K,
 scope:'grease_portion_local_heat_capacity',engine_eligible:false,production_approved:false});
}
