// Published fit coefficients, never an identity match for a product or batch.
// Data adapted from Delgado et al., Fluids 2019, 4(1), 6, tables 1 and 3.
// © 2019 authors, CC BY 4.0, https://creativecommons.org/licenses/by/4.0/
// Translation, identifiers and restricted display domain added by TriboLab.
import {flowCurve} from './engineering.mjs';
export const publication=Object.freeze({
 id:'delgado-2019-fluids-4-6',revision:'table-1-3-v1',
 authors:'M. A. Delgado, S. Secouard, C. Valencia, J. M. Franco',
 title:'On the Steady-State Flow and Yielding Behaviour of Lubricating Greases',
 doi:'10.3390/fluids4010006',url:'https://doi.org/10.3390/fluids4010006',
 published:'2019-01-09',locator:'Tables 1, 3; §§2.1, 2.2, 3.4; Eq. (2); Figs. 7–8',
 license:'CC BY 4.0',license_url:'https://creativecommons.org/licenses/by/4.0/',
 temperature_C:25,display_gamma_min_s_1:10,display_gamma_max_s_1:100,
 source_gamma_min_s_1:.0125,source_gamma_max_s_1:100,
 method:'Serrated parallel plates, 1 mm gap, 30 min rest at 25 °C, at least three new samples; corrected steady/pseudo-equilibrium curves using creep and stress-growth data.',
 scope:'published_sample_fit_only',uncertainty:null
});
const entries=[
 ['al-complex','Алюминиевый комплекс','Aluminum Complex','2',130,654,232,.28],
 ['lithium','Литиевая','Lithium','2',150,448,301,.35],
 ['li-complex','Литиевый комплекс','Lithium Complex','2',160,626,105,.72],
 ['ca-complex','Кальциевый комплекс','Calcium Complex','1',150,543,40,.15],
 ['polyurea','Полимочевинная','Polyurea','2',110,859,47,.20],
];
export const publishedProfiles=Object.freeze(entries.map(([id,label,original,nlgi,base_oil_dynamic_cP_40,tau,K,n])=>Object.freeze({
 id:publication.id+':'+id,label,original,nlgi,base_oil:'mineral',base_oil_dynamic_cP_40,
 tau,K,n,model:'HB',temperature_C:publication.temperature_C,source_id:publication.id,
 commercial_name:null,batch:null,fit_uncertainty:null,density:null,beta:null,tRec:null,kBreak:null,residual:null,
 evidence:'published_fit',production_approved:false
})));
export function publishedPoint(id,temperature_C,gamma){
 const p=publishedProfiles.find(p=>p.id===id);
 if(!p||temperature_C!==p.temperature_C||typeof gamma!=='number'||!Number.isFinite(gamma)||gamma<publication.display_gamma_min_s_1||gamma>publication.display_gamma_max_s_1)return null;
 const x=flowCurve(p,gamma);
 return {profile_id:p.id,temperature_C,gamma_s_1:gamma,...x,evidence:'published_fit',production_approved:false};
}
export function publishedCurve(id,temperature_C){
 if(!publishedPoint(id,temperature_C,publication.display_gamma_min_s_1))return [];
 // Deliberately restricted app domain, not a claim about a confidence band.
 const lo=publication.display_gamma_min_s_1,hi=publication.display_gamma_max_s_1;
 return Array.from({length:41},(_,i)=>publishedPoint(id,temperature_C,i===0?lo:i===40?hi:lo*(hi/lo)**(i/40)));
}
