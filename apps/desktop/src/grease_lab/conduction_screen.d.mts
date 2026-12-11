export type ConductionFieldKey='k'|'rho'|'cp'|'Tref'|'L'|'A'|'Tmin'|'Tmax'|'T1'|'T2';
export type ConductionInput=Partial<Record<ConductionFieldKey,number|null>>&{material?:string;source?:string};
export type ConductionMetric={id:string;label:string;unit:string;formula:string;value:number|null;missing:string[]};
export type ConductionResult={scope:'ideal_stationary_layer_reference_arithmetic';engine_eligible:false;production_approved:false;report_compatible:false;reference_ready:boolean;range_state:'missing'|'invalid'|'outside'|'ready';rows:ConductionMetric[]};
export const conductionFields:Readonly<Record<ConductionFieldKey,{label:string;min:number;max:number}>>;
export const conductionDemo:Readonly<Required<ConductionInput>>;
export function conductionScreen(input?:ConductionInput):ConductionResult;
