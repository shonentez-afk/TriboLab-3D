// 4D.3b: independent observations of ONE sample. No extrapolation or
// automatic catalog/solver/archive transfer.
import {conductionFields} from './conduction_screen.mjs';
export const curveKeys=Object.freeze(['k','cp','rho']);
export const curveMaxRows=16;
export const curveFields=Object.freeze({T:conductionFields.Tref,k:conductionFields.k,cp:conductionFields.cp,rho:conductionFields.rho,Tq:conductionFields.Tref,T1:conductionFields.T1,T2:conductionFields.T2,L:conductionFields.L,A:conductionFields.A,mass:{label:'Масса порции, г',min:0,max:1e9}});
const valid=(key,v)=>typeof v==='number'&&Number.isFinite(v)&&v>=curveFields[key].min&&v<=curveFields[key].max;
const empty=v=>v==null||v==='';
const identified=(s,n)=>typeof s==='string'&&s.trim().length>0&&s.length<=n;
export const temperatureCurveDemo=Object.freeze({
 material:'Учебный образец (не марка)',
 source:'Синтетические точки для проверки интегрирования; не TDS и не измерения',
 interpolate:true,Tq:50,T1:50,T2:30,L:2,A:10,mass:100,
 rows:Object.freeze([{T:20,k:.1,cp:1800,rho:920},{T:40,k:.2,cp:2000,rho:900},{T:60,k:.4,cp:2400,rho:860}].map(Object.freeze))
});
function makeSeries(rows,key,reference){
 if(!reference)return {state:'unidentified',points:[]};
 if(!Array.isArray(rows)||rows.length>curveMaxRows)return {state:'invalid',points:[]};
 const points=[];
 for(const row of rows){
  if(!row||typeof row!=='object'||Array.isArray(row))return {state:'invalid',points:[]};
  const v=row[key];
  if(empty(v))continue;
  if(!valid(key,v)||!valid('T',row.T))return {state:'invalid',points:[]};
  points.push({T:row.T,value:v});
 }
 points.sort((a,b)=>a.T-b.T);
 if(points.some((p,i)=>i>0&&p.T===points[i-1].T))return {state:'duplicate',points:[]};
 return {state:points.length?'ready':'missing',points};
}
function at(series,T,interpolate){
 if(series.state!=='ready')return {value:null,kind:series.state};
 if(!valid('T',T))return {value:null,kind:'temperature_missing'};
 const p=series.points,exact=p.find(x=>x.T===T);
 if(exact)return {value:exact.value,kind:'point'};
 if(T<p[0].T||T>p.at(-1).T)return {value:null,kind:'outside'};
 if(!interpolate)return {value:null,kind:'interpolation_disabled'};
 const right=p.findIndex(x=>x.T>T);
 if(right<1)return {value:null,kind:'outside'};
 const a=p[right-1],b=p[right];
 return {value:a.value+(b.value-a.value)*(T-a.T)/(b.T-a.T),kind:'interpolated'};
}
// Exact integral of the declared piecewise-linear approximation, NOT
// experimental evidence of linear material behavior.
function integral(series,T1,T2,interpolate){
 const a=at(series,T1,interpolate),b=at(series,T2,interpolate);
 if(a.value===null)return {value:null,kind:a.kind};
 if(b.value===null)return {value:null,kind:b.kind};
 if(T1===T2)return {value:0,kind:'zero'};
 if(!interpolate)return {value:null,kind:'interpolation_disabled'};
 const lo=Math.min(T1,T2),hi=Math.max(T1,T2);
 const knots=[lo,...series.points.filter(p=>p.T>lo&&p.T<hi).map(p=>p.T),hi];
 let sum=0;
 for(let i=1;i<knots.length;i++){
  const x=knots[i-1],y=knots[i];
  sum+=(at(series,x,true).value+at(series,y,true).value)*(y-x)/2;
 }
 return {value:T1>T2?sum:-sum,kind:'integrated'};
}
export function temperatureCurves(input={}){
 const x=input&&typeof input==='object'?input:{};
 const reference=identified(x.material,200)&&identified(x.source,1000);
 const interpolate=x.interpolate===true;
 const series=Object.fromEntries(curveKeys.map(key=>[key,makeSeries(x.rows,key,reference)]));
 const query=Object.fromEntries(curveKeys.map(key=>[key,at(series[key],x.Tq,interpolate)]));
 const ki=integral(series.k,x.T1,x.T2,interpolate),ci=integral(series.cp,x.T1,x.T2,interpolate);
 const k=query.k.value,cp=query.cp.value,rho=query.rho.value;
 const capacity=rho===null||cp===null?null:rho*cp;
 const delta=valid('T1',x.T1)&&valid('T2',x.T2)?x.T1-x.T2:null;
 const flux=ki.value===null||!valid('L',x.L)?null:ki.value/(x.L/1000);
 const power=flux===null||!valid('A',x.A)?null:flux*x.A/10000;
 const effective=ki.value===null||delta===null||delta===0?null:ki.value/delta;
 const metrics={capacity_volume:capacity,diffusivity:k===null||capacity===null?null:1e6*k/capacity,portion_volume:rho===null||!valid('mass',x.mass)?null:x.mass*1000/rho,delta,effective_k:effective,flux,power,specific_energy:ci.value,energy:ci.value===null||!valid('mass',x.mass)?null:ci.value*x.mass/1000};
 for(const key of Object.keys(metrics))if(metrics[key]!==null&&!Number.isFinite(metrics[key]))metrics[key]=null;
 return {scope:'declared_temperature_curve_arithmetic',engine_eligible:false,production_approved:false,report_compatible:false,reference_ready:reference,interpolate,series,query,kIntegral:ki,cpIntegral:ci,metrics};
}
