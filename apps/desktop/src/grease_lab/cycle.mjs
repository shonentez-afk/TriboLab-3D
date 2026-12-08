/* Piecewise-constant engineering cycle, SI internally. Not a CFD solver.
 * Oil inventory is an explicitly calibrated four-compartment balance, not a
 * constitutive grease-bleed law or a prediction from static oil separation.
 * State [bound, reservoir, contact, lost] in kg. All rates in 1/s.
 */
import {thermalBalance,viscosityAt,viscosityAssessment} from './engineering.mjs';
export const MODEL='grease-cycle/0.1';
export const MODEL_SOURCES={
 thermal:'First law: C dT/dt=P-H(T-Ta), P=2π|rpm|M/60+Pother. Constant C; per-phase constant torque, speed, ambient and H.',
 oil:'Phenomenological inventory: B→R→C→loss, with measured first-order transfer rates. Lugt, A Review on Grease Lubrication in Rolling Bearings, DOI 10.1080/10402000802687940 (mechanism, not coefficients).',
 limitation:'ASTM D6184-22 and ASTM D1742-24 do not predict dynamic service oil separation. Do not derive rates from static separation or NLGI. No film thickness or bearing life is inferred from the oil inventory.',
};
const number=(v,label,lo,hi)=>{if(typeof v!=='number'||!Number.isFinite(v)||v<lo||v>hi)throw Error(label);return v;};
const str=(v,label,max=1000)=>{if(typeof v!=='string'||!v.trim()||v.length>max||/[\u0000-\u001f]/.test(v))throw Error(label);return v.trim()};
const sum=a=>a.reduce((s,v)=>s+v,0);
const I=()=>Array.from({length:4},(_,i)=>Array.from({length:4},(_,j)=>Number(i===j)));
const multiply=(a,b)=>a.map(row=>Array.from({length:4},(_,j)=>row.reduce((s,x,k)=>s+x*b[k][j],0)));
function normalizeColumns(a){for(let j=0;j<4;j++){let s=0;for(let i=0;i<4;i++)s+=a[i][j];if(!(s>0&&Number.isFinite(s)))throw Error('Нарушена нормировка переноса');for(let i=0;i<4;i++)a[i][j]/=s;}return a}
// Exact exponential for a linear compartment model via uniformization and
// scaling/squaring. For μ≤8, the omitted Poisson tail after 64 terms < 1e-30.
// All entries stay nonnegative; column normalization controls roundoff.
export function oilTransition(state,rates,seconds){
 if(!Array.isArray(state)||state.length!==4||!Array.isArray(rates)||rates.length!==3)throw Error('Нужны четыре массы и три скорости');
 const m=state.map(x=>number(x,'Масса масла, кг',0,1e7)),k=rates.map(x=>number(x,'Скорость переноса, 1/с',0,10));number(seconds,'Длительность, с',0,1e7);
 const q=Math.max(...k);if(q===0||seconds===0)return m.slice();
 const scale=Math.max(0,Math.ceil(Math.log2(q*seconds/8))),mu=q*seconds/2**scale;
 const P=I();for(let j=0;j<3;j++){P[j][j]=1-k[j]/q;P[j+1][j]=k[j]/q;}
 let power=I(),weight=Math.exp(-mu),E=power.map(row=>row.map(v=>v*weight));
 for(let j=1;j<=64;j++){power=multiply(P,power);weight*=mu/j;for(let i=0;i<4;i++)for(let c=0;c<4;c++)E[i][c]+=weight*power[i][c];}
 normalizeColumns(E);for(let j=0;j<scale;j++)E=normalizeColumns(multiply(E,E));
 return E.map(row=>row.reduce((s,v,i)=>s+v*m[i],0));
}
function normalizeInput(raw){
 if(!raw||!Array.isArray(raw.phases)||raw.phases.length<1||raw.phases.length>24)throw Error('Нужно 1–24 этапа рабочего цикла');
 const source=str(raw.source,'Укажите источник параметров рабочего цикла');
 const T0=number(raw.T0,'Начальная T, °C',-100,300),C_J_K=number(raw.C_J_K,'Теплоёмкость, Дж/К',.001,1e12);
 let oil=null;
 if(raw.oil!=null){const o=raw.oil,grease_kg=number(o.grease_kg,'Начальная масса всей смазки, кг',0,1e6),oil_fraction=number(o.oil_fraction,'Измеренная массовая доля масла',0,1),reservoir_kg=number(o.reservoir_kg,'Масса масла в резервуаре, кг',0,1e6),contact_kg=number(o.contact_kg,'Масса масла в контакте, кг',0,1e6);
  if(reservoir_kg+contact_kg>grease_kg*oil_fraction+1e-15)throw Error('Свободное масло превышает исходное содержание масла');
  oil={grease_kg,oil_fraction,reservoir_kg,contact_kg,source:str(o.source,'Нужен источник состава и исходных масс')};
 }
 const phases=raw.phases.map(p=>{
  const phase={name:str(p.name,'Название этапа',80),seconds:number(p.seconds,'Длительность этапа, с',.001,1e7),rpm:number(p.rpm,'Обороты со знаком',-100000,100000),Ta:number(p.Ta,'T среды, °C',-100,300),torque_Nm:number(p.torque_Nm,'Измеренный момент, Н·м',0,1e7),other_W:number(p.other_W,'Прочие теплопритоки, Вт',0,1e9),H_W_K:number(p.H_W_K,'Теплоотдача, Вт/К',0,1e9),oilRates:null,rateSource:null};
  if(oil){if(!Array.isArray(p.oilRates)||p.oilRates.length!==3)throw Error('Нужны три измеренные скорости переноса на этапе');phase.oilRates=p.oilRates.map(x=>number(x,'Коэффициент переноса, 1/с',0,10));phase.rateSource=str(p.rateSource,'Нужен протокол скоростей переноса для '+phase.name);}
  return phase;
 });
 if(sum(phases.map(p=>p.seconds))>1e7)throw Error('Суммарная длительность превышает 10^7 с');
 // Optional base-oil data are only accepted when a TDS source is present.
 let viscosity=null;
 if(raw.viscosity!=null){const v=raw.viscosity;viscosity={nu40:number(v.nu40,'ν40',2.000001,1e6),nu100:number(v.nu100,'ν100',2.000001,v.nu40),d:v.d==null?null:number(v.d,'d',.001,10000),D:v.D==null?null:number(v.D,'D',.001,10000),source:str(v.source,'Нужен источник ν40/ν100')};if(viscosity.d!=null&&viscosity.D!=null&&viscosity.D<=viscosity.d)throw Error('D должно быть больше d');}
 return {source,evidence:raw.evidence==='demonstration'?'demonstration':'user_data',T0,C_J_K,phases,oil,viscosity};
}
export function runCycle(raw,samplesPerPhase=16){
 number(samplesPerPhase,'Дискретизация графика',1,32);if(!Number.isInteger(samplesPerPhase))throw Error('Дискретизация целая');
 const spec=normalizeInput(raw),{oil,viscosity:v}=spec;let T=spec.T0,t=0,input=0,loss=0;
 const initialOil=oil?oil.grease_kg*oil.oil_fraction:null;
 let m=oil?[Math.max(0,initialOil-oil.reservoir_kg-oil.contact_kg),oil.reservoir_kg,oil.contact_kg,0]:null;
 const inert=oil?oil.grease_kg-initialOil:null,points=[],segments=[];
 function point(time,T,rpm,m,power,inputJ,lossJ,phase){
  let nu=null,kappa=null;
  if(v&&T>=40&&T<=100){nu=viscosityAt(v.nu40,v.nu100,T);if(Math.abs(rpm)>=1&&v.d!=null&&v.D!=null)kappa=viscosityAssessment({d:v.d,D:v.D,rpm,T,nu40:v.nu40,nu100:v.nu100}).kappa;}
  return {time_s:time,phase,rpm,T_C:T,power_W:power,nu_mm2_s:nu,kappa,oil_kg:m?m.slice():null,oil_balance_kg:m?sum(m)-initialOil:null,input_J:inputJ,loss_J:lossJ,energy_balance_J:inputJ-lossJ-spec.C_J_K*(T-spec.T0)};
 }
 const first=spec.phases[0];points.push(point(0,T,first.rpm,m,Math.abs(first.rpm)*2*Math.PI/60*first.torque_Nm+first.other_W,0,0,0));
 for(const [i,p] of spec.phases.entries()){
  let end;
  const startT=T,startM=m?m.slice():null,startTime=t,startInput=input,startLoss=loss;
  // Each sampled value is evaluated directly from phase initial conditions:
  // graph resolution does not affect the physics or the phase endpoint.
  for(let j=1;j<=samplesPerPhase;j++){
   const dt=p.seconds*j/samplesPerPhase;
   const h=thermalBalance({T0:startT,Ta:p.Ta,rpm:p.rpm,torque_Nm:p.torque_Nm,other_W:p.other_W,H_W_K:p.H_W_K,C_J_K:spec.C_J_K,seconds:dt});
   number(h.temperature_C,'Температура вышла за пределы -100…300 °C',-100,300);
   const mm=startM?oilTransition(startM,p.oilRates,dt):null;
   end=point(startTime+dt,h.temperature_C,p.rpm,mm,h.power_W,startInput+h.input_J,startLoss+h.loss_J,i);points.push(end);
  }
  T=end.T_C;t=end.time_s;m=end.oil_kg;input=end.input_J;loss=end.loss_J;
  segments.push({name:p.name,start_s:startTime,end_s:t,start_C:startT,end_C:T,power_W:end.power_W,oil_kg:m?m.slice():null,input_J:input-startInput,loss_J:loss-startLoss});
 }
 const final=points.at(-1);
 return {schema:'tribolab.grease-cycle',version:1,model:MODEL,approved:false,spec,sources:MODEL_SOURCES,points,segments,final,peak_C:Math.max(...points.map(p=>p.T_C)),initial_oil_kg:initialOil,non_oil_kg:inert};
}
