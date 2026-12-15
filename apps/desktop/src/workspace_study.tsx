import {useState} from 'react';
import {rpc} from './api';
import type {Report} from './types';
import {studyAccess} from './report_revision_policy';
type Axis='rpm'|'temperature_c'|'housing_temp';
const axes:Record<string,Axis[]>={'T-NKE-LIFE':['rpm'],'T-NKE-INITIAL':['rpm','temperature_c'],'T-STLE-CATEGORIES':['rpm','housing_temp'],'L-NSK-GENERAL':['rpm','temperature_c'],'L-NSK-WIDE':['rpm','temperature_c'],'L-NACHI':['rpm','temperature_c'],'L-JTEKT':['rpm','temperature_c']};
const names:Record<Axis,string>={rpm:'Частота вращения, об/мин',temperature_c:'Температура подшипника, °C',housing_temp:'Температура корпуса STLE, °C'};
const fmt=(x:number|null)=>x==null?'—':x.toLocaleString('ru-RU',{maximumFractionDigits:4});
export type Sweep={schema:string;base_sha256:string;sha256:string;method_id:string;axis:Axis;unit:string;kind:string;assumptions:string;points:{x:number;report:Report}[]};
export type Calendar={last_service_date:string;horizon_days:number;schema:string;base_sha256:string;sha256:string;assumptions:string;mode:string;hours_per_day:number;schedule_spacing_days:number;total_operations:number;events_per_support:number;total_g:number;modeled_hours:number;annual_hours_reference:number;events:{number:number;date:string;elapsed_days:number;operating_hours:number;dose_per_support_g:number;total_g:number;cumulative_g:number}[]};
export type StudySet={sweep:Sweep|null;calendar:Calendar|null};
type Props={report:Report;download:(name:string,data:string,mime:string)=>void;saved:StudySet;onSweep:(v:Sweep|null)=>void;onCalendar:(v:Calendar|null)=>void};
function SweepGraph({study}:{study:Sweep}){
 const W=640,H=230,left=76,top=18,right=20,bottom=44;
 const a=study.points[0].x,b=study.points[study.points.length-1].x;
 const vals=study.points.flatMap(p=>p.report.results[0].value===null?[]:[p.report.results[0].value]);
 if(!vals.length)return <p className="notice">Нет допустимых точек. См. причины в таблице.</p>;
 const yMax=Math.max(1,...vals),x=(v:number)=>left+(v-a)/(b-a)*(W-left-right),y=(v:number)=>H-bottom-v/yMax*(H-top-bottom);
 return <svg className="study-svg" viewBox={'0 0 '+W+' '+H} role="img" aria-label="График чувствительности: недопустимые точки разорваны">
 {Array.from({length:5},(_,i)=>{const v=yMax*i/4;return <g key={i}><line x1={left} x2={W-right} y1={y(v)} y2={y(v)} stroke="#d7e2ea"/><text x={left-7} y={y(v)+4} textAnchor="end" fontSize="11">{fmt(v)}</text></g>})}
 <text x={left} y="12" fontSize="11">{study.unit}</text>
 {study.points.map((p,i)=>{const v=p.report.results[0].value,prev=study.points[i-1];return v===null?<g key={i}><path d={'M '+(x(p.x)-4)+' '+(H-bottom-4)+' l 8 8 m -8 0 l 8 -8'} stroke="#a25436" fill="none"/></g>:<g key={i}>{prev&&prev.report.results[0].value!==null&&<line x1={x(prev.x)} y1={y(prev.report.results[0].value)} x2={x(p.x)} y2={y(v)} stroke="#148b83" strokeWidth="2"/>}<circle cx={x(p.x)} cy={y(v)} r="3.5" fill="#148b83"><title>{fmt(p.x)}: {fmt(v)} {study.unit}</title></circle></g>})}
 {[a,(a+b)/2,b].map((v,i)=><text key={i} x={x(v)} y={H-bottom+18} textAnchor="middle" fontSize="11">{fmt(v)}</text>)}
 <text x={W/2} y={H-5} textAnchor="middle" fontSize="11">{names[study.axis]}</text>
 </svg>;
}
function Field({label,value,set,min,max}:{label:string;value:string;set:(v:string)=>void;min?:number;max?:number}){return <label className="field"><span>{label}</span><input aria-label={label} type="number" step="any" min={min} max={max} value={value} onChange={e=>set(e.target.value)}/></label>}
export function StudyPanel({report,download,saved,onSweep,onCalendar}:Props){
 const eligible=report.results.filter(r=>r.value!==null&&r.status==='conditional'&&axes[r.method_id]);
 const sweep=saved.sweep,cal=saved.calendar,setSweep=onSweep,setCal=onCalendar;
 const [mid,setMid]=useState(sweep?.method_id??eligible[0]?.method_id??''),[axis,setAxis]=useState<Axis>(sweep?.axis??'rpm'),[start,setStart]=useState(sweep?String(sweep.points[0].x):''),[end,setEnd]=useState(sweep?String(sweep.points[sweep.points.length-1].x):''),[count,setCount]=useState(sweep?String(sweep.points.length):'7'),[confirmed,setConfirmed]=useState(!!sweep);
 const [date,setDate]=useState(cal?.last_service_date??''),[horizon,setHorizon]=useState(cal?String(cal.horizon_days):'365'),[mode,setMode]=useState(cal?.mode??'interval'),[calendarConfirmed,setCalendarConfirmed]=useState(!!cal);
 const [busy,setBusy]=useState(false),[err,setErr]=useState('');
 const {current,replayable}=studyAccess(report.revision);
 const work=report.results.some(r=>r.method_id==='PLAN-WORK'&&r.status==='conditional'&&r.value!==null);
 async function execute(fn:()=>Promise<void>){if(busy)return;setBusy(true);setErr('');try{await fn()}catch(e){setErr(String(e instanceof Error?e.message:e))}finally{setBusy(false)}}
 function save(v:Sweep|Calendar,name:string){download(name+'-'+v.sha256.slice(0,12)+'.json',JSON.stringify(v,null,2),'application/json')}
 async function openStudy(file:File,wanted:'sweep'|'calendar'){await execute(async()=>{if(file.size>768*1024)throw Error('Файл исследования превышает 768 КиБ');const v=await rpc<Sweep|Calendar>('study.import',{report,raw:await file.text()});if(wanted==='sweep'&&'points' in v){setMid(v.method_id);setAxis(v.axis);setStart(String(v.points[0].x));setEnd(String(v.points[v.points.length-1].x));setCount(String(v.points.length));setConfirmed(true);setSweep(v)}else if(wanted==='calendar'&&'events' in v){setDate(v.last_service_date);setHorizon(String(v.horizon_days));setMode(v.mode);setCalendarConfirmed(true);setCal(v)}else throw Error('Выбран другой тип исследования')})}
 const clearSweep=()=>{setSweep(null);setConfirmed(false)};
 const clearCalendar=()=>{setCal(null);setCalendarConfirmed(false)};
 return <div className="study-panel"><h3>Инженерные исследования и планирование</h3>
 {!current&&<p className="note">Исторический паспорт открыт без изменения. Для нового исследования отдельно выполните расчёт актуальной ревизии. Существующие исследования поддерживаемых исторических ревизий можно проверить и открыть без перехода на новые правила.</p>}{replayable&&<>
 <p className="muted">Исследования привязаны к SHA-256 исходного паспорта. Для импорта сначала откройте именно этот паспорт; числа и контрольная сумма сверяются ядром. Ручные номограммы и OEM-таблицы исключены из автоматического перебора. Смена условий не подтверждает применимость источника.</p>
 {err&&<p className="notice" role="alert">{err}</p>}
 {eligible.length>0&&<fieldset disabled={busy} className="study-block">
 <h4>Чувствительность к одному параметру</h4>
 <div className="fields"><label className="field"><span>Метод исследования</span><select aria-label="Метод исследования" value={mid} onChange={e=>{setMid(e.target.value);setAxis('rpm');setStart('');setEnd('');clearSweep()}}>{eligible.map(r=><option key={r.method_id}>{r.method_id}</option>)}</select></label>
 <label className="field"><span>Изменяемый параметр</span><select aria-label="Изменяемый параметр" value={axis} onChange={e=>{setAxis(e.target.value as Axis);setStart('');setEnd('');clearSweep()}}>{(axes[mid]??[]).map(a=><option key={a} value={a}>{names[a]}</option>)}</select></label>
 <Field label="Начало диапазона" value={start} set={v=>{setStart(v);clearSweep()}}/><Field label="Конец диапазона" value={end} set={v=>{setEnd(v);clearSweep()}}/><Field label="Количество точек" value={count} set={v=>{setCount(v);clearSweep()}} min={2} max={31}/></div>
 <label className="confirm"><input type="checkbox" checked={confirmed} onChange={e=>setConfirmed(e.target.checked)}/>Подтверждаю фиксированные прочие условия и проверку области выбранного источника во всём диапазоне (учебный сценарий).</label>
 <div className="actions"><button disabled={!current||!confirmed||!start.trim()||!end.trim()||!count.trim()} onClick={()=>execute(async()=>{setSweep(null);setSweep(await rpc<Sweep>('report.sweep',{report,method_id:mid,axis,start:Number(start),end:Number(end),points:Number(count),range_confirmed:confirmed}))})}>Построить график чувствительности</button><label className="filebutton">Импорт исследования JSON<input type="file" accept=".json,application/json" aria-label="Импорт исследования JSON" onChange={e=>{const f=e.target.files?.[0];e.target.value='';if(f)void openStudy(f,'sweep')}}/></label></div>
 {sweep&&<div data-testid="sweep-result"><SweepGraph study={sweep}/><p className="muted">{sweep.assumptions} Крест — нет результата, линия прервана.</p><div className="tablewrap"><table><thead><tr><th>{names[sweep.axis]}</th><th>Значение</th><th>Статус и причины</th></tr></thead><tbody>{sweep.points.map((p,i)=>{const r=p.report.results[0];return <tr key={i}><td>{fmt(p.x)}</td><td>{fmt(r.value)} {r.value!==null?r.unit:''}</td><td>{r.status} · {r.notes.join(' · ')}</td></tr>})}</tbody></table></div><button onClick={()=>save(sweep,'sweep')}>Экспорт исследования JSON</button></div>}
 </fieldset>}
 {eligible.length===0&&<p className="note">Для графика чувствительности сначала выполните численный расчёт NKE, STLE (категории), NSK, NACHI или JTEKT из поддерживаемого списка. Ручные чтения графиков не переносятся между режимами.</p>}
 {work&&<fieldset disabled={busy} className="study-block"><h4>Календарь на основании PLAN-WORK</h4><p>План показывает равномерную наработку без учёта реальных простоев. Исходная дата — последнее обслуживание, не новая операция.</p>
 <div className="fields"><label className="field"><span>Дата последнего обслуживания</span><input aria-label="Дата последнего обслуживания" type="date" value={date} onChange={e=>{setDate(e.target.value);clearCalendar()}}/></label><Field label="Горизонт, календарных дней" value={horizon} set={v=>{setHorizon(v);clearCalendar()}} min={1} max={3660}/><label className="field"><span>Режим планирования</span><select aria-label="Режим планирования" value={mode} onChange={e=>{setMode(e.target.value);clearCalendar()}}><option value="interval">Точный интервал моточасов</option><option value="ppr">Кратность ППР (не позже интервала)</option></select></label></div>
 <label className="confirm"><input type="checkbox" checked={calendarConfirmed} onChange={e=>setCalendarConfirmed(e.target.checked)}/>Подтверждаю допущения календарного сценария.</label><div className="actions"><button disabled={!current||!date||!horizon||!calendarConfirmed} onClick={()=>execute(async()=>{setCal(null);setCal(await rpc<Calendar>('plan.calendar',{report,last_service_date:date,horizon_days:Number(horizon),mode,assumptions_confirmed:calendarConfirmed}))})}>Построить календарь</button><label className="filebutton">Импорт календаря JSON<input type="file" accept=".json,application/json" aria-label="Импорт календаря JSON" onChange={e=>{const f=e.target.files?.[0];e.target.value='';if(f)void openStudy(f,'calendar')}}/></label></div>
 {cal&&<div data-testid="calendar-result"><h4>Операций: {cal.total_operations} · расход {fmt(cal.total_g)} г</h4><p>{cal.events_per_support} операций на опору, шаг {fmt(cal.schedule_spacing_days)} сут. Наработка сценария {fmt(cal.modeled_hours)} ч; годовое значение паспорта {fmt(cal.annual_hours_reference)} ч (не подменяется).</p><div className="tablewrap"><table><thead><tr><th>Дата (условно)</th><th>Наработка, ч</th><th>Доза на опору, г</th><th>Всего, г</th><th>Накоплено, г</th></tr></thead><tbody>{cal.events.map(e=><tr key={e.number}><td>{e.date} · день {fmt(e.elapsed_days)}</td><td>{fmt(e.operating_hours)}</td><td>{fmt(e.dose_per_support_g)}</td><td>{fmt(e.total_g)}</td><td>{fmt(e.cumulative_g)}</td></tr>)}</tbody></table></div><p className="muted">{cal.assumptions}</p><button onClick={()=>save(cal,'calendar')}>Экспорт календаря JSON</button></div>}
 </fieldset>}
 {!work&&<p className="note">Календарь доступен после отдельного расчёта PLAN-WORK с подтверждёнными дозой, интервалом и режимом. Результаты несовместимых операций не соединяются автоматически.</p>}
 </>}
 </div>
}
