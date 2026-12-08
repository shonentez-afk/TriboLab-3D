import type {StudyContext} from './bridge';
import type {fitHB} from './engineering.mjs';
export type FitSide='A'|'B';
export type FitSlot='a'|'b';
export type FitEvidence={schema:'tribolab.hb-fit';version:1;approved:false;material:StudyContext['material'];temperature_C:number;source:string;fit:ReturnType<typeof fitHB>;points:number[][]};
export type FitBank=Record<FitSide,Partial<Record<FitSlot,FitEvidence>>>;
