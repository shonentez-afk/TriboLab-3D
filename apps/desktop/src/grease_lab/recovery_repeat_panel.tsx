import {useState} from 'react';
import {analyse3itt,trialFields,max3ittChars,max3ittPoints} from './own_3itt.mjs';
import type {TrialInput,TrialKey} from './own_3itt.mjs';
import type {FitResult} from './recovery_fit.mjs';
import {repeatConditionKeys,repeatDemo,repeatDemoAllowed,repeatEligibility,evaluateRecoveryRepeat,sharedRecoveryScale} from './recovery_repeat.mjs';
import type {RepeatInput,RepeatStatus,RepeatResult} from './recovery_repeat.mjs';
import {optionalDecimal} from './practical_screen.mjs';
type Raw=Record<TrialKey,string>;
const blank=():Raw=>({T:'',frequency:'',strain:'',shear:'',duration:'',g0:'',g1:''});
const fmt=(n:number|null|undefined)=>typeof n!=='number'?'—':Math.abs(n)>=1e7||Math.abs(n)>0&&Math.abs(n)<.0001?n.toExponential(3).replace('.',','):n.toLocaleString('ru-RU',{maximumFractionDigits:4});
const tick=(n:number)=>n===0?'0':Math.abs(n)>=1e5||Math.abs(n)<.001?n.toExponential(1).replace('.',','):n.toLocaleString('ru-RU',{maximumSignificantDigits:3});
const statuses:Record<RepeatStatus,string>={
 no_model:'Нет устойчивых параметров первого опыта.',
 fit_mismatch:'Подбор не соответствует исходному ряду. Выполните его заново.',
 identity_missing:'Укажите материал/партию и отдельный протокол.',
 material_mismatch:'Идентификаторы материала/партии отличаются. Сопоставление заблокировано.',
 same_source:'Нужен отдельный протокол, а не первый опыт.',
 synthetic_mismatch:'Учебный ряд нельзя сопоставлять с заявленным реальным опытом.',
 conditions_mismatch:'Пять числовых условий должны точно совпадать с первым опытом.',
 unconfirmed:'Подтвердите отдельный опыт и сопоставимость условий.',
 invalid_trial:'Проверьте исходные модули, положительный дефицит и формат ряда.',
 points:'Нужно не менее четырёх точек: начало и три последующих измерения.',
 baseline:'Нужна точная начальная точка t = 0 с Dᵣ = 0.',
 numeric:'Ряд выходит за численные границы диагностики.',
 duplicate:'Время и модули полностью совпадают с первым рядом. Введите отдельные измерения.',
 outside:'Есть точки после последнего времени первого ряда. Экстраполяция запрещена; ряд не обрезается.',
 ready:'Заявленные условия сопоставимы. Можно проверить неизменные параметры.'
};
const colors={fixed:'#a15d23',free:'#7658a1'};
const modelTitle=(id:'fixed'|'free')=>id==='fixed'?'Предел 100 %':'Свободный предел A';
function metric(id:string,label:string,n:number,unit:string){
 return <div key={id} className="gl-practical-value"><small>{label}</small><b data-testid={'repeat-value-'+id} data-value={String(n)}>{fmt(n)} {unit}</b></div>
}
function RepeatPlot({result,residual=false}:{result:RepeatResult;residual?:boolean}){
 if(!result.models.length)return null;
 const {lo,hi,ticks,maxT}=sharedRecoveryScale(result.models,residual);
 const x=(t:number)=>65+t/maxT*277,y=(v:number)=>16+(hi-v)/(hi-lo)*132;
 const observed=result.models[0].points;
 return <figure className="gl-published-chart gl-3itt-chart" data-testid={residual?'repeat-residual-plot':'repeat-comparison-plot'} data-y-min={String(lo)} data-y-max={String(hi)}>
 <h4>{residual?'Остатки на повторе':'Повтор: измерения и модель'}</h4>
 <svg role="img" aria-label={residual?'Остатки повторного опыта в процентных пунктах':'Сопоставление измерений повторного опыта с двумя моделями'} viewBox="0 0 370 196">
 {ticks.map(v=><g key={v}><line x1="65" x2="342" y1={y(v)} y2={y(v)} stroke="#d7e1e5"/><text x="60" y={y(v)+4} fontSize="12" textAnchor="end" fill="currentColor">{tick(v)}</text></g>)}
 {[0,.25,.5,.75,1].map(v=><text key={v} x={x(maxT*v)} y="164" fontSize="12" textAnchor="middle" fill="currentColor">{tick(maxT*v)}</text>)}
 {residual&&<line x1="65" x2="342" y1={y(0)} y2={y(0)} stroke="#64748b"/>}
 {!residual&&observed.map(p=><circle key={p.minutes} cx={x(p.minutes)} cy={y(p.observed_pct)} r="3" fill="#176c82"/>)}
 {result.models.map(m=><g key={m.id}>{m.points.map(p=>{const cx=x(p.minutes),cy=y(residual?p.residual_pp:p.predicted_pct);return m.id==='fixed'?<circle key={p.minutes} cx={cx} cy={cy} r="5" stroke={colors[m.id]} strokeWidth="1.5" fill="none"/>:<rect key={p.minutes} x={cx-4} y={cy-4} width="8" height="8" stroke={colors[m.id]} strokeWidth="1.5" fill="none"/>})}</g>)}
 <text x="10" y="12" fontSize="11" fill="currentColor">{residual?'п.п.':'%'}</text><text x="202" y="187" fontSize="12" textAnchor="middle" fill="currentColor">Время, мин</text></svg>
 <div className="gl-published-legend">{!residual&&<span><i style={{background:'#176c82'}}/>Измерения</span>}{result.models.map(m=><span key={m.id}><i style={{background:colors[m.id]}}/>{modelTitle(m.id)} {m.id==='fixed'?'(кольца)':'(квадраты)'}</span>)}</div>
 <figcaption className="muted">Только времена измерений повторного опыта. Без переподбора параметров и без экстраполяции.</figcaption>
 </figure>
}
export function RecoveryRepeatPanel({primary,fit}:{primary:TrialInput;fit:FitResult}){
 const [open,setOpen]=useState(false),[material,setMaterial]=useState(''),[source,setSource]=useState(''),[raw,setRaw]=useState<Raw>(blank),[text,setText]=useState(''),[confirmed,setConfirmed]=useState(false),[requested,setRequested]=useState(false);
 const keys=Object.keys(trialFields) as TrialKey[];
 const inputs=Object.fromEntries(keys.map(k=>[k,optionalDecimal(raw[k],trialFields[k].min,trialFields[k].max).value])) as Partial<Record<TrialKey,number|null>>;
 const repeat:RepeatInput={material,source,...inputs,text,confirmed,independent:confirmed};
 const status=repeatEligibility(primary,repeat,fit);
 const measured=analyse3itt(repeat);
 const result=requested&&status==='ready'?evaluateRecoveryRepeat(primary,repeat,fit):null;
 const identified=!!material.trim()&&!!source.trim();
 function invalidate(){setConfirmed(false);setRequested(false)}
 function resetData(){setRaw(blank());setText('');invalidate()}
 function identity(k:'material'|'source',value:string){if(k==='material')setMaterial(value);else setSource(value);resetData()}
 function clear(){setMaterial('');setSource('');resetData()}
 function demo(){setMaterial(repeatDemo.material);setSource(repeatDemo.source);setRaw(Object.fromEntries(keys.map(k=>[k,String(repeatDemo[k])])) as Raw);setText(repeatDemo.text);setConfirmed(true);setRequested(false)}
 function field(k:TrialKey){
  const f=trialFields[k],p=optionalDecimal(raw[k],f.min,f.max);
  return <label className="field" key={k}><span>{f.label}</span>{repeatConditionKeys.some(q=>q===k)&&<small>Первый опыт: {fmt(primary[k])}</small>}<input inputMode="decimal" maxLength={60} disabled={!identified} data-testid={'repeat-input-'+k} aria-invalid={!!p.issue} value={raw[k]} onChange={e=>{setRaw(o=>({...o,[k]:e.target.value}));invalidate()}}/>{p.issue&&<small role="alert">{p.issue}</small>}</label>
 }
 return <div className="gl-practical-task gl-recovery-repeat" data-testid="gl-recovery-repeat">
 <h3>6. Проверка отдельным повтором</h3><p>Проверьте уже найденные A и τ на другом образце той же партии при тех же условиях. Программа не подгоняет параметры по повторному ряду и не подтверждает подлинность протокола.</p>
 <button type="button" aria-expanded={open} data-testid="repeat-open" onClick={()=>setOpen(v=>!v)}>{open?'Свернуть повторный опыт':'Ввести повторный опыт'}</button>
 {open&&<div data-testid="repeat-fields">
 <p className="notice">Не копируйте измерения первого опыта. Нужен новый протокол, собственные G′₀ и G′₁, отдельный ряд. Времена должны быть внутри полного диапазона первого ряда. Числовые условия проверяются на совпадение, остальные условия подтверждает пользователь.</p>
 <div className="actions">{repeatDemoAllowed(primary)&&<button type="button" data-testid="repeat-demo" onClick={demo}>Учебный повтор</button>}<button type="button" data-testid="repeat-clear" onClick={clear}>Очистить повтор</button></div>
 {source===repeatDemo.source&&<p className="notice" data-testid="repeat-demo-notice">Синтетический отдельный ряд, не независимый реальный эксперимент.</p>}
 <div className="fields"><label className="field"><span>Материал / партия (тот же идентификатор)</span><small>Первый опыт: {primary.material}</small><input maxLength={200} data-testid="repeat-material" value={material} onChange={e=>identity('material',e.target.value)}/></label>
 <label className="field"><span>Новый протокол / образец / прибор / геометрия / подготовка</span><textarea rows={2} maxLength={2000} data-testid="repeat-source" value={source} onChange={e=>identity('source',e.target.value)}/></label></div>
 <div className="fields">{repeatConditionKeys.map(field)}{field('g0')}{field('g1')}</div>
 <label className="field"><span>Повторный ряд: t, мин; G′, Па; G″, Па (необязательно)</span><textarea rows={6} maxLength={max3ittChars} disabled={!identified} data-testid="repeat-data" aria-invalid={measured.parse_status==='invalid'} spellCheck={false} value={text} onChange={e=>{setText(e.target.value);invalidate()}} placeholder={'0;3000\n5;4500'}/></label>
 <p className="muted">До {max3ittPoints} точек. {measured.parse_status==='ready'?'Принято: '+measured.rows.length:measured.parse_status==='invalid'?(measured.line===null?'':'Строка '+measured.line+': ')+measured.error:'Ряд не введён.'}</p>
 <label className="confirm"><input type="checkbox" data-testid="repeat-confirm" disabled={!identified} checked={confirmed} onChange={e=>{setConfirmed(e.target.checked);setRequested(false)}}/> Это отдельная проба той же партии и отдельный опыт. Подтверждаю одинаковые прибор, геометрию, зазор, подготовку, историю сдвига, постоянную температуру, измерения в линейной области до и после нагрузки; все модули относятся к повтору.</label>
 <p data-testid="repeat-status" data-state={status}>{statuses[status]}</p>
 <div className="actions"><button type="button" data-testid="repeat-run" disabled={status!=='ready'} onClick={()=>setRequested(true)}>Проверить без переподбора</button>{requested&&<button type="button" data-testid="repeat-reset" onClick={()=>setRequested(false)}>Скрыть результаты</button>}</div>
 {result?.status==='ready'&&<div data-testid="repeat-results" data-scope={result.scope}><p>{result.synthetic?'Учебное сопоставление. ':'Сопоставление заявленного повторного опыта. '}Точек проверки: {result.count}; предел времени первого ряда: {fmt(result.range_max_min)} мин. Начальная точка не включена в ошибки.</p>
 <div className="gl-fit-models">{result.models.map(m=><article key={m.id} className="gl-sample gl-fit-model" data-testid={'repeat-model-'+m.id}><h4>{modelTitle(m.id)}</h4><div className="gl-practical-kpis">{metric(m.id+'-A','Прежний предел A',m.amplitude_pct,'%')}{metric(m.id+'-tau','Прежнее τ',m.tau_min,'мин')}{metric(m.id+'-rmse','RMSE повтора',m.rmse_pp,'п.п.')}{metric(m.id+'-mae','Средняя абсолютная ошибка',m.mae_pp,'п.п.')}{metric(m.id+'-bias','Средний остаток',m.bias_pp,'п.п.')}</div></article>)}</div>
 <div className="gl-fit-models"><RepeatPlot result={result}/><RepeatPlot result={result} residual/></div>
 <p>Остаток = измерение − модель. Все ошибки описательны, веса и критерий точности не заданы. Не следует считать модель утверждённой или переносить её параметры в L2 даже при малой ошибке. Данные не сохраняются в расчётном архиве.</p>
 <details><summary>Числа на каждой точке повтора</summary><div className="gl-3itt-series">{result.models[0].points.map((p,i)=><div className="gl-curve-point" key={p.minutes}><b>{fmt(p.minutes)} мин · измерено Dᵣ {fmt(p.observed_pct)} %</b><div className="gl-practical-kpis">{result.models.flatMap(m=>[metric(m.id+'-pred-'+i,modelTitle(m.id)+' · расчёт',m.points[i].predicted_pct,'%'),metric(m.id+'-err-'+i,modelTitle(m.id)+' · остаток',m.points[i].residual_pp,'п.п.')])}</div></div>)}</div></details>
 </div>}
 </div>}
 </div>
}
