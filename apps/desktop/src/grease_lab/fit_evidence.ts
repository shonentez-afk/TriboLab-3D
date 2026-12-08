import type {StudyContext} from './bridge';
import type {fitHB} from './engineering.mjs';
export type FitSide='A'|'B';
export type FitSlot='a'|'b';
export type FitEvidence={schema:'tribolab.hb-fit';version:1;approved:false;material:StudyContext['material'];temperature_C:number;source:string;fit:ReturnType<typeof fitHB>;points:number[][]};
export type FitEntry={id:string;created:string;digest:string;material_sha256:string;temperature_C:number;source:string;rmse_Pa:number;points:number;model:string};
export type StoredFit=FitEvidence&{record:FitEntry};
export type FitReply={record:FitEntry;evidence:FitEvidence};
export type FitBank=Record<FitSide,Partial<Record<FitSlot,StoredFit>>>;
export function sameMaterial(a:StudyContext['material'],b:StudyContext['material']){
 const keys=Object.keys(a) as (keyof StudyContext['material'])[];
 return keys.length===Object.keys(b).length&&keys.every(k=>Object.is(a[k],b[k])||a[k]===b[k]);
}
