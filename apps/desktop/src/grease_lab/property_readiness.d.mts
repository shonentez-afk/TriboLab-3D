import type {StudyContext} from './study_core.mjs';
import type {Catalog} from '../types';
export type ReadinessState='known'|'unverified'|'ready'|'conditional'|'missing'|'outside'|'input';
export type ReadinessRow={id:string;label:string;state:ReadinessState;value:string|null;detail:string};
export type ResearchRow={id:string;label:string;available:string;scope:string;source:string};
export type ReadinessSide={side:'A'|'B';name:string;reference:string;properties:ReadinessRow[];tasks:ReadinessRow[]};
export type ReadinessMap={common:{properties:ReadinessRow[];tasks:ReadinessRow[]};sides:ReadinessSide[];research:readonly ResearchRow[];approved:false};
export const researchReadiness:readonly ResearchRow[];
export function readinessMap(context:StudyContext,second:StudyContext['material']|null,catalog?:Catalog|null):ReadinessMap;
