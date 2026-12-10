import type {StudyContext} from './study_core.mjs';
import type {Catalog} from '../types';
export type DensityPoint={rho_kg_m3:number;temperature_C:number|null;origin:'stated_density'|'context_density'|'catalog_density';reference:string};
export function optionalDecimal(raw:string,lo:number,hi:number):{value:number|null;issue:string|null};
export function densityPoint(m:StudyContext['material']|null,catalog:Catalog|null|undefined):DensityPoint|null;
export function quantities(point:DensityPoint|null,mass_g:number|null,volume_cm3:number|null):{volume_cm3:number|null;mass_g:number|null};
export function lineScreen(diameter_mm:number|null,length_m:number|null,delta_p_bar:number|null):{volume_cm3:number|null;wall_Pa:number|null};
export function temperatureDifference(working_C:number|null,ambient_C:number|null):number|null;
