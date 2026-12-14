import type {TrialResult,TrialInput} from './own_3itt.mjs';
export type FitAvailability='conditions'|'points'|'baseline'|'numeric'|'ready';
export type FitPoint={minutes:number;observed_pct:number;predicted_pct:number;residual_pp:number;group:'train'|'check'};
export type FitModel={id:'fixed'|'free';status:'estimated'|'boundary'|'weak';tau_min:number|null;amplitude_pct:number|null;train_rmse_pp:number|null;check_rmse_pp:number|null;points:FitPoint[];bounds_min:number[]};
export type FitResult={scope:'observed_modulus_kinetics_diagnostic';engine_eligible:false;production_approved:false;report_compatible:false;status:FitAvailability;train_count:number;check_count:number;models:FitModel[]};
export const kineticsDemo:Readonly<Required<TrialInput>>;
export function kineticsAvailability(trial:TrialResult):FitAvailability;
export function diagnoseRecovery(trial:TrialResult):FitResult;
