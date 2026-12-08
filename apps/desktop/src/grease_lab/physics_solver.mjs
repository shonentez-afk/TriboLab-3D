/* Lightweight conservative shallow-layer model. Original implementation.
   SI units: radius/width/thickness m; stress Pa; density kg/m3; mass kg; T C.
   Assumptions: attached thin layer on stationary cylindrical substrate, imposed
   surface traction and bulk swirl; independent scalar face mobility. Not CFD. */

'use strict';
const G=9.80665, TAU=2*Math.PI;
const X=[-.9602898564975363,-.7966664774136267,-.5255324099163290,-.1834346424956498,.1834346424956498,.5255324099163290,.7966664774136267,.9602898564975363];
const W=[.1012285362903763,.2223810344533745,.3137066458778873,.3626837833783620,.3626837833783620,.3137066458778873,.2223810344533745,.1012285362903763];
const sum=a=>a.reduce((s,v)=>s+v,0), clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
function validateRheo(a,b,T){return [a.T,a.tau,a.K,a.n,b.T,b.tau,b.K,b.n,T].every(Number.isFinite)&&a.T<b.T&&T>=a.T&&T<=b.T&&[a,b].every(v=>v.tau>=0&&v.K>0&&v.n>=.1&&v.n<=2);}
function rheoAt(a,b,T){if(!validateRheo(a,b,T))return null;let t=(T-a.T)/(b.T-a.T),mix=(u,v)=>u>0&&v>0?Math.exp((1-t)*Math.log(u)+t*Math.log(v)):(1-t)*u+t*v;return {tau:mix(a.tau,b.tau),K:mix(a.K,b.K),n:a.n*(1-t)+b.n*t};}
// Integrate q = integral_0^h (h-z)*gamma(z) dz, tau(z)=S+F*(h-z).
// Split at both yield surfaces so quadrature handles unyielded plug exactly.
function flux(h,F,S,tau,K,n){if(h<=0)return {q:0,gamma:0,mobility:0};let lo=S,hi=S+F*h;if(Math.max(Math.abs(lo),Math.abs(hi))<=tau)return {q:0,gamma:0,mobility:0};let cuts=[0,h];if(F!==0)for(let y of [-tau,tau]){let x=(y-S)/F;if(x>0&&x<h)cuts.push(x);}cuts.sort((a,b)=>a-b);let q=0,g=0,mobility=0;for(let i=1;i<cuts.length;i++){let l=cuts[i-1],r=cuts[i],mid=(l+r)/2,half=(r-l)/2;if(Math.abs(S+F*mid)<=tau)continue;for(let j=0;j<8;j++){let x=mid+half*X[j],v=S+F*x,rate=Math.sign(v)*Math.pow(Math.max(0,Math.abs(v)-tau)/K,1/n),w=W[j]*half;q+=x*rate*w;g+=Math.abs(rate)*w;let excess=Math.abs(v)-tau;if(excess>0)mobility+=x*x*Math.abs(rate)/(n*excess)*w;}}return {q,gamma:g/h,mobility};}
function structure(s,g,dt,tRec,kBreak){let a=1/tRec,b=kBreak*Math.abs(g),eq=a/(a+b);return clamp(eq+(s-eq)*Math.exp(-(a+b)*dt),0,1);}
function thermal(T,dt,Tamb,M,rpm,other,H,C){let P=Math.abs(rpm)*TAU/60*M+other;return H>0?Tamb+(T-Tamb)*Math.exp(-H*dt/C)+P/H*(-Math.expm1(-H*dt/C)):T+P*dt/C;}
function make(p){let {R,B,nt,nz,rho,h,T,pattern='patch'}=p;if(![R,B,rho,h,T].every(Number.isFinite)||R<=0||B<=0||rho<=0||h<0||h/R>.1||!Number.isInteger(nt)||!Number.isInteger(nz)||nt<8||nz<2||nt*nz>2048)throw Error('Invalid geometry or film thickness (h/R > 0.1).');let dtheta=TAU/nt,dx=R*dtheta,dz=B/nz,A=dx*dz,N=nt*nz,m=new Float64Array(N),s=new Float64Array(N).fill(1);for(let z=0;z<nz;z++)for(let i=0;i<nt;i++){let theta=(i+.5)*dtheta,arc=Math.atan2(Math.sin(theta),Math.cos(theta)),ax=(z+.5)/nz,ratio=pattern==='uniform'?1:Math.exp(-.5*((arc/.62)**2+((ax-.28)/.24)**2));m[z*nt+i]=rho*A*h*ratio;}return {R,B,nt,nz,dtheta,dx,dz,A,N,m,s,T,t:0,initial:sum(m),feed:0,drain:0,limited:0,steps:0,maxGamma:0,cent:0,lastDt:0,rho,reason:''};}
function metrics(st){let total=sum(st.m),scale=st.rho*st.A,arr=Array.from(st.m,m=>m/scale),s=total>0?st.m.reduce((v,m,i)=>v+m*st.s[i],0)/total:0,first=sum(st.m.slice(0,st.nt*Math.floor(st.nz/2))),lower=st.m.reduce((v,m,i)=>v+(Math.sin((i%st.nt+.5)*st.dtheta)>0?m:0),0);return {total,error:total-st.initial-st.feed+st.drain,maxH:Math.max(...arr),meanH:total/(scale*st.N),lower:total?lower/total:0,first:total?first/total:0,structure:s,arr};}
function step(st,p,wanted=.02){
 let {rho,rpm,tilt,swirl,traction,tRec,kBreak,residual,feed,drain,feedAngle,rheo,gravity=G}=p;
 if(![rho,rpm,tilt,swirl,traction,tRec,kBreak,residual,feed,drain,feedAngle,gravity,rheo?.tau,rheo?.K,rheo?.n,wanted].every(Number.isFinite)||rho<=0||tRec<=0||kBreak<0||residual<0||residual>1||swirl<0||swirl>1||traction<0||feed<0||drain<0||gravity<0||rheo.tau<0||rheo.K<=0||rheo.n<.1||rheo.n>2||wanted<=0)throw Error('Invalid physics parameters.');
 if(metrics(st).maxH*(st.rho/rho)/st.R>.100001)throw Error('Thin-layer limit exceeded (h/R > 0.1).');st.rho=rho;let {R,nt,nz,N,A,dx,dz,dtheta,m,s}=st, h=Array.from(m,v=>v/(rho*A)),pressure=new Float64Array(N),gLocal=new Float64Array(N),out=new Float64Array(N),edges=[];
 let omega=rpm*TAU/60,cent=R*(swirl*omega)**2,gy=gravity*Math.cos(tilt),gz=gravity*Math.sin(tilt),S=traction*rpm;let maxDiffX=0,maxDiffZ=0;
 for(let k=0;k<N;k++){let theta=(k%nt+.5)*dtheta;pressure[k]=rho*Math.max(0,cent+gy*Math.sin(theta))*h[k];}
 function face(i,j,dist,width,F,stress,axial){let hd=(h[i]+h[j])/2,sl=(s[i]+s[j])/2,factor=residual+(1-residual)*sl,force=F-(pressure[j]-pressure[i])/dist,yt=rheo.tau*factor,K=rheo.K*Math.max(.01,factor),rf=flux(hd,force,stress,yt,K,rheo.n),sign=Math.sign(rf.q);if(sign){let donor=sign>0?i:j;if(h[donor]<hd){rf=flux(h[donor],force,stress,yt,K,rheo.n);if(Math.sign(rf.q)!==sign)rf={q:0,gamma:0,mobility:0};}}let rate=rf.q*width*rho;if(!Number.isFinite(rate)||!Number.isFinite(rf.gamma)||!Number.isFinite(rf.mobility))throw Error('Rate overflow; check parameters.');let diff=rf.mobility*rho*(cent+Math.abs(gy));if(axial)maxDiffZ=Math.max(maxDiffZ,diff);else maxDiffX=Math.max(maxDiffX,diff);gLocal[i]=Math.max(gLocal[i],rf.gamma);gLocal[j]=Math.max(gLocal[j],rf.gamma);if(rate!==0){let a=rate>0?i:j,b=rate>0?j:i,v=Math.abs(rate);if(m[a]>1e-18){edges.push([a,b,v]);out[a]+=v;}}}
 for(let z=0;z<nz;z++)for(let i=0;i<nt;i++){let k=z*nt+i,j=z*nt+(i+1)%nt;face(k,j,dx,dz,rho*gy*Math.cos((i+1)*dtheta),S);if(z<nz-1)face(k,k+nt,dz,dx,rho*gz,0,true);}
 // Conservative donor limit and approximate explicit diffusion stability bound.
 // Never force an unstable minimum step: stop and ask for gentler inputs.
 let dt=Math.min(.025,wanted),stiff=maxDiffX/(dx*dx)+maxDiffZ/(dz*dz);if(stiff>0)dt=Math.min(dt,.18/stiff);for(let k=0;k<N;k++)if(out[k]>0)dt=Math.min(dt,.22*m[k]/out[k]);if(dt<1e-7)throw Error('Time step too small for lightweight model.');
 let factor=new Float64Array(N).fill(1),dm=new Float64Array(N),ds=new Float64Array(N);for(let k=0;k<N;k++)if(out[k]*dt>m[k]){factor[k]=m[k]/(out[k]*dt);st.limited++;}
 for(let [a,b,v] of edges){let f=v*dt*factor[a],q=f*s[a];dm[a]-=f;dm[b]+=f;ds[a]-=q;ds[b]+=q;}
 for(let k=0;k<N;k++){let old=m[k],mass=Math.max(0,old+dm[k]),structured=old*s[k]+ds[k];m[k]=mass;s[k]=structure(mass>1e-18?clamp(structured/mass,0,1):1,gLocal[k],dt,tRec,kBreak);}
 // Prescribed mass flow, NOT a leakage model. Feed spread across 3 angular cells.
 let a=feedAngle%TAU;if(a<0)a+=TAU;let center=Math.floor(a/dtheta)%nt,added=feed*dt/3;for(let off=-1;off<=1;off++){let i=(center+off+nt)%nt,old=m[i];m[i]+=added;if(m[i]>0)s[i]=(old*s[i]+added)/m[i];}st.feed+=feed*dt;
 let start=(nz-1)*nt,avail=sum(m.slice(start));let take=Math.min(avail,drain*dt);if(avail>0)for(let i=start;i<N;i++)m[i]*=1-take/avail;st.drain+=take;
 st.t+=dt;st.steps++;st.lastDt=dt;st.maxGamma=Math.max(...gLocal);st.cent=cent;return dt;
}
const api={G,flux,rheoAt,structure,thermal,make,step,metrics};
export default api;
