export type TemperatureRow=Readonly<{temperature_C:number;reported_upper_Pa_s:number;reported_lower_Pa_s:number;reported_fit:Readonly<{tau:number;K:number;n:number}>;evidence:'published_range_summary';fit_status:'review_only';engine_eligible:false}>;
export type TemperatureSample=Readonly<{id:string;sample:string;label:string;source_id:string;batch:null;rows:readonly TemperatureRow[]}>;
export const temperatureSource:Readonly<{id:string;revision:string;authors:string;title:string;doi:string;url:string;license:string;license_url:string;date:string;locator:string;shear_min_s_1:number;shear_max_s_1:number;uncertainty:null;batch:null;engine_eligible:false}>;
export const temperatureLevels:readonly number[];
export const temperatureSamples:readonly TemperatureSample[];
export function temperatureObservation(id:string,temperature_C:number):TemperatureRow|null;
export function temperatureAudit(id:string,temperature_C:number):Readonly<{temperature_C:number;fit_at_100_Pa_s:number;reported_lower_Pa_s:number;ratio_to_reported_lower:number;relative_difference_pct:number;scope:'source_consistency_check_only';engine_eligible:false;production_approved:false}>|null;
