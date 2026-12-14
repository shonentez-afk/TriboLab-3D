// 4F.3: diagnostic fit of measured storage-modulus deficit, NOT L2 state.
// Unweighted least squares in percentage points, chronological holdout.
// No extrapolation API, fitted material profile, or production approval.
import {own3ittDemo} from './own_3itt.mjs';
export const kineticsDemo=Object.freeze({...own3ittDemo,
 text:'t_min;G_storage_Pa\n'+[0,2,5,10,20,40,60,90,120].map(t=>t+';'+(2000+5600*(-Math.expm1(-t/15)))).join('\n')
});
const finite=x=>typeof x==='number'&&Number.isFinite(x);
const common={scope:'observed_modulus_kinetics_diagnostic',engine_eligible:false,production_approved:false,report_compatible:false};
export function kineticsAvailability(trial){
 if(trial?.parse_status!=='ready'||trial.deficit_state!=='ready'||trial.comparable!==true)return 'conditions';
 const rows=trial.rows;
 if(!Array.isArray(rows)||rows.length>128||rows.length<7)return 'points';
 if(rows[0]?.minutes!==0||rows[0].recovered_pct!==0)return 'baseline';
 if(rows.some((p,i)=>!finite(p.minutes)||p.minutes<0||p.minutes>1e6||!finite(p.recovered_pct)||Math.abs(p.recovered_pct)>1e6||(i>0&&(p.minutes<=rows[i-1].minutes||p.minutes<1e-6))))return 'numeric';
 return 'ready';
}
const basis=(t,tau)=>-Math.expm1(-t/tau);
function fitOne(train,check,free){
 const lo=Math.log(train[0].minutes/100),hi=Math.log(train.at(-1).minutes*100);
 const evaluate=z=>{
  const tau=Math.exp(z),b=train.map(p=>basis(p.minutes,tau));
  let A=100;
  if(free){
   const sum=b.reduce((s,v,i)=>s+v*train[i].recovered_pct,0),den=b.reduce((s,v)=>s+v*v,0);
   A=den>0?Math.max(0,sum/den):0;
  }
  const sse=train.reduce((s,p,i)=>s+(p.recovered_pct-A*b[i])**2,0);
  return {z,tau,A,sse};
 };
 // Broad log grid followed by bounded local refinement of the best grid bracket.
 const n=240,grid=Array.from({length:n+1},(_,i)=>evaluate(lo+(hi-lo)*i/n));
 const best=grid.reduce((a,b)=>a.sse<=b.sse?a:b);
 const i=grid.indexOf(best);
 const empty=status=>({id:free?'free':'fixed',status,tau_min:null,amplitude_pct:null,train_rmse_pp:null,check_rmse_pp:null,points:[],bounds_min:[Math.exp(lo),Math.exp(hi)]});
 if(i===0||i===n)return empty('boundary');
 let a=grid[i-1].z,b=grid[i+1].z;
 for(let j=0;j<64;j++){
  const l=a+(b-a)/3,h=b-(b-a)/3;
  if(evaluate(l).sse<=evaluate(h).sse)b=h;else a=l;
 }
 const opt=evaluate((a+b)/2);
 const base=train.reduce((s,p)=>s+p.recovered_pct**2,0);
 // Heuristic numerical sensitivity only, not a confidence interval.
 const tolerance=Math.max(1e-12,base*1e-8,opt.sse*.01);
 const left=evaluate(Math.max(lo,opt.z-Math.LN2)),right=evaluate(Math.min(hi,opt.z+Math.LN2));
 if(!finite(opt.sse)||!finite(opt.A)||opt.A<=0||Math.min(left.sse-opt.sse,right.sse-opt.sse)<=tolerance)return empty('weak');
 const points=[...train,...check].map((p,i)=>{
  const predicted=opt.A*basis(p.minutes,opt.tau);
  return {minutes:p.minutes,observed_pct:p.recovered_pct,predicted_pct:predicted,residual_pp:p.recovered_pct-predicted,group:i<train.length?'train':'check'};
 });
 const rmse=group=>{const x=points.filter(p=>p.group===group);return Math.sqrt(x.reduce((s,p)=>s+p.residual_pp**2,0)/x.length)};
 return {id:free?'free':'fixed',status:'estimated',tau_min:opt.tau,amplitude_pct:opt.A,train_rmse_pp:rmse('train'),check_rmse_pp:rmse('check'),points,bounds_min:[Math.exp(lo),Math.exp(hi)]};
}
export function diagnoseRecovery(trial){
 const status=kineticsAvailability(trial);
 if(status!=='ready')return {...common,status,train_count:0,check_count:0,models:[]};
 const data=trial.rows.slice(1),check_count=Math.max(2,Math.ceil(data.length/4)),train_count=data.length-check_count;
 const train=data.slice(0,train_count),check=data.slice(train_count);
 return {...common,status,train_count,check_count,models:[fitOne(train,check,false),fitOne(train,check,true)]};
}
