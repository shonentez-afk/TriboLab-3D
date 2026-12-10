// Standalone sensitivity of the existing L2 structure equation in zero shear.
// No inferred material identity, calibrated time constant, or L2 import.
// Literature observations are retained independently from the hypothetical sweep.
import GP from './physics_solver.mjs';
export const recoveryPresets=Object.freeze([
 Object.freeze({id:'half-5',half_time_min:5,label:'Половина за 5 мин'}),
 Object.freeze({id:'half-60',half_time_min:60,label:'Половина за 1 ч'}),
 Object.freeze({id:'half-480',half_time_min:480,label:'Половина за 8 ч'}),
]);
export const recoveryDomain=Object.freeze({min_minutes:0,max_minutes:1440,evidence:'assumed_sensitivity',engine_eligible:false,production_approved:false});
const validMinutes=t=>typeof t==='number'&&Number.isFinite(t)&&t>=recoveryDomain.min_minutes&&t<=recoveryDomain.max_minutes;
export function recoveryAt(id,minutes){
 const preset=recoveryPresets.find(p=>p.id===id);
 if(!preset||!validMinutes(minutes))return null;
 const tRec_s=preset.half_time_min*60/Math.LN2;
 // For constant tRec, g=0, (s(t)-s0)/(1-s0) is independent of s0<1.
 // Evaluating at s0=0 computes that normalized missing-fraction recovery.
 const restored_fraction=GP.structure(0,0,minutes*60,tRec_s,0);
 return Object.freeze({id:preset.id,minutes,half_time_min:preset.half_time_min,tRec_s,restored_fraction,
  remaining_fraction:1-restored_fraction,scope:'zero_shear_normalized_deficit_only',
  evidence:'assumed_sensitivity',temperature_C:null,material_id:null,engine_eligible:false,production_approved:false});
}
export function recoveryCurve(id,minutes){
 const end=recoveryAt(id,minutes);
 if(!end)return [];
 if(minutes===0)return [end];
 return Array.from({length:61},(_,i)=>recoveryAt(id,i===60?minutes:minutes*i/60));
}
// Numeric facts from Paszkowski et al., Tribol Lett 56 (2014), pp.110-111,
// Eq.1 and results paragraph. Source wording/figures are not redistributed.
export const recoveryStudy=Object.freeze({
 id:'paszkowski-2014-sn400-3itt',revision:'eq1-results-v1',
 authors:'M. Paszkowski, S. Olsztyńska-Janus, I. Wilk',
 title:'Studies of the Kinetics of Lithium Grease Microstructure Regeneration by Means of Dynamic Oscillatory Rheological Tests and FTIR-ATR Spectroscopy',
 citation:'Tribology Letters 56 (2014), 107–117',
 doi:'10.1007/s11249-014-0390-4',url:'https://doi.org/10.1007/s11249-014-0390-4',
 locator:'§§2, 3.1, 4; Eq.1; pp.109–111',
 temperature_C:28,base_oil:'ORLEN SN-400',thickener:'lithium 12-hydroxystearate',thickener_volume_percent:7.5,
 instrument:'Physica Anton Paar MCR 101',gap_mm:1,load_shear_s_1:8.1,load_duration_min:60,
 recovery_frequency_Hz:1,recovery_strain_percent:.090,repeats:5,
 observation_kind:'storage_modulus_deficit_recovered',reported_increment_percent:11.87,
 uncertainty:null,batch:null,commercial_name:null,engine_eligible:false
});
export const recoveryObservations=Object.freeze([
 Object.freeze({minutes:60,recovery_percent:24.05,storage_modulus_Pa:12445.83}),
 Object.freeze({minutes:1440,recovery_percent:34.92,storage_modulus_Pa:15763.37})
].map(row=>Object.freeze({...row,study_id:recoveryStudy.id,temperature_C:recoveryStudy.temperature_C,evidence:'published_3itt_summary',engine_eligible:false})));
export function recoveryObservation(studyId,temperature_C,minutes){
 if(studyId!==recoveryStudy.id||temperature_C!==recoveryStudy.temperature_C)return null;
 return recoveryObservations.find(p=>p.minutes===minutes)??null;
}
// Diagnostic only: force a unit asymptote on each endpoint independently.
// This does not identify a real tRec or equate measured G' with L2 state.
export function recoverySourceAudit(){
 const inferred=recoveryObservations.map(p=>Object.freeze({
  minutes:p.minutes,implied_tRec_min:-p.minutes/Math.log1p(-p.recovery_percent/100)
 }));
 const arithmetic_increment_pp=recoveryObservations[1].recovery_percent-recoveryObservations[0].recovery_percent;
 return Object.freeze({arithmetic_increment_pp,reported_increment_percent:recoveryStudy.reported_increment_percent,
  implied:Object.freeze(inferred),ratio_of_implied_constants:inferred[1].implied_tRec_min/inferred[0].implied_tRec_min,
  scope:'one_exponential_assumption_check_only',calibrated:false,engine_eligible:false,production_approved:false});
}
