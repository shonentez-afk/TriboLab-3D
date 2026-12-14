import {useState,useMemo} from 'react';
import {diagnoseRecovery,kineticsAvailability} from './recovery_fit.mjs';
import type {FitAvailability,FitModel} from './recovery_fit.mjs';
import type {TrialResult,TrialInput} from './own_3itt.mjs';
import {RecoveryRepeatPanel} from './recovery_repeat_panel';
import {sharedRecoveryScale} from './recovery_repeat.mjs';
import type {RecoveryScale} from './recovery_repeat.mjs';
const fmt=(n:number|null)=>n===null?'—':Math.abs(n)>1e8?n.toExponential(3).replace('.',','):n.toLocaleString('ru-RU',{maximumFractionDigits:4});
const messages:Record<FitAvailability,string>={conditions:'Подтвердите сопоставимые условия и положительное падение модуля; исправьте ряд.',points:'Нужно не менее 7 точек: начало t = 0 и не менее 6 последующих измерений.',baseline:'Нужна точная начальная точка t = 0 с Dᵣ = 0.',numeric:'Ряд выходит за численные границы диагностики. Проверьте числа, единицы и исходный дефицит.',ready:'Данные готовы к диагностике. Подбор не запускается автоматически.'};
const tick=(n:number)=>n===0?'0':Math.abs(n)>=1e5||Math.abs(n)<.001?n.toExponential(1).replace('.',','):n.toLocaleString('ru-RU',{maximumSignificantDigits:3});
const title=(m:FitModel)=>m.id==='fixed'?'Предел 100 %':'Свободный предел A';
function metric(id:string,label:string,n:number|null,unit:string){
 return <div className="gl-practical-value" key={id}><small>{label}</small><b data-testid={'fit-value-'+id} data-value={n===null?'':String(n)}>{fmt(n)}{n===null?'':' '+unit}</b></div>
}
function Plot({model,scale,residual=false}:{model:FitModel;scale:RecoveryScale;residual?:boolean}){
 const p=model.points;
 if(!p.length)return null;
 const {lo,hi,maxT,ticks}=scale;
 const x=(t:number)=>62+t/maxT*280;
 const y=(v:number)=>16+(hi-v)/(hi-lo)*132;
 const boundary=(p.filter(v=>v.group==='train').at(-1)!.minutes+p.find(v=>v.group==='check')!.minutes)/2;
 const id='fit-'+model.id+(residual?'-residual':'-plot');
 return <figure className="gl-published-chart gl-3itt-chart" data-testid={id} data-y-min={String(lo)} data-y-max={String(hi)} data-x-max={String(maxT)}>
 <h4>{residual?'Остатки: измерение − модель':'Измерения и модель на тех же временах'}</h4>
 <svg role="img" aria-label={residual?'Остатки в процентных пунктах':'Сопоставление измеренных и расчётных точек'} viewBox="0 0 370 196">
 <rect x={x(boundary)} y="16" width={342-x(boundary)} height="132" fill="#eff3f6"/>
 {ticks.map(v=><g key={v}><line x1="62" x2="342" y1={y(v)} y2={y(v)} stroke="#d7e1e5"/><text x="57" y={y(v)+4} fontSize="12" textAnchor="end" fill="currentColor">{tick(v)}</text></g>)}
 {[0,.25,.5,.75,1].map(v=><text key={v} x={x(maxT*v)} y="163" textAnchor="middle" fontSize="12" fill="currentColor">{tick(maxT*v)}</text>)}
 <line x1={x(boundary)} x2={x(boundary)} y1="16" y2="148" stroke="#718691" strokeDasharray="4 3"/>
 {residual&&<line x1="62" x2="342" y1={y(0)} y2={y(0)} stroke="#64748b"/>}
 {p.map(v=><g key={v.minutes}>{!residual&&<circle cx={x(v.minutes)} cy={y(v.predicted_pct)} r="5" stroke="#a15d23" strokeWidth="1.5" fill="none"/>}<circle cx={x(v.minutes)} cy={y(residual?v.residual_pp:v.observed_pct)} r="3" fill={v.group==='train'?'#176c82':'#7658a1'}/></g>)}
 <text x="12" y="12" fontSize="11" fill="currentColor">{residual?'п.п.':'%'}</text><text x="202" y="187" fontSize="12" textAnchor="middle" fill="currentColor">Время, мин</text></svg>
 <div className="gl-published-legend"><span><i style={{background:'#176c82'}}/>Подбор</span><span><i style={{background:'#7658a1'}}/>Отложенные точки</span>{!residual&&<span><i style={{background:'#a15d23'}}/>Модель (кольца)</span>}</div>
 <figcaption className="muted">Серая область — более поздние измерения, не использованные при подборе. Это проверка внутри одного опыта, не независимый эксперимент.</figcaption>
 </figure>
}
function ModelCard({m,values,residuals}:{m:FitModel;values:RecoveryScale;residuals:RecoveryScale}){
 return <article className="gl-sample gl-fit-model" data-testid={'fit-model-'+m.id} data-state={m.status}><h3>{title(m)}</h3>
 {m.status==='estimated'?<><div className="gl-practical-kpis">{metric(m.id+'-tau','Постоянная времени τ',m.tau_min,'мин')}{metric(m.id+'-A','Предел A',m.amplitude_pct,'%')}{metric(m.id+'-train','RMSE · подбор',m.train_rmse_pp,'п.п.')}{metric(m.id+'-check','RMSE · проверка',m.check_rmse_pp,'п.п.')}</div><Plot model={m} scale={values}/><Plot model={m} scale={residuals} residual/></>:<p className="notice">{m.status==='boundary'?'Минимум на границе численного поиска. Устойчивое значение τ не установлено.':'Параметры слабо различимы по точкам. Значение τ не выдаётся.'} Нужны более информативные измерения.</p>}
 <small>Численный диапазон поиска τ: {fmt(m.bounds_min[0])} … {fmt(m.bounds_min[1])} мин. Это ограничение алгоритма, не физический диапазон смазки.</small></article>
}
export function RecoveryFitPanel({trial,primary}:{trial:TrialResult;primary:TrialInput}){
 const [requested,setRequested]=useState(false);
 const available=kineticsAvailability(trial);
 const fit=useMemo(()=>requested?diagnoseRecovery(trial):null,[requested,trial]);
 const values=sharedRecoveryScale(fit?.models??[]),residuals=sharedRecoveryScale(fit?.models??[],true);
 return <div className="gl-practical-task gl-recovery-fit" data-testid="gl-recovery-fit" data-state={available}>
 <h3>5. Проверка модели восстановления</h3><p className="notice">Исследовательское сопоставление измеренного Dᵣ с Dᵣ(t) = A·(1 − exp(−t/τ)). Это модель модуля G′, не калибровка структуры L2. Сравниваются предположение полного восстановления (A = 100 %) и свободный неотрицательный предел A. Наблюдения не обрезаются.</p>
 <p data-testid="fit-availability">{messages[available]}</p>
 <div className="actions"><button type="button" disabled={available!=='ready'} data-testid="fit-run" onClick={()=>setRequested(true)}>Сопоставить две модели</button>{requested&&<button type="button" data-testid="fit-reset" onClick={()=>setRequested(false)}>Скрыть расчёт</button>}</div>
 {fit?.status==='ready'&&<div data-testid="fit-results" data-scope={fit.scope}><p data-testid="fit-split">Подбор: {fit.train_count} точек · Проверка: {fit.check_count} последних точек. Начальная точка фиксирует ноль и не включена в ошибки.</p><p className="muted">Одинаковые шкалы для обеих моделей. Шкала остатков симметрична относительно нуля.</p><div className="gl-fit-models">{fit.models.map(m=><ModelCard m={m} values={values} residuals={residuals} key={m.id}/>)}</div><p>RMSE — среднеквадратичная ошибка в процентных пунктах, без весов. Ни малая ошибка, ни найденный предел не доказывают пригодность физической модели. Критерий точности не задан. Автоматического выбора победителя, прогнозирования за пределами ряда и переноса в L2 нет.</p>{fit.models.some(m=>m.status==='estimated')&&<RecoveryRepeatPanel primary={primary} fit={fit}/>}</div>}
 </div>
}
