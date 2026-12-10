import type {GuideSpec} from './method_guide';
import type {Param} from './types';
export type PlanningMetric={key:string;label:string;unit:string;deps:string[];formula:string;value:number|boolean|null;issues:{key:string;label:string;reason:string}[]};
export function planningPrimary(id:string):string[]|null;
export function planningProgress(spec:GuideSpec,params:Record<string,Param>):{method_id:string;scope:'independent_preview';production_approved:false;report_compatible:false;rows:PlanningMetric[]}|null;
