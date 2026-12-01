/** BL1 diagnostic client contract. Python schema is authoritative. */
export const PROTOCOL = 1 as const;
export type Unit = 'm'|'mm'|'cm'|'kg'|'g'|'m3'|'cm3'|'kg/m3'|'g/cm3'|'rpm'|'rad/s'|'degC'|'K'|'delta_degC'|'delta_K'|'N'|'kN'|'N*m'|'Pa'|'kPa'|'h'|'s';
export interface Quantity { value: number; unit: Unit }
export interface InputValue { quantity: Quantity; evidence: { origin: 'manufacturer'|'measured'|'derived'|'assumed'|'unknown'; reference: string } }
export type FeedPath = 'side'|'ring';
export interface DoseRequest {
  designation: string; family:'ball'|'cylindrical'|'spherical'|'tapered'|'thrust';
  bore:InputValue; outer:InputValue; width:InputValue; width_kind:'B'|'T'|'H'; feed_path:FeedPath;
  serviceable?:boolean|null; open_bearing?:boolean|null; path_confirmed?:boolean|null;
  scenario?:'training'|'engineering'; fill?:{mass:InputValue;density:InputValue;capacity:InputValue}|null;
}
export interface DoseResult {
  status:'conditional'|'missing_input'|'out_of_domain'|'unsupported'; method_id:string;method_version:string;source:string;
  result_kind:'relubrication_mass';subject_zone:'bearing';feed_path:FeedPath;dose:Quantity|null;formula:string|null;
  fill:{initial_mass_g:number;added_mass_g:number;total_mass_g:number;requested_volume_cm3:number;requested_fill_percent:number;capacity_cm3:number;overflow_cm3:number;origin:'analytical_no_drain'}|null;
  warnings:string[];missing:string[];production_approved:false;
}
export interface Snapshot { schema_version:1;engine_version:string;input:DoseRequest;result:DoseResult;sha256:string }
export type Request = {protocol:1;request_id:string} & (
 {method:'hello';params?:Record<string,never>}|{method:'calculate'|'snapshot.make';params:DoseRequest}|{method:'snapshot.verify';params:Snapshot});
export type Response = {protocol:1;request_id:string|null}&({ok:true;result:unknown}|{ok:false;error:{code:string;message:string}});
export function hello(request_id:string):Request { return {protocol:PROTOCOL,request_id,method:'hello',params:{}}; }
