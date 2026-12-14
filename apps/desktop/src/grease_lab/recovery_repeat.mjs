// 4F.4: evaluate previously fitted, unchanged D_R parameters on a separately
// declared repeat experiment. No refit, extrapolation, or L2 import.
import {analyse3itt} from './own_3itt.mjs';
import {kineticsAvailability,kineticsDemo} from './recovery_fit.mjs';
const finite=x=>typeof x==='number'&&Number.isFinite(x);
const text=x=>typeof x==='string'?x.trim():'';
export const repeatConditionKeys=Object.freeze(['T','frequency','strain','shear','duration']);
export const repeatDemo=Object.freeze({...kineticsDemo,
 source:'Синтетический отдельный повтор для проверки переноса; не измерения',
 g0:12000,g1:3000,independent:true,
 text:'t_min;G_storage_Pa\n'+[0,3,7,15,30,60,120].map(t=>t+';'+(3000+5850*(-Math.expm1(-t/18)))).join('\n')
});
const syntheticPrimary=x=>text(x?.source)===kineticsDemo.source||text(x?.material)===kineticsDemo.material;
const syntheticRepeat=x=>text(x?.source)===repeatDemo.source;
export function repeatDemoAllowed(primary){
 return text(primary?.source)===kineticsDemo.source&&text(primary?.material)===kineticsDemo.material&&repeatConditionKeys.every(k=>primary[k]===repeatDemo[k]);
}
const common={scope:'declared_repeat_recovery_diagnostic',engine_eligible:false,production_approved:false,report_compatible:false};
function prepare(primary,repeat,fit){
 const stop=status=>({status});
 const first=analyse3itt(primary);
 if(kineticsAvailability(first)!=='ready'||fit?.scope!=='observed_modulus_kinetics_diagnostic'||fit.status!=='ready'||!Array.isArray(fit.models))return stop('no_model');
 const rows=first.rows.slice(1);
 const models=fit.models.filter(m=>m.status==='estimated');
 if(!models.length)return stop('no_model');
 if(models.some(m=>!finite(m.tau_min)||m.tau_min<=0||!finite(m.amplitude_pct)||m.amplitude_pct<0||!Array.isArray(m.points)||m.points.length!==rows.length||m.points.some((p,i)=>p.minutes!==rows[i].minutes||p.observed_pct!==rows[i].recovered_pct)))return stop('fit_mismatch');
 if(!text(repeat?.source)||!text(repeat?.material))return stop('identity_missing');
 if(text(primary.material)!==text(repeat.material))return stop('material_mismatch');
 if(text(primary.source)===text(repeat.source))return stop('same_source');
 const synthetic=syntheticPrimary(primary);
 if(synthetic!==syntheticRepeat(repeat))return stop('synthetic_mismatch');
 if(!repeatConditionKeys.every(k=>finite(repeat[k])&&repeat[k]===primary[k]))return stop('conditions_mismatch');
 if(repeat.independent!==true||repeat.confirmed!==true)return stop('unconfirmed');
 const second=analyse3itt(repeat);
 if(second.parse_status!=='ready'||second.deficit_state!=='ready')return stop('invalid_trial');
 if(second.rows.length<4||second.rows.length>128)return stop('points');
 if(second.rows[0].minutes!==0||second.rows[0].recovered_pct!==0)return stop('baseline');
 if(second.rows.some((p,i)=>!finite(p.recovered_pct)||Math.abs(p.recovered_pct)>1e6||(i>0&&p.minutes<1e-6)))return stop('numeric');
 if(second.rows.length===first.rows.length&&second.rows.every((p,i)=>p.minutes===first.rows[i].minutes&&p.storage===first.rows[i].storage))return stop('duplicate');
 const maxT=first.rows.at(-1).minutes;
 if(second.rows.at(-1).minutes>maxT)return stop('outside');
 return {status:'ready',models,rows:second.rows.slice(1),maxT,synthetic};
}
export function repeatEligibility(primary,repeat,fit){
 return prepare(primary,repeat,fit).status;
}
export function evaluateRecoveryRepeat(primary,repeat,fit){
 const p=prepare(primary,repeat,fit);
 if(p.status!=='ready')return {...common,status:p.status,synthetic:false,count:0,range_max_min:null,models:[]};
 const models=p.models.map(m=>{
  const points=p.rows.map(row=>{
   const predicted_pct=m.amplitude_pct*(-Math.expm1(-row.minutes/m.tau_min));
   return {minutes:row.minutes,observed_pct:row.recovered_pct,predicted_pct,residual_pp:row.recovered_pct-predicted_pct};
  });
  const n=points.length;
  return {id:m.id,tau_min:m.tau_min,amplitude_pct:m.amplitude_pct,
   rmse_pp:Math.sqrt(points.reduce((sum,v)=>sum+v.residual_pp**2,0)/n),
   mae_pp:points.reduce((sum,v)=>sum+Math.abs(v.residual_pp),0)/n,
   bias_pp:points.reduce((sum,v)=>sum+v.residual_pp,0)/n,points};
 });
 if(models.some(m=>![m.rmse_pp,m.mae_pp,m.bias_pp].every(finite)))return {...common,status:'numeric',synthetic:p.synthetic,count:0,range_max_min:null,models:[]};
 return {...common,status:'ready',synthetic:p.synthetic,count:p.rows.length,range_max_min:p.maxT,models};
}
// Identical Y ranges across compared models. Residual scales symmetric about
// zero. Retain all signed observations and >100 values, never clip.
function niceCeil(n){
 if(!finite(n)||n<=0)return 1;
 const base=10**Math.floor(Math.log10(n)),v=n/base;
 return base*([1,2,2.5,5,10].find(x=>v<=x+1e-12)??10);
}
export function sharedRecoveryScale(models,residual=false){
 const p=models.flatMap(m=>Array.isArray(m.points)?m.points:[]);
 const values=p.flatMap(v=>residual?[v.residual_pp]:[v.observed_pct,v.predicted_pct]).filter(finite);
 let lo,hi,step;
 if(residual){
  const limit=Math.max(1,...values.map(Math.abs));step=niceCeil(limit/2);hi=2*step;lo=-hi;
 }else{
  const min=Math.min(0,...values),max=Math.max(100,...values);
  step=niceCeil((max-min)/4);lo=Math.floor(min/step)*step;hi=Math.ceil(max/step)*step;
 }
 const n=Math.round((hi-lo)/step);
 return {lo,hi,ticks:Array.from({length:n+1},(_,i)=>lo+i*step),maxT:Math.max(1e-6,...p.map(x=>x.minutes).filter(finite))};
}
