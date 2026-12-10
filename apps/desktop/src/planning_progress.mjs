// Engineer-first independent planning outputs. Existing full calculation
// contracts, approval conditions and report schemas are deliberately untouched.
// Values are calculated only for satisfied, method-specific dependencies.
const primary={
 'PLAN-AUTO':['dose','interval'],
 'PLAN-FEED-DAILY':['dose','interval'],
 'PLAN-WORK':['interval','hours_day'],
 'PLAN-STROKE':['before','after','strokes'],
};
export function planningPrimary(id){return primary[id]??null}
export function planningProgress(spec,params){
 if(!spec?.enabled||!planningPrimary(spec.id))return null;
 const fields=new Map(spec.local.map(f=>[f.key,f]));
 const rows=[];
 const fieldIssue=k=>{
  const f=fields.get(k),v=params[k];
  if(!f||f.type!=='number')return 'Нет поля в действующей методике';
  if(v==null||v==='')return 'Не задано';
  if(typeof v!=='number'||!Number.isFinite(v)||f.min!=null&&v<f.min||f.max!=null&&v>f.max)return 'Вне диапазона методики';
  if(['interval','hours_day','ppr_days','cartridge','stroke','strokes','supports'].includes(k)&&v<=0)return 'Нужно положительное значение';
  if(['supports','strokes'].includes(k)&&!Number.isInteger(v))return 'Нужно целое число';
  if(k==='dose'&&['PLAN-AUTO','PLAN-FEED-DAILY'].includes(spec.id)&&v<=0)return 'Нужна положительная доза';
  return null;
 };
 function metric(key,label,unit,deps,formula,calculate,validate){
  const issues=deps.flatMap(k=>{const reason=fieldIssue(k);return reason?[{key:k,label:fields.get(k)?.label??k,reason}]:[]});
  let value=null;
  if(!issues.length){
   const problem=validate?.(params);
   if(problem)issues.push({key:'relation',label:'Связь исходных данных',reason:problem});
   else{
    const v=calculate(params);
    if((typeof v==='number'&&Number.isFinite(v)&&v>=0)||typeof v==='boolean')value=v;
    else issues.push({key:'result',label:'Результат',reason:'Вне числового диапазона'});
   }
  }
  rows.push({key,label,unit,deps,formula,value,issues});
 }
 const q=p=>p.dose/p.interval;
 const base=['dose','interval'];
 if(spec.id==='PLAN-AUTO'||spec.id==='PLAN-FEED-DAILY'){
  metric('feed','Средняя подача','г/ч',base,'q = G / t',q);
  metric('annual','Средний расход за год','г/год',[...base,'operating_hours'],'Gгод = q × Hгод',p=>q(p)*p.operating_hours);
  metric('cartridge','Ресурс картриджа (время подачи)','ч',[...base,'cartridge'],'tкарт = Gкарт / q',p=>p.cartridge/q(p));
  if(spec.id==='PLAN-AUTO'){
   metric('strokes','Расчётное число ходов (без округления)','ход',['dose','stroke'],'N = G / gход',p=>p.dose/p.stroke);
  }else{
   metric('daily','Расход за сутки','г/сут',[...base,'hours_day'],'Gсут = q × Hсут',p=>q(p)*p.hours_day);
   metric('cartridge_days','Ресурс картриджа (календарные дни)','сут',[...base,'cartridge','hours_day'],'tдн = Gкарт / (q × Hсут)',p=>p.cartridge/q(p)/p.hours_day);
  }
 }else if(spec.id==='PLAN-WORK'){
  const days=p=>p.interval/p.hours_day;
  const cycles=p=>Math.floor(days(p)/p.ppr_days);
  metric('days','Интервал в календарных днях','сут',['interval','hours_day'],'tдн = t / Hсут',days);
  metric('ppr_cycles','Полных циклов ППР до интервала','цикл',['interval','hours_day','ppr_days'],'N = floor(tдн / Tппр)',cycles);
  metric('ppr_days','Окно ППР не позже интервала','сут',['interval','hours_day','ppr_days'],'tппр = N × Tппр',p=>cycles(p)*p.ppr_days);
  metric('operations','Среднее число операций на опору за год','операций/год',['interval','annual_hours'],'N = Hгод / t',p=>p.annual_hours/p.interval);
  metric('annual','Средний расход на все одинаковые опоры','г/год',['interval','annual_hours','dose','supports'],'Gгод = Hгод / t × G × Nопор',p=>p.annual_hours/p.interval*p.dose*p.supports);
 }else{
  const c=['before','after','strokes'];
  const g=p=>(p.after-p.before)/p.strokes;
  const relation=p=>p.after>p.before?null:'Масса после должна превышать исходную';
  const strokes=p=>p.dose/g(p);
  metric('calibration','Масса смазки за полный ход','г/ход',c,'gход = (mпосле − mдо) / N',g,relation);
  metric('strokes','Расчётное число ходов (без округления)','ход',[...c,'dose'],'Nдоза = G / gход',strokes,relation);
  metric('floor_strokes','Ходов при округлении вниз','ход',[...c,'dose'],'floor(Nдоза)',p=>Math.floor(strokes(p)),relation);
  metric('ceil_strokes','Ходов при округлении вверх','ход',[...c,'dose'],'ceil(Nдоза)',p=>Math.ceil(strokes(p)),relation);
  metric('floor_ok','Округление вниз соответствует допуску','',[...c,'dose','tolerance'],'|floor(N) × gход − G| ≤ ΔG',p=>Math.abs(Math.floor(strokes(p))*g(p)-p.dose)<=p.tolerance,relation);
  metric('ceil_ok','Округление вверх соответствует допуску','',[...c,'dose','tolerance'],'|ceil(N) × gход − G| ≤ ΔG',p=>Math.abs(Math.ceil(strokes(p))*g(p)-p.dose)<=p.tolerance,relation);
 }
 return {method_id:spec.id,scope:'independent_preview',production_approved:false,report_compatible:false,rows};
}
