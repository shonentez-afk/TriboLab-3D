import type {ReferenceRow} from './types';

export type CapacityGeometry={bore_mm:number|null;outer_mm:number|null;width_mm:number|null};
const sameCode=(s:string)=>s.trim().replace(/\s+/gu,'').toUpperCase();
const dimensions=['bore_mm','outer_mm','width_mm'] as const;
function positive(n:unknown):n is number{return typeof n==='number'&&Number.isFinite(n)&&n>0}
// Exact maker, designation (including suffix), geometry and construction.
// This is an evidence selector; the original quick calculation stays in Python.
export type CapacityFit={construction:string;metalCage:string};
export function bearingCapacityEvidence(selected:ReferenceRow|null,rows:readonly ReferenceRow[],g:CapacityGeometry,fit?:CapacityFit):ReferenceRow|null{
 if(fit&&(fit.construction!=='open'||fit.metalCage==='no'))return null;
 if(!selected||selected.kind!=='bearing'||selected.construction!=='open'||selected.width_kind!=='B'||selected.source_level==='nominal'||selected.source_level==='prior_reference'||selected.source_level==='user_revision'||!selected.manufacturer.trim()||selected.metal_cage===false||!dimensions.every(k=>positive(g[k])&&selected.dimensions_mm[k]===g[k])||g.outer_mm!<=g.bore_mm!)return null;
 const matches=rows.filter(r=>r.kind==='bearing'&&r.source_level==='manufacturer_web_text'&&r.construction==='open'&&r.width_kind==='B'&&r.family===selected.family&&sameCode(r.manufacturer)===sameCode(selected.manufacturer)&&sameCode(r.designation)===sameCode(selected.designation)&&dimensions.every(k=>r.dimensions_mm[k]===g[k])&&positive(r.mass_kg)&&/^https:\/\//.test(r.source_url));
 if(!matches.length||matches.some(r=>r.metal_cage!==true)||new Set(matches.map(r=>r.mass_kg)).size!==1)return null;
 return matches[0];
}
// Match the displayed 2 decimal places when transferring the approximate
// estimate. Preserve a very small positive estimate rather than rounding to 0.
export function bearingCapacityForInput(value:number){const rounded=Math.round(value*100)/100;return rounded>0?rounded:value;}
