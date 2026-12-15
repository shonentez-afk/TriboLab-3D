// The registry contract is checked against ASSEMBLY_REV and ASSEMBLY_REVISIONS in Python CI.
// A current report can create studies; a supported historical report can only replay/import them.
import contract from './comparison_dependencies.json';
export const currentReportRevision=contract.report_revision;
export function studyAccess(revision:string):{current:boolean;replayable:boolean}{
 const current=revision===currentReportRevision;
 return {current,replayable:current||contract.historical_study_revisions.includes(revision)};
}
