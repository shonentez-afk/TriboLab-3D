export type MaybeNumber = number | null;
export type HostCalcInput = {
 bearing: {designation:string;family:string;bore_mm:MaybeNumber;outer_mm:MaybeNumber;width_mm:MaybeNumber;width_kind:string;reference:string};
 grease: {name:string;nlgi:string|null;penetration:MaybeNumber;penetration_min?:MaybeNumber;penetration_max?:MaybeNumber;penetration_standard?:string;density:MaybeNumber;base_oil:string;thickener:string;nu40:MaybeNumber;nu100:MaybeNumber;t_min:MaybeNumber;t_max:MaybeNumber;reference:string};
 rpm:MaybeNumber; temperature_c:MaybeNumber;
 assembly?: {designation:string;reference:string;bearing_volume:MaybeNumber;housing_left_volume:MaybeNumber;housing_right_volume:MaybeNumber}|null;
};
export type StudyContext = {schema:'tribolab.grease-study';version:1;source:string;source_revision:string;approved:false;node:{designation:string;family:string;bore_mm:MaybeNumber;outer_mm:MaybeNumber;width_mm:MaybeNumber;width_kind:string;reference:string;housing:string;housing_reference:string;bearing_free_cm3:MaybeNumber;housing_left_cm3:MaybeNumber;housing_right_cm3:MaybeNumber};material:{name:string;nlgi:string|null;penetration_01mm:MaybeNumber;penetration_min_01mm:MaybeNumber;penetration_max_01mm:MaybeNumber;penetration_standard:string;density_kg_m3:MaybeNumber;density_temperature_C:MaybeNumber;base_oil:string;thickener:string;nu40_mm2_s:MaybeNumber;nu100_mm2_s:MaybeNumber;t_min_C:MaybeNumber;t_max_C:MaybeNumber;reference:string};operating:{rpm:MaybeNumber;temperature_C:MaybeNumber;cold_start_C:MaybeNumber;load_kN:MaybeNumber;capacity_kN:MaybeNumber}};
export type HB={T:number;tau:number;K:number;n:number};
export type GreaseProfile={name:string;source:string;evidence:'user_data'|'demonstration';a:HB;b:HB;rho20:number;beta:number;tRec:number;kBreak:number;residual:number};
export type PairSpec={geometry:{R:number;B:number;h:number;nt:number;nz:number;pattern:'patch'|'uniform'};conditions:{T:number;rpm:number;tilt:number;traction:number;swirl:number;feed:number;drain:number;feedAngle:number};materials:[GreaseProfile,GreaseProfile]};
export type SampleMetrics={name:string;source:string;evidence:GreaseProfile['evidence'];time_s:number;temperature_C:number;mass_kg:number;initial_kg:number;feed_kg:number;drain_kg:number;balance_error_kg:number;max_thickness_mm:number;mean_thickness_mm:number;structure:number;lower_mass_fraction:number;first_half_mass_fraction:number;max_mean_shear_s_1:number;density_kg_m3:number;yield_Pa:number;thickness_mm:number[]};
export type PairResult={schema:'tribolab.grease-pair-result';version:1;model:string;approved:false;scope:string;spec:PairSpec;results:[SampleMetrics,SampleMetrics]};
// State is deliberately opaque outside the solver / worker.
export type PairHandle=object;
declare const api:{SCHEMA:'tribolab.grease-study';VERSION:1;MODEL:string;context(raw:unknown):StudyContext;fromCalcInput(input:HostCalcInput,revision?:string):StudyContext;settings(raw:unknown):PairSpec;createPair(raw:unknown):PairHandle;advancePair(pair:PairHandle,seconds?:number,maxSteps?:number):{time_s:number;steps:number[]};pairMetrics(pair:PairHandle):[SampleMetrics,SampleMetrics];result(pair:PairHandle):PairResult};
export default api;
