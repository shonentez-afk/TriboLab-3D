import {useState} from 'react';
import {RecoveryFitPanel} from './recovery_fit_panel';
import {kineticsDemo} from './recovery_fit.mjs';
import {optionalDecimal} from './practical_screen.mjs';
import {analyse3itt,own3ittDemo as demo,trialFields,max3ittChars,max3ittPoints,miningRecoveryStudy as study,miningRecoveryObservations as observations} from './own_3itt.mjs';
import type {TrialKey,TrialResult,TrialRow} from './own_3itt.mjs';
type Raw=Record<TrialKey,string>;
const blank=():Raw=>({T:'',frequency:'',strain:'',shear:'',duration:'',g0:'',g1:''});
const fmt=(n:number|null)=>n===null?'—':n!==0&&(Math.abs(n)<.00001||Math.abs(n)>1e8)?n.toExponential(3).replace('.',','):n.toLocaleString('ru-RU',{maximumFractionDigits:6});
const messages:Record<TrialResult['deficit_state'],string>={metadata_missing:'Укажите условия одного опыта и подтвердите сопоставимость измерений.',baseline_missing:'Для Dᵣ нужны оба исходных модуля G′₀ и G′₁.',no_deficit:'G′₀ ≤ G′₁: положительное падение модуля не установлено. Dᵣ не определён.',zero_mismatch:'При t = 0 модуль ряда не совпадает с G′₁. Уточните начало отсчёта; Dᵣ не рассчитан.',ready:'Dᵣ рассчитан по падению G′₀ − G′₁. Значения не ограничены интервалом 0–100 %.'};
type Series={label:string;color:string;points:{minutes:number;value:number}[]};
function Scatter({title,series,unit,reference,id}:{title:string;series:Series[];unit:string;reference?:number;id:string}){
 const all=series.flatMap(s=>s.points);
 if(!all.length)return null;
 const xmin=0,xmax=Math.max(1,...all.map(p=>p.minutes)),ymin=Math.min(0,...all.map(p=>p.value)),ymax=Math.max(1,reference??0,...all.map(p=>p.value));
 const left=65,top=18,w=280,h=130;
 const x=(t:number)=>left+(t-xmin)/(xmax-xmin)*w,y=(v:number)=>top+(ymax-v)/(ymax-ymin)*h;
 const ticks=[0,.25,.5,.75,1];
 return <div className="gl-published-chart gl-3itt-chart" data-testid={id}><h3>{title}</h3>
 <svg role="img" aria-label={title} viewBox="0 0 380 205">
 {ticks.map(v=><g key={v}><line x1={left} x2={left+w} y1={y(ymin+(ymax-ymin)*v)} y2={y(ymin+(ymax-ymin)*v)} stroke="#d7e1e5"/><text x={left-5} y={y(ymin+(ymax-ymin)*v)+3} fontSize="10" textAnchor="end" fill="currentColor">{fmt(ymin+(ymax-ymin)*v)}</text></g>)}
 {ticks.map(v=><g key={v}><line x1={x(xmax*v)} x2={x(xmax*v)} y1={top} y2={top+h} stroke="#e1e8eb"/><text x={x(xmax*v)} y={top+h+15} fontSize="10" textAnchor="middle" fill="currentColor">{fmt(xmax*v)}</text></g>)}
 {reference!==undefined&&<line x1={left} x2={left+w} y1={y(reference)} y2={y(reference)} stroke="#718691" strokeDasharray="4 4"/>}
 {series.map(s=><g key={s.label}>{s.points.map(p=><circle key={p.minutes} cx={x(p.minutes)} cy={y(p.value)} r="3.3" fill={s.color}><title>{fmt(p.minutes)} мин; {fmt(p.value)} {unit}</title></circle>)}</g>)}
 <text x="12" y="12" fontSize="11" fill="currentColor">{unit}</text><text x="205" y="192" textAnchor="middle" fontSize="11" fill="currentColor">Время восстановления, мин</text></svg>
 <div className="gl-published-legend">{series.filter(s=>s.points.length).map(s=><span key={s.label}><i style={{background:s.color}}/>{s.label}</span>)}</div><small>Только введённые точки; линии прогноза и интерполяция отсутствуют.</small></div>
}
function metric(key:string,label:string,value:number|null,unit:string){
 return <div className="gl-practical-value" key={key} data-testid={'own3itt-metric-'+key}><small>{label}</small><b data-testid={'own3itt-value-'+key} data-value={value===null?'':String(value)}>{fmt(value)}{value===null?'':' '+unit}</b></div>
}
const seriesFrom=(rows:TrialRow[],key:'storage'|'loss'|'recovered_pct'|'initial_pct',label:string,color:string):Series=>({label,color,points:rows.flatMap(row=>{const value=row[key];return value===null?[]:[{minutes:row.minutes,value}]})});
export function MiningRecoveryObservations(){
 return <div className="gl-source" data-testid="mining-3itt-observations"><h3>Свежие и работавшие смазки: исследование 2025 года</h3>
 <p>Четыре образца из сравнительного исследования смазок шарнирного соединения погрузчика. Один лабораторный режим: 40 °C, 8 ч сдвига 100 с⁻¹, 1 ч восстановления, 1 Гц и 0,080 % деформации, три повтора.</p>
 <div className="gl-recovery-results">{observations.map(o=><div key={o.id} className="gl-practical-value"><small>{o.id} · {o.material} · {o.condition}</small><b data-testid={'mining-3itt-'+o.id} data-value={o.recovery_pct===null?'':String(o.recovery_pct)}>{o.reported_full?'Полное к 19 мин':fmt(o.recovery_pct)+' %'}</b><small>{o.reported_full?'Сообщённый момент полного восстановления':'После 60 мин восстановления'}</small></div>)}</div>
 <p>Это опубликованные итоги Dᵣ по падению G′, не универсальные характеристики загустителей. L1/L2 здесь — обозначения образцов статьи, не уровни TriboLab. Исходные ряды предоставляются по запросу автору, кривые не оцифрованы.</p><small>{study.citation} {study.locator}. <a href={study.url} target="_blank" rel="noreferrer">DOI: {study.doi}</a>. <a href={study.license} target="_blank" rel="noreferrer">CC BY 4.0</a>. Русские подписи и представление результатов адаптированы; исходные рисунки не используются.</small></div>
}
export function Own3ittPanel(){
 const [material,setMaterial]=useState(''),[source,setSource]=useState(''),[raw,setRaw]=useState<Raw>(blank),[text,setText]=useState(''),[confirmed,setConfirmed]=useState(false);
 const identified=!!material.trim()&&!!source.trim();
 const keys=Object.keys(trialFields) as TrialKey[];
 const inputs=Object.fromEntries(keys.map(k=>[k,optionalDecimal(raw[k],trialFields[k].min,trialFields[k].max).value])) as Partial<Record<TrialKey,number|null>>;
 const trialInput={material,source,...inputs,text,confirmed};
 const result=analyse3itt(trialInput);
 const last=result.rows.at(-1);
 const [fitRevision,setFitRevision]=useState(0);
 const invalidateFit=()=>setFitRevision(n=>n+1);
 function resetData(){setRaw(blank());setText('');setConfirmed(false);invalidateFit()}
 function identity(k:'material'|'source',value:string){if(k==='material')setMaterial(value);else setSource(value);resetData()}
 function clear(){setMaterial('');setSource('');resetData()}
 function example(data=demo){setMaterial(data.material);setSource(data.source);setRaw(Object.fromEntries(keys.map(k=>[k,String(data[k])])) as Raw);setText(data.text);setConfirmed(true);invalidateFit()}
 function field(k:TrialKey){
  const f=trialFields[k],p=optionalDecimal(raw[k],f.min,f.max);
  return <label className="field" key={k}><span>{f.label}</span><input inputMode="decimal" maxLength={60} disabled={!identified} data-testid={'own3itt-input-'+k} aria-invalid={!!p.issue} value={raw[k]} onChange={e=>{setRaw(o=>({...o,[k]:e.target.value}));setConfirmed(false);invalidateFit()}}/>{p.issue&&<small role="alert">{p.issue}</small>}</label>
 }
 return <section className="panel gl-practical gl-3itt" data-testid="gl-own-3itt" data-scope={result.scope}>
 <small className="eyebrow">ИССЛЕДОВАТЕЛЬСКИЙ РЕЖИМ · СОБСТВЕННЫЙ ОПЫТ</small><h2>Анализ протокола 3ITT</h2>
 <p className="notice">Один образец и один опыт: слабая осцилляция до сдвига, постоянный вращательный сдвиг, слабая осцилляция после сдвига при одной температуре. Измеренный модуль не равен переменной структуры L2. Нет калибровки, прогноза пуска, переноса в каталог или рабочий отчёт.</p>
 <div className="actions"><button type="button" data-testid="own3itt-demo" onClick={()=>example()}>Заполнить учебный пример</button><button type="button" data-testid="own3itt-fit-demo" onClick={()=>example(kineticsDemo)}>Учебный пример кинетики</button><button type="button" data-testid="own3itt-clear" onClick={clear}>Очистить</button></div>
 {source===demo.source&&<p className="notice" data-testid="own3itt-demo-notice">Синтетический ряд для проверки формул; не измерения и не данные реальной марки.</p>}
 <div className="gl-practical-task"><h3>1. Идентичность и условия испытания</h3><div className="fields"><label className="field"><span>Материал / образец / партия</span><input data-testid="own3itt-material" maxLength={200} value={material} onChange={e=>identity('material',e.target.value)}/></label><label className="field"><span>Протокол, прибор, геометрия, зазор и подготовка пробы</span><textarea rows={2} maxLength={2000} data-testid="own3itt-source" value={source} onChange={e=>identity('source',e.target.value)}/></label></div>
 <p>Смена образца или протокола очищает точки и условия. Введите параметры именно этого опыта, не рабочие обороты подшипника.</p>
 <div className="fields">{(['T','frequency','strain','shear','duration'] as TrialKey[]).map(field)}</div></div>
 <div className="gl-practical-task"><h3>2. Исходные модули</h3><div className="fields">{field('g0')}{field('g1')}</div>
 <p>G′₀ — среднее до разрушающего сдвига; G′₁ — первое достоверное измерение после него при слабой осцилляции. Время t=0 соответствует G′₁, если такая строка присутствует. Не подставлять модуль из другого испытания.</p></div>
 <div className="gl-practical-task"><h3>3. Ряд восстановления</h3><p>Вставьте из таблицы до {max3ittPoints} строк: время, мин; G′, Па; G″, Па (необязательно). Разделитель — табуляция или точка с запятой. Дробные числа с точкой или запятой; единицы в ячейках не нужны. Время строго возрастает. Можно использовать заголовок t_min;G_storage_Pa;G_loss_Pa.</p>
 <label className="field"><span>Временной ряд третьего интервала</span><textarea rows={6} maxLength={max3ittChars} disabled={!identified} spellCheck={false} data-testid="own3itt-data" aria-invalid={result.parse_status==='invalid'} value={text} onChange={e=>{setText(e.target.value);setConfirmed(false);invalidateFit()}} placeholder={'0;2000;1000\n5;4000;1600'}/></label>
 <p className={result.parse_status==='invalid'?'notice':'muted'} data-testid="own3itt-parse" data-state={result.parse_status}>{result.parse_status==='ready'?'Принято точек: '+result.rows.length:result.parse_status==='empty'?'Нет введённых точек':(result.line===null?'':'Строка '+result.line+': ')+result.error}</p>
 <label className="confirm"><input type="checkbox" data-testid="own3itt-confirm" disabled={!identified} checked={confirmed} onChange={e=>{setConfirmed(e.target.checked);invalidateFit()}}/> Подтверждаю один протокол, постоянную температуру, одинаковый измерительный режим в линейной области до и после нагрузки; G′₀/G′₁ и точки относятся к этому опыту.</label><small>Это подтверждение пользователя, а не проверка документа. Изменение ввода снимает подтверждение.</small></div>
 <div className="gl-practical-task"><h3>4. Результаты эксперимента</h3><p className="gl-source" data-testid="own3itt-deficit" data-state={result.deficit_state}>{messages[result.deficit_state]}</p>
 <div className="gl-practical-kpis">{metric('loss','Падение исходного модуля',result.initial_loss_pct,'%')}{metric('last-time','Последняя точка',last?.minutes??null,'мин')}{metric('last-recovered','Восстановленная доля падения Dᵣ',last?.recovered_pct??null,'%')}{metric('last-initial','Доля исходного модуля G′/G′₀',last?.initial_pct??null,'%')}{metric('last-tan','Коэффициент потерь tan δ',last?.tan_delta??null,'')}</div>
 <p>Dᵣ = 100·(G′(t) − G′₁)/(G′₀ − G′₁); G′/G′₀ = 100·G′(t)/G′₀; tan δ = G″/G′. Эти показатели различаются. Отрицательный Dᵣ или значение выше 100 % сохраняется и требует проверки опыта, не обрезается. При отсутствии G″ коэффициент потерь не вычисляется.</p>
 <Scatter title="Измеренные модули" id="own3itt-raw-plot" unit="Па" series={[seriesFrom(result.rows,'storage','G′','#176c82'),seriesFrom(result.rows,'loss','G″','#a15d23')]}/>
 <Scatter title="Две нормировки восстановления" id="own3itt-normal-plot" unit="%" reference={100} series={[seriesFrom(result.rows,'recovered_pct','Dᵣ','#176c82'),seriesFrom(result.rows,'initial_pct','G′/G′₀','#7658a1')]}/>
 {result.rows.length>0&&<div className="gl-3itt-series" data-testid="own3itt-series" aria-label="Введённые точки и расчётные показатели">{result.rows.map((row,i)=><div className="gl-curve-point" data-testid={'own3itt-row-'+i} key={row.minutes}><b>{fmt(row.minutes)} мин</b><div className="gl-practical-kpis">{metric(i+'-g','G′',row.storage,'Па')}{metric(i+'-loss','G″',row.loss,'Па')}{metric(i+'-recovered','Dᵣ',row.recovered_pct,'%')}{metric(i+'-initial','G′/G′₀',row.initial_pct,'%')}{metric(i+'-tan','tan δ',row.tan_delta,'')}</div></div>)}</div>}
 <p className="muted">Этот блок показывает только наблюдения, без сглаживания и автоматического подбора. Отдельная диагностика ниже запускается явно. Данные не сохраняются в расчётных архивах.</p></div>
 <RecoveryFitPanel key={fitRevision} trial={result} primary={trialInput}/>
 </section>
}
