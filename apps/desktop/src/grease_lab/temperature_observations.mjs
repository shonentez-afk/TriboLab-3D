// Source audit only; deliberately not an engine material provider.
// Adapted from Peng et al., Lubricants 2023, 11(7), 299, Tables 4 and 5.
// Copyright 2023 the authors, CC BY 4.0: https://creativecommons.org/licenses/by/4.0/
// Adaptations: identifiers, Russian UI, endpoint consistency check.
export const temperatureSource=Object.freeze({
 id:'peng-2023-lubricants-11-299',revision:'table-4-5-audit-v1',
 authors:'Han Peng, Songyin Li, Linjian Shangguan, Hai Zhang, Defang Zhao',
 title:'Research on the Rheological Characteristics of Wind Power Grease Based on Rheological Parameters',
 doi:'10.3390/lubricants11070299',url:'https://doi.org/10.3390/lubricants11070299',
 license:'CC BY 4.0',license_url:'https://creativecommons.org/licenses/by/4.0/',
 date:'2023-07-19',locator:'§§2.1–2.3, 3.2, 4; Tables 4 (p.10) and 5 (p.13), Eq.6',
 shear_min_s_1:.01,shear_max_s_1:100,
 // No raw series, batch identity or coefficient confidence intervals.
 uncertainty:null,batch:null,engine_eligible:false
});
export const temperatureLevels=Object.freeze([-20,20,60,100]);
const sampleRows=[
 ['1','Mobil SHC 461WT',[
  [-20,38630.3,72.9,998.98,162.71,.78],
  [20,14419.5,11.5,104.87,525.55,.15],
  [60,6466.2,5.0,94.62,293.92,.17],
  [100,4919.7,3.0,47.47,166.18,.26],
 ]],
 ['2','Fuchs 585K plus',[
  [-20,34044.1,13.3,563.76,943.30,.68],
  [20,10221.6,7.5,107.90,400.06,.14],
  [60,4910.2,5.9,46.26,241.85,.22],
  [100,1630.1,4.4,31.94,149.50,.28],
 ]],
 ['3','Haihua FCL1',[
  [-20,2108904,57.3,457.52,319.20,.61],
  [20,9283.6,6.8,69.97,235.62,.20],
  [60,5680.5,2.3,52.41,133.11,.11],
  [100,2862.2,.73,47.14,58.38,.13],
 ]]
];
export const temperatureSamples=Object.freeze(sampleRows.map(([sample,label,rows])=>Object.freeze({
 id:temperatureSource.id+':sample-'+sample,sample,label,source_id:temperatureSource.id,batch:null,
 rows:Object.freeze(rows.map(([temperature_C,reported_upper_Pa_s,reported_lower_Pa_s,tau,K,n])=>Object.freeze({
 temperature_C,reported_upper_Pa_s,reported_lower_Pa_s,reported_fit:Object.freeze({tau,K,n}),
 evidence:'published_range_summary',fit_status:'review_only',engine_eligible:false
 })))
})));
export function temperatureObservation(id,temperature_C){
 const sample=temperatureSamples.find(x=>x.id===id);
 return sample?.rows.find(x=>x.temperature_C===temperature_C)??null;
}
// The publication describes a decreasing apparent-viscosity curve across
// 0.01–100 s^-1. Comparing the HB value at 100 with the reported lower end
// is a diagnostic consistency check, NOT a reconstruction of raw observations.
// No acceptance threshold or automatic promotion is implied by closeness.
export function temperatureAudit(id,temperature_C){
 const row=temperatureObservation(id,temperature_C);
 if(!row)return null;
 const {tau,K,n}=row.reported_fit,g=temperatureSource.shear_max_s_1;
 const fit_at_100_Pa_s=(tau+K*g**n)/g;
 const ratio_to_reported_lower=fit_at_100_Pa_s/row.reported_lower_Pa_s;
 return Object.freeze({temperature_C,fit_at_100_Pa_s,reported_lower_Pa_s:row.reported_lower_Pa_s,ratio_to_reported_lower,
  relative_difference_pct:(ratio_to_reported_lower-1)*100,scope:'source_consistency_check_only',engine_eligible:false,production_approved:false});
}
