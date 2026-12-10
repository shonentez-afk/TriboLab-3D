/* New analytical models, not copied from the unavailable standalone L1 source.
 * Formula metadata and units are deliberately explicit. No NLGI -> rheology.
 */
export const revision='grease-l1/0.1';
export const sources={
 viscosity:{formula:'log10(log10(ν+0.7)) = A − B log10(T_K)',source:'Walther two-point approximation (ASTM D341), limited to 40–100 °C and ν>2 mm²/s',url:'https://www.astm.org/d0341-20.html',validation:'analytical limits only'},
 kappa:{formula:'ν₁ = 45000 n⁻⁰·⁸³ dₘ⁻⁰·⁵ (n<1000); 4500 n⁻⁰·⁵ dₘ⁻⁰·⁵ (n≥1000); κ=ν/ν₁',source:'A Century of Rolling Bearing Life Formula, Machines 2024, eq. 21; SKF B.3 viscosity ratio',url:'https://doi.org/10.3390/machines12070444',validation:'formula verification, not suitability'},
 density:{formula:'ρ(T)=ρ_ref/[1+β(T−T_ref)]',source:'Constant volumetric expansion approximation; β and valid range from measurement',url:'',validation:'analytic approximation'},
 rheology:{formula:'HB τ=τy+Kγⁿ; Bingham τ=τy+μpγ; Casson τ=(√τy+√(μcγ))²; μapp=τ/γ',source:'OpenFOAM transport/rheology models §8.3 (uncapped dynamic-stress laws here); HB WES 2026 eq.12',url:'https://doc.cfd.direct/openfoam/user-guide/transport-rheology',validation:'analytic flow curves only'},
 pipe:{formula:'τw=ΔpR/(2L); Q=π∫r²γ(r)dr; Bingham: Q=πR⁴Δp/(8μL)(1−4a/3+a⁴/3), a=τy/τw',source:'Fully developed laminar circular pipe, Buckingham–Reiner; DOI 10.1016/j.petrol.2011.01.015',url:'https://doi.org/10.1016/j.petrol.2011.01.015',validation:'ideal straight isothermal pipe only'},
 heat:{formula:'C dT/dt=P−H(T−Ta); P=2π|n|M/60+Pother',source:'First law, lumped thermal capacity and linear loss; measured torque, H and C',url:'',validation:'analytical constant-condition balance'},
 penetration:{formula:'Δp=p_after−p_before (0.1 mm)',source:'ISO 2137 / ASTM D217; same protocol and temperature required; no invented cone force model',url:'',validation:'comparison of provided measurements only'},
 ehl:{formula:'hmin/Rx=3.63 U^0.68 G^0.49 W^−0.073(1−exp(−0.68k))',source:'Hamrock–Dowson, fully flooded isothermal elliptical contact, NASA-TM-81696',url:'https://ntrs.nasa.gov/citations/19830005187',validation:'dimensionless reference correlation, not grease starvation'},
};
const num=(v,label,lo=-Infinity,hi=Infinity)=>{if(typeof v!=='number'||!Number.isFinite(v)||v<lo||v>hi)throw Error(label);return v;};
const positive=(v,label)=>num(v,label,Number.MIN_VALUE);
const text=(v,label)=>{if(typeof v!=='string'||!v.trim())throw Error(label);return v.trim()};
export function viscosityAt(nu40,nu100,T){
 num(nu40,'ν40 > 2 мм²/с',2.000001,1e6);num(nu100,'ν100 > 2 мм²/с',2.000001,nu40);
 num(T,'Интерполяция только 40–100 °C',40,100);
 const f=v=>Math.log10(Math.log10(v+.7));
 const x=Math.log10(T+273.15),x0=Math.log10(313.15),x1=Math.log10(373.15);
 const y=f(nu40)+(f(nu100)-f(nu40))*(x-x0)/(x1-x0);
 return 10**(10**y)-.7;
}
// Reference viscosity is independent of the lubricant's TDS and temperature.
// Keep the original domain and arithmetic used by the complete L1 assessment.
export function referenceViscosity({d,D,rpm}){
 num(d,'d > 0 мм',.001,10000);num(D,'D > d',.001,10000);if(D<=d)throw Error('D должно быть больше d');
 num(rpm,'Нужна ненулевая частота вращения',-1e6,1e6);const n=Math.abs(rpm);
 // Explicit engineering screening domain, not claimed standard validity at extremes.
 num(n,'Рабочий диапазон оценки 1–100 000 об/мин',1,100000);
 const dm=(d+D)/2;const nu1=(n<1000?45000*n**(-.83):4500*n**(-.5))*dm**(-.5);
 return {dm_mm:dm,nu1_mm2_s:nu1};
}
export function viscosityAssessment({d,D,rpm,T,nu40,nu100}){
 const {dm_mm:dm,nu1_mm2_s:nu1}=referenceViscosity({d,D,rpm});
 const nu=viscosityAt(nu40,nu100,T);
 return {dm_mm:dm,nu_mm2_s:nu,nu1_mm2_s:nu1,kappa:nu/nu1,approved:false};
}
// Read-only partial engineering screen. Missing inputs remain null; an
// exact TDS endpoint is a passport value, never a one-point extrapolation.
// This is NOT a complete L1 record or an approval. No persistence schema changes.
export function practicalScreen({d,D,rpm,T,nu40,nu100,reference,tMin,tMax}){
 const present=(v,lo,hi)=>typeof v==='number'&&Number.isFinite(v)&&v>=lo&&v<=hi;
 const dm=present(d,.001,10000)&&present(D,.001,10000)&&D>d?(d+D)/2:null;
 const speed=dm!==null&&present(rpm,-1e6,1e6)?dm*Math.abs(rpm):null;
 let nu1=null,nu=null,origin=null;
 try{nu1=referenceViscosity({d,D,rpm}).nu1_mm2_s}catch{}
 if(typeof reference==='string'&&reference.trim()){
  if(nu40!=null&&nu100!=null){
   try{nu=viscosityAt(nu40,nu100,T);origin='interpolated'}catch{}
  }else if(T===40&&nu100==null&&present(nu40,2.000001,1e6)){nu=nu40;origin='tds40'}
  else if(T===100&&nu40==null&&present(nu100,2.000001,1e6)){nu=nu100;origin='tds100'}
 }
 const outside=typeof T==='number'&&((typeof tMin==='number'&&T<tMin)||(typeof tMax==='number'&&T>tMax));
 return {dm_mm:dm,speed_mm_rpm:speed,nu1_mm2_s:nu1,nu_mm2_s:nu,nu_origin:origin,kappa:nu!==null&&nu1!==null&&!outside?nu/nu1:null,outside_tds:outside,approved:false};
}
export function densityAt({rho,Tref,beta,T,Tmin,Tmax,source}){
 text(source,'Укажите источник β и диапазон T');positive(rho,'ρref > 0 кг/м³');num(beta,'β, 1/K',0,.003);
 num(Tmin,'Tmin',-100,300);num(Tmax,'Tmax',Tmin,300);num(Tref,'Tref в диапазоне',Tmin,Tmax);num(T,'T в диапазоне измерений',Tmin,Tmax);
 const denominator=1+beta*(T-Tref);positive(denominator,'Недопустимый объёмный коэффициент');
 return positive(rho/denominator,'Плотность вне численного диапазона');
}
export function flowCurve({model,tau,K,n},gamma){
 positive(gamma,'Скорость сдвига > 0 с⁻¹');num(tau,'τy ≥ 0 Па',0,1e7);positive(K,'K/μ > 0');
 let stress;if(model==='HB')stress=tau+K*gamma**num(n,'n от 0.1 до 2',.1,2);
 else if(model==='Bingham')stress=tau+K*gamma;
 else if(model==='Casson')stress=(Math.sqrt(tau)+Math.sqrt(K*gamma))**2;
 else if(model==='PowerLaw')stress=K*gamma**num(n,'n от 0.1 до 2',.1,2);
 else throw Error('Неизвестный закон течения');
 return {stress_Pa:positive(stress,'Переполнение'),apparent_Pa_s:positive(stress/gamma,'Вязкость вне численного диапазона')};
}
// Deterministic constrained least squares for HB, stress residual in Pa.
// For fixed n solve linear regression with tau>=0, K>0; search 0.1..2.
export function fitHB(points){
 if(!Array.isArray(points)||points.length<4||points.length>5000)throw Error('Нужно 4–5000 точек γ, τ при одной температуре');
 const data=points.map(p=>[num(p[0],'γ > 0',1e-6,1e6),num(p[1],'τ > 0',1e-9,1e8)]);
 const gs=data.map(p=>p[0]),lo=Math.min(...gs),hi=Math.max(...gs);
 if(new Set(gs).size<4||hi/lo<2)throw Error('Нужно 4 разные скорости сдвига, диапазон не менее двукратного');
 const fit=n=>{const x=data.map(p=>p[0]**n),N=data.length;
  // Centred regression avoids catastrophic cancellation in NΣx²-(Σx)².
  const mx=x.reduce((s,v)=>s+v,0)/N,my=data.reduce((s,p)=>s+p[1],0)/N;
  const variance=x.reduce((s,v)=>s+(v-mx)**2,0),cov=x.reduce((s,v,i)=>s+(v-mx)*(data[i][1]-my),0);
  let K=cov/variance,tau=my-K*mx;
  if(!(K>0))return {error:Infinity,n,K:0,tau:0};
  if(tau<0){tau=0;K=x.reduce((s,v,i)=>s+v*data[i][1],0)/x.reduce((s,v)=>s+v*v,0)}
  const error=x.reduce((s,v,i)=>s+(tau+K*v-data[i][1])**2,0);return {error,n,K,tau}
 };
 let best=fit(.1);for(let i=1;i<=190;i++){const f=fit(.1+i*.01);if(f.error<best.error)best=f}
 let a=Math.max(.1,best.n-.01),b=Math.min(2,best.n+.01);
 for(let i=0;i<60;i++){let x=a+(b-a)/3,y=b-(b-a)/3;if(fit(x).error<fit(y).error)b=y;else a=x}
 const final=fit((a+b)/2);if(final.error<best.error)best=final;
 if(!Number.isFinite(best.error)||best.K<=0)throw Error('Данные не дают допустимый HB fit');
 return {tau:best.tau,K:best.K,n:best.n,rmse_Pa:Math.sqrt(best.error/data.length),gamma_min:lo,gamma_max:hi,points:data.length,approved:false};
}
export function pipeHB({radius_m,length_m,delta_p_Pa,tau,K,n}){
 const R=positive(radius_m,'R > 0 м'),L=positive(length_m,'L > 0 м'),dp=num(delta_p_Pa,'Δp ≥ 0 Па',0,1e9);
 num(tau,'τy ≥ 0 Па',0,1e7);positive(K,'K > 0');num(n,'n 0.1–2',.1,2);
 const wall=dp*R/(2*L),threshold=2*L*tau/R;
 if(wall<=tau)return {flow_m3_s:0,wall_Pa:wall,start_Pa:threshold,plug_fraction:1,approved:false};
 const a=tau/wall,b=1-a,p=1/n;
 const Q=Math.PI*R**3*((wall-tau)/K)**p*b*(a*a/(p+1)+2*a*b/(p+2)+b*b/(p+3));
 return {flow_m3_s:num(Q,'Расход вне численного диапазона',0),wall_Pa:wall,start_Pa:threshold,plug_fraction:a,approved:false};
}
export function thermalBalance({T0,Ta,rpm,torque_Nm,other_W,H_W_K,C_J_K,seconds}){
 num(T0,'T0',-100,300);num(Ta,'Ta',-100,300);num(rpm,'n',-1e6,1e6);num(torque_Nm,'M ≥ 0 Н·м',0,1e7);num(other_W,'Pother ≥ 0 Вт',0,1e9);num(H_W_K,'H ≥ 0 Вт/К',0,1e9);positive(C_J_K,'C > 0 Дж/К');num(seconds,'t ≥ 0 с',0,1e7);
 const P=Math.abs(rpm)*2*Math.PI/60*torque_Nm+other_W,H=H_W_K,C=C_J_K,t=seconds;
 const x=H*t/C;
 // f=(1-exp(-x))/x. Evaluate 1-f directly near zero to avoid cancellation.
 // Independent integral H∫(T-Ta)dt = H(T0-Ta)t*f + P*t*(1-f).
 const oneMinusF=x<1e-4?x*(.5+x*(-1/6+x*(1/24-x/120))):1-(-Math.expm1(-x))/x;
 const f=x<1e-4?1-oneMinusF:(-Math.expm1(-x))/x;
 const T=T0+(P-H*(T0-Ta))*t/C*f;
 const input=P*t,stored=C*(T-T0),loss=H*(T0-Ta)*t*f+P*t*oneMinusF;
 for(const v of [T,P,input,stored,loss])num(v,'Тепловой баланс вне численного диапазона');
 return {temperature_C:T,power_W:P,input_J:input,stored_J:stored,loss_J:loss,balance_J:input-stored-loss,approved:false};
}
export function penetrationChange({before,after,source}){
 text(source,'Нужен протокол испытания');num(before,'Пенетрация до',0,1000);num(after,'Пенетрация после',0,1000);
 return {delta_01mm:after-before,approved:false};
}
// Dimensionless EHL inputs deliberately explicit, no automatic inference of
// single-contact load or entrainment from overall bearing load/speed.
export function ehlReference({U,G,W,k,Rx_m,rq1_m,rq2_m}){
 positive(U,'U > 0');positive(G,'G > 0');positive(W,'W > 0');num(k,'k 1–8',1,8);positive(Rx_m,'Rx > 0 м');
 num(rq1_m,'Rq1 ≥ 0 м',0);num(rq2_m,'Rq2 ≥ 0 м',0);const rq=Math.hypot(rq1_m,rq2_m);
 positive(rq,'Нужна ненулевая суммарная шероховатость');
 const h=3.63*U**.68*G**.49*W**(-.073)*(-Math.expm1(-.68*k))*Rx_m;
 positive(h,'Толщина вне численного диапазона');
 return {h_min_m:h,lambda:positive(h/rq,'λ вне численного диапазона'),approved:false};
}
