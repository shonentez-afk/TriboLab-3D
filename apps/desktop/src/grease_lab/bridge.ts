import api from './study_core.mjs';
import type {HostCalcInput, StudyContext} from './study_core.mjs';
export type {StudyContext, PairSpec, PairResult, GreaseProfile, HB, SampleMetrics} from './study_core.mjs';
/** Maps the existing TriboLab CalcInput structurally. Unknowns stay null. */
export function contextFromHost(input:HostCalcInput, revision=''):StudyContext {
 return api.fromCalcInput(input,revision);
}
export function validateContext(raw:unknown):StudyContext {return api.context(raw);}
