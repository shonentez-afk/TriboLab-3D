// Illustrative section mask ONLY: not a volume, a level or a CFD model.
// All input meshes are already hash-checked and in metres.
function transformed(part){
 const p=part.positions,m=part.matrix,v=new Float64Array(p.length);
 for(let i=0;i<p.length;i+=3){const x=p[i],y=p[i+1],z=p[i+2];v[i]=m[0]*x+m[4]*y+m[8]*z+m[12];v[i+1]=m[1]*x+m[5]*y+m[9]*z+m[13];v[i+2]=m[2]*x+m[6]*y+m[10]*z+m[14];}
 return v;
}
function segmentsAt(part,x){
 const v=transformed(part),n=part.indices?.length??v.length/3,ix=part.indices,seg=[];
 let zmin=Infinity,zmax=-Infinity;
 for(let i=2;i<v.length;i+=3){zmin=Math.min(zmin,v[i]);zmax=Math.max(zmax,v[i]);}
 for(let i=0;i<n;i+=3){
  const a=3*(ix?ix[i]:i),b=3*(ix?ix[i+1]:i+1),c=3*(ix?ix[i+2]:i+2),hits=[];
  for(const [j,k] of [[a,b],[b,c],[c,a]]){
   const q=v[j]-x,r=v[k]-x;if((q>0)===(r>0))continue;
   const t=q/(q-r);hits.push([v[j+1]+t*(v[k+1]-v[j+1]),v[j+2]+t*(v[k+2]-v[j+2])]);
  }
  if(hits.length===2&&Math.hypot(hits[0][0]-hits[1][0],hits[0][1]-hits[1][1])>1e-12)seg.push(hits);
 }
 return {name:part.name,seg,zmin,zmax};
}
function intervals(part,z){
 const hits=[];
 for(const [a,b] of part.seg){if((z>=a[1])===(z>=b[1]))continue;const t=(z-a[1])/(b[1]-a[1]);hits.push(a[0]+t*(b[0]-a[0]));}
 hits.sort((a,b)=>a-b);
 const unique=[];for(const y of hits)if(!unique.length||y-unique[unique.length-1]>1e-8)unique.push(y);
 if(unique.length%2)return null; // ambiguous/open contour: skip row
 const out=[];for(let i=0;i<unique.length;i+=2)if(unique[i+1]-unique[i]>1e-8)out.push([unique[i],unique[i+1]]);
 return out;
}
function uniquePart(parts,names){const selected=parts.filter(p=>names.includes(p.name));return selected.length===1?selected[0]:null;}
function hash(row,col){let x=(Math.imul(row+1,73856093)^Math.imul(col+1,19349663))>>>0;x=Math.imul(x^(x>>>16),0x45d9f3b);x=Math.imul(x^(x>>>16),0x45d9f3b);return (x^(x>>>16))>>>0;}
export function buildSectionMask(parts,section,request){
 const empty={bearing:[],housing:[],step:0,x:0,contours:[]};
 if(!section||section.axis!=='z'||!Array.isArray(section.center)||section.center.length!==3||!section.center.every(Number.isFinite)||parts.length>128)return empty;
 const {d,D,B,shaft}=request;
 if(![d,D,B].every(v=>Number.isFinite(v)&&v>0)||d>=D||B>D||D>1500)return empty;
 const [cx,cy,cz]=section.center,R=D/2000,r=d/2000,half=B/2000;
 const step=Math.min((R-r)/32,half/25);
 if(!Number.isFinite(step)||step<1e-7)return empty;
 const x=cx+Math.min(step*.27,0.0001);
 const slices=parts.map(p=>segmentsAt(p,x));
 const inner=uniquePart(slices,['InnerRing','BearingInner']),outer=uniquePart(slices,['OuterRing','BearingOuter']);
 if(!inner||!outer)return empty;
 const wall=uniquePart(slices,['Cap']),left=uniquePart(slices,['SealLeft']),right=uniquePart(slices,['SealRight']),axle=uniquePart(slices,['Shaft']);
 const housingOK=Number.isFinite(shaft)&&shaft>0&&shaft<=d&&wall&&left&&right&&axle&&left.zmax<cz-half&&right.zmin>cz+half&&right.zmin-left.zmax<=8*half;
 const zlo=housingOK?left.zmax:cz-half,zhi=housingOK?right.zmin:cz+half,margin=step*.44,drawHalf=step*.42;
 const bearing=[],housing=[],nr=Math.ceil((zhi-zlo)/step);
 if(nr>600)return empty;
 for(let row=0;row<nr;row++){
  const z=zlo+(row+.5)*step;if(z-margin<zlo||z+margin>zhi)continue;
  const scans=[z-margin,z,z+margin].map(zz=>slices.map(p=>intervals(p,zz)));
  if(scans.some(s=>s.some(v=>v===null)))continue;
  const idx=p=>slices.indexOf(p),radial=is=>is.filter(v=>v[1]>cy+1e-8),regions=[];
  if(z-margin>=cz-half&&z+margin<=cz+half){
   const ir=scans.map(s=>radial(s[idx(inner)])),or=scans.map(s=>radial(s[idx(outer)]));
   if(ir.every(a=>a.length===1)&&or.every(a=>a.length===1)){
    const lo=Math.max(cy+r,...ir.map(a=>a[0][1])),hi=Math.min(cy+R,...or.map(a=>a[0][0]));
    if(hi>lo)regions.push([lo,hi,bearing]);
   }
  }
  if(housingOK){
   const walls=scans.map(s=>radial(s[idx(wall)])),shafts=scans.map(s=>radial(s[idx(axle)]));
   if(walls.every(a=>a.length>=1)&&shafts.every(a=>a.length===1)){
    const hi=Math.min(...walls.map(a=>a[0][0]),cy+R*2.5);
    const lo=Math.max(cy+shaft/2000,...shafts.map(a=>a[0][1]),Math.abs(z-cz)<=half+margin?cy+R:cy);
    if(hi>lo)regions.push([lo,hi,housing]);
   }
  }
  for(const [lo,hi,out] of regions){
   const col0=Math.max(0,Math.ceil((lo-cy+margin)/step-.5)),col1=Math.min(300,Math.floor((hi-cy-margin)/step-.5));
   for(let col=col0;col<=col1;col++){
    const y=cy+(col+.5)*step;
    if(scans.some(s=>s.some(intervals=>intervals.some(([a,b])=>a<y+margin&&b>y-margin))))continue;
    out.push({y,z,half:drawHalf,rank:hash(row,col)});
   }
  }
 }
 bearing.sort((a,b)=>a.rank-b.rank);housing.sort((a,b)=>a.rank-b.rank);
 const contourCount=slices.reduce((n,p)=>n+p.seg.length,0);
 return {bearing,housing,step,x,contours:contourCount<=50000?slices.flatMap(p=>p.seg):[]};
}
export function paintCount(cells,percent){return typeof percent==='number'&&Number.isFinite(percent)&&percent>=0&&percent<=100?Math.round(cells.length*percent/100):null;}


// The enlarged drawing uses the same section cells and triangle intersections
// as WebGL. It is not a second geometry model, filled 3D volume, or CFD field.
export const FILL_COLOR='#f2a100',EMPTY_COLOR='#167c86';
export function sectionPresentation(mask,section,request){
 if(!section||!mask||!(mask.step>0))return null;
 const zones=['bearing','housing'].map(zone=>({zone,cells:mask[zone],count:paintCount(mask[zone],request.fractions[zone])})).filter(v=>v.count!==null&&v.cells.length);
 if(!zones.length)return null;
 const [cx,cy,cz]=section.center;
 function bounds(rows){
  let y0=Infinity,y1=-Infinity,z0=Infinity,z1=-Infinity;
  for(const row of rows)for(const c of row.cells){y0=Math.min(y0,c.y-c.half);y1=Math.max(y1,c.y+c.half);z0=Math.min(z0,c.z-c.half);z1=Math.max(z1,c.z+c.half);}
  return {y0,y1,z0,z1};
 }
 const all=bounds(zones);
 const focus={center:[mask.x,(all.y0+all.y1)/2,(all.z0+all.z1)/2],radius:Math.hypot(all.y1-all.y0,all.z1-all.z0)/2};
 function view(rows,title){
  const b=bounds(rows),pad=Math.max(mask.step*3,Math.max(b.y1-b.y0,b.z1-b.z0)*.08);
  const y0=b.y0-pad,y1=b.y1+pad,z0=b.z0-pad,z1=b.z1+pad;
  const X=z=>Number(((z-cz)*1000).toFixed(3)),Y=y=>Number(((cy-y)*1000).toFixed(3));
  const viewBox=[X(z0),Y(y1),Number(((z1-z0)*1000).toFixed(3)),Number(((y1-y0)*1000).toFixed(3))].join(' ');
  const paths=[[],[]];
  for(const row of rows)row.cells.forEach((c,i)=>{
   const w=Number((2*c.half*1000).toFixed(3));
   paths[i<row.count?0:1].push('M'+X(c.z-c.half)+' '+Y(c.y+c.half)+'h'+w+'v'+w+'h-'+w+'Z');
  });
  const contours=mask.contours.filter(([a,b])=>Math.max(a[0],b[0])>=y0&&Math.min(a[0],b[0])<=y1&&Math.max(a[1],b[1])>=z0&&Math.min(a[1],b[1])<=z1)
   .map(([a,b])=>'M'+X(a[1])+' '+Y(a[0])+'L'+X(b[1])+' '+Y(b[0])).join('');
  return {title,viewBox,grease:paths[0].join(''),empty:paths[1].join(''),contours,painted:rows.reduce((n,r)=>n+r.count,0),cells:rows.reduce((n,r)=>n+r.cells.length,0)};
 }
 return {focus,views:mask.contours.length?[view(zones,zones.length===2?'Подшипник и корпус':zones[0].zone==='bearing'?'Подшипник':'Корпус'),...(zones.length===2?[view(zones.filter(v=>v.zone==='bearing'),'Подшипник крупно')]:[])]:[]};
}
