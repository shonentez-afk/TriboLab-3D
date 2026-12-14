import {useState} from 'react';
import {agingSource as source,agingMetrics,agingComparison,agingDays,agingSpecificationSource,agingSpecificationFields,agingSpecifications} from './aging_observations.mjs';
import type {AgingMetricId,AgingComparison} from './aging_observations.mjs';
const colors=['#176c82','#a15d23','#7658a1'];
const fmt=(n:number,digits=4)=>n.toLocaleString('ru-RU',{maximumFractionDigits:digits});
const signed=(n:number)=>Math.abs(n)<.005?'0 %':(n>0?'+':'')+fmt(n,2)+' %';
function nice(n:number){const b=10**Math.floor(Math.log10(Math.max(n,.000001)));return b*([1,2,2.5,5,10].find(v=>v>=n/b-1e-12)??10)}
function Plot({comparison,relative}:{comparison:AgingComparison;relative:boolean}){
 const all=comparison.samples.flatMap(p=>p.rows.map(r=>relative?r.change_pct:r.value));
 const min=Math.min(0,...all),max=Math.max(0,...all);
 const step=nice((max-min)/4),lo=Math.floor(min/step)*step,hi=Math.max(step,Math.ceil(max/step)*step);
 const ticks=Array.from({length:Math.round((hi-lo)/step)+1},(_,i)=>lo+i*step);
 const x=(t:number)=>61+t/30*275,y=(v:number)=>16+(hi-v)/(hi-lo)*134;
 const unit=relative?'%':comparison.metric.unit;
 return <figure className="gl-published-chart gl-aging-chart" data-testid="aging-plot" data-mode={relative?'relative':'absolute'} data-y-min={String(lo)} data-y-max={String(hi)}>
 <h3>{comparison.metric.label} · {relative?'изменение к свежему образцу':'табличные значения'}</h3>
 <svg role="img" aria-label={comparison.metric.label+', '+unit+', только измеренные сроки'} viewBox="0 0 370 204">
 {ticks.map(v=><g key={v}><line x1="61" x2="336" y1={y(v)} y2={y(v)} stroke="#d7e1e5"/><text x="55" y={y(v)+4} fontSize="12" textAnchor="end" fill="currentColor">{fmt(v,2)}</text></g>)}
 {agingDays.map(t=><g key={t}><line x1={x(t)} x2={x(t)} y1="16" y2="150" stroke="#e1e8eb"/><text x={x(t)} y="166" fontSize="12" textAnchor="middle" fill="currentColor">{t}</text></g>)}
 {relative&&<line x1="61" x2="336" y1={y(0)} y2={y(0)} stroke="#718691" strokeWidth="1.5"/>}
 {comparison.samples.map((p,i)=><g key={p.id}>{p.rows.map(row=>{
  const v=relative?row.change_pct:row.value,cx=x(row.day),cy=y(v),c=colors[i],tooltip=p.sample+' · '+row.day+' сут. · '+fmt(v)+' '+unit;
  // Concentric markers retain all three identities at the coincident baseline.
  return i===0?<circle key={row.day} cx={cx} cy={cy} r="3" fill={c}><title>{tooltip}</title></circle>:i===1?<rect key={row.day} x={cx-5} y={cy-5} width="10" height="10" stroke={c} strokeWidth="1.5" fill="none"><title>{tooltip}</title></rect>:<path key={row.day} d={'M '+cx+' '+(cy-9)+' L '+(cx+9)+' '+cy+' L '+cx+' '+(cy+9)+' L '+(cx-9)+' '+cy+' Z'} stroke={c} strokeWidth="1.5" fill="none"><title>{tooltip}</title></path>;
 })}</g>)}
 <text x="9" y="12" fontSize="10" fill="currentColor">{unit}</text><text x="202" y="192" fontSize="12" textAnchor="middle" fill="currentColor">Выдержка в печи, сут.</text></svg>
 <div className="gl-published-legend">{comparison.samples.map((p,i)=><span key={p.id}><i style={{background:colors[i]}}/>{p.sample} {['(точка)','(квадрат)','(ромб)'][i]}</span>)}</div>
 <figcaption className="muted">Одинаковая шкала для всех образцов. Только четыре опубликованные точки; линии интерполяции и прогноз отсутствуют.</figcaption>
 </figure>
}
function Specifications(){
 const [open,setOpen]=useState(false);
 return <div className="gl-practical-task gl-aging-specifications" data-testid="aging-specifications">
 <h3>3. Исходные характеристики этих составов</h3>
 <p>Таблица 2 той же публикации. Плотность и кинематическая вязкость относятся к базовому маслу; каплепадение и маслоотделение — отдельные испытания смазки. Это не новые результаты выдержки при 130 °C.</p>
 <button type="button" aria-expanded={open} data-testid="aging-specifications-toggle" onClick={()=>setOpen(v=>!v)}>{open?'Скрыть характеристики':'Показать характеристики трёх составов'}</button>
 {open&&<div data-testid="aging-specifications-content" data-scope="published_research_specifications">
 <p className="notice" data-testid="aging-specifications-guard">Плотность базового масла не равна измеренной плотности смазки. Каплепадение не является предельной рабочей температурой. Маслоотделение DIN 51817 (% за 7 суток при 40 °C) не равно показателю dᵦ (мм) и не задаёт скорость выделения масла в узле. Не переносить в A/B, L2, рабочий калькулятор или каталог.</p>
 <div className="gl-aging-samples">{agingSpecifications.map((p,i)=><article className="gl-sample gl-aging-sample gl-aging-spec-card" key={p.id} data-testid={'aging-spec-card-'+i}><h4>{p.sample} · {p.label}</h4><p className="muted">NLGI {fmt(p.nlgi)} · исследовательский состав</p>
 <div className="gl-aging-spec-fields">{agingSpecificationFields.map(f=><div className="gl-practical-value" key={f.id} data-testid={'aging-spec-field-'+i+'-'+f.id} data-basis={f.basis}><small>{f.label}</small><b data-testid={'aging-spec-value-'+i+'-'+f.id} data-value={String(p.values[f.id])}>{fmt(p.values[f.id])} {f.unit}</b><small>{f.method}</small></div>)}</div></article>)}</div>
 <small data-testid="aging-specification-source">{agingSpecificationSource.locator}. DOI: {agingSpecificationSource.doi}. Текстовая сверка выполнена; визуальная сверка страницы оригинала пока не выполнена. Неопределённость не указана.</small>
 </div>}</div>
}
export function AgingObservationsPanel({workingTemperature}:{workingTemperature:number|null}){
 const [metric,setMetric]=useState<AgingMetricId>('storage'),[relative,setRelative]=useState(false);
 const comparison=agingComparison(metric)!;
 return <section className="panel gl-practical gl-aging" data-testid="gl-aging-observations" data-scope={comparison.scope}>
 <small className="eyebrow">НАУЧНЫЕ НАБЛЮДЕНИЯ · НЕ ПРОГНОЗ РЕСУРСА</small>
 <h2>Как меняются свойства при термической выдержке</h2>
 <p className="notice">Три исследованных состава, выдержка при 130 °C в азотной атмосфере вакуумной печи. Это не подшипниковый стенд и не ваш материал A/B. Нельзя переводить дни выдержки в ресурс смазки, периодичность пополнения или температуру рабочего узла.</p>
 <div className="gl-source" data-testid="aging-conditions"><b>Температура выдержки: <span data-testid="aging-oven-temperature">130 °C</span></b><p>Температура вашего узла: <span data-testid="aging-work-mode">{workingTemperature===null?'не задана':fmt(workingTemperature)+' °C'}</span>. Температуры отдельных измерений свойств не установлены по доступной сводной таблице.</p><small>Источник — опубликованные табличные значения, не исходные файлы прибора. Текстовая сверка выполнена, визуальная сверка страницы оригинала пока не выполнена.</small></div>
 <div className="gl-practical-task"><h3>1. Выберите свойство</h3><div className="gl-profile-choices">{agingMetrics.map(m=><button type="button" className="gl-profile-choice" key={m.id} data-testid={'aging-property-'+m.id} aria-pressed={metric===m.id} onClick={()=>setMetric(m.id)}><b>{m.label} · {m.symbol}</b><small>{m.unit}</small></button>)}</div><p data-testid="aging-property-note">{comparison.metric.note}</p>
 <h3>2. Сравнение трёх составов</h3><div className="actions"><button type="button" data-testid="aging-mode-absolute" aria-pressed={!relative} onClick={()=>setRelative(false)}>Значения</button><button type="button" data-testid="aging-mode-relative" aria-pressed={relative} onClick={()=>setRelative(true)}>Изменение, %</button></div><p className="muted">Изменение каждого состава относительно его собственного значения на 0-е сутки: Δ = (x − x₀)/x₀ × 100 %. Это не процент ресурса или качества смазки.</p><Plot comparison={comparison} relative={relative}/>
 <div className="gl-aging-samples">{comparison.samples.map((p,i)=><article className="gl-sample gl-aging-sample" key={p.id} data-testid={'aging-sample-'+i}><h3>{p.sample} · {p.label}</h3><p className="muted">NLGI {fmt(p.nlgi)} · исследовательское обозначение, торговая марка не установлена.</p>
 <div className="gl-practical-kpis">{p.rows.map(row=><div className="gl-practical-value" key={row.day} data-testid={'aging-row-'+i+'-'+row.day}><small>{row.day===0?'Свежий образец':row.day+' суток'}</small><b data-testid={'aging-value-'+i+'-'+row.day} data-value={String(row.value)}>{fmt(row.value)} {comparison.metric.unit}</b><small data-testid={'aging-change-'+i+'-'+row.day} data-value={String(row.change_pct)}>{signed(row.change_pct)} к свежему</small></div>)}</div>
 <p className="gl-source" data-testid={'aging-pattern-'+i} data-state={p.nonmonotonic?'nonmonotonic':'no_reversal'}>{p.nonmonotonic?'Знак изменения между соседними измеренными сроками меняется.':'Разворота тренда в четырёх табличных точках нет.'} Это описание ряда, а не модель старения.</p>
 </article>)}</div></div>
 <Specifications/>
 <div className="gl-source" data-testid="aging-source"><h3>Происхождение данных</h3><p>{source.authors}. {source.title}. {source.publication}. {source.locator}.</p><p><a href={source.url} target="_blank" rel="noreferrer">DOI: {source.doi}</a> · <a href={source.repository_url} target="_blank" rel="noreferrer">Репозиторий University of Twente</a> · <a href={source.license_url} target="_blank" rel="noreferrer">{source.license}</a></p><p>Таблица воспроизводит измерения из <a href={source.experiment_url} target="_blank" rel="noreferrer">{source.experiment_doi}</a>. Русские подписи и представление адаптированы; исходные рисунки не используются. Погрешности и первичные ряды не извлечены. Не используем эти данные для расчёта L2, назначения норм, автоматического выбора марки, k(T), cp(T), плотности или коэффициента объёмного расширения.</p></div>
 </section>
}
