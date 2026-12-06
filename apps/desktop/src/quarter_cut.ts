import type {CadGeometry} from './cad_reference';
export type QuarterAxis='x'|'y'|'z';
export type QuarterSection={axis:QuarterAxis;center:[number,number,number]};
type Bounds=Pick<CadGeometry,'min'|'max'|'sizeMm'>;
const axes:QuarterAxis[]=['x','y','z'];
// The bearing itself, not the asymmetric housing envelope, determines the
// shaft centre and axial direction. Fail closed if dimensions are ambiguous.
export function bearingQuarterSection(g:Bounds,D:number,B:number):QuarterSection|null{
 if(!Number.isFinite(D)||!Number.isFinite(B)||D<=0||B<=0||g.min.length!==3||g.max.length!==3||g.sizeMm.length!==3)return null;
 const lengths=g.max.map((v,i)=>(v-g.min[i])*1000);
 if(!lengths.every((v,i)=>Number.isFinite(v)&&v>0&&Math.abs(v-g.sizeMm[i])<=.05))return null;
 const close=(a:number,b:number)=>Math.abs(a-b)<=Math.max(.10,b*.003);
 const candidates=axes.filter((_,i)=>close(lengths[i],B)&&lengths.every((v,j)=>j===i||close(v,D)));
 if(candidates.length!==1)return null;
 const center=g.min.map((v,i)=>(v+g.max[i])/2) as [number,number,number];
 return {axis:candidates[0],center};
}
// Three.js clips negative signed distances. Intersection clipping removes
// only the positive-positive radial quadrant (90 degrees), not both halves.
export function quarterPlaneParameters(section:QuarterSection,displayCenter:readonly number[],scale:number){
 return axes.flatMap((axis,i)=>{
  if(axis===section.axis)return [];
  const normal:[number,number,number]=[0,0,0];normal[i]=-1;
  return [{normal,constant:(section.center[i]-displayCenter[i])*scale}];
 });
}
