import {useState} from 'react';
import {temperatureSource as source,temperatureLevels as levels,temperatureSamples as samples,temperatureObservation,temperatureAudit} from './temperature_observations.mjs';
import type {TemperatureSample} from './temperature_observations.mjs';
const fmt=(n:number,digits=2)=>n.toLocaleString('ru-RU',{maximumFractionDigits:digits});
function RangePlot({sample,selected}:{sample:TemperatureSample;selected:number}){
 const left=64,top=20,w=312,h=192;
 // Common logarithmic scale across all three samples; no interpolation.
 const ymin=-1,ymax=7;
 const y=(v:number)=>top+h*(ymax-Math.log10(v))/(ymax-ymin);
 const x=(T:number)=>left+32+(T+20)/120*(w-64);
 return <div className="gl-published-chart"><h3>Диапазон вязкости при каждой температуре</h3>
 <svg role="img" aria-label="Опубликованные диапазоны вязкости, логарифмическая шкала, четыре температуры" viewBox="0 0 402 258">
 {[0.1,1,10,100,1000,10000,100000,1000000,10000000].map(v=><g key={v}><line x1={left} x2={left+w} y1={y(v)} y2={y(v)} stroke="#d7e1e5"/><text x={left-6} y={y(v)+4} fontSize="11" textAnchor="end" fill="currentColor">{v>=1000?('10^'+Math.round(Math.log10(v))):fmt(v,1)}</text></g>)}
 {sample.rows.map(row=><g key={row.temperature_C}>
 {row.temperature_C===selected&&<rect x={x(row.temperature_C)-21} y={top} width="42" height={h} fill="#e1eff1"/>}
 <line x1={x(row.temperature_C)} x2={x(row.temperature_C)} y1={y(row.reported_upper_Pa_s)} y2={y(row.reported_lower_Pa_s)} stroke="#176c82" strokeWidth="4"/>
 <circle cx={x(row.temperature_C)} cy={y(row.reported_upper_Pa_s)} r="5" fill="#176c82"/>
 <circle cx={x(row.temperature_C)} cy={y(row.reported_lower_Pa_s)} r="5" fill="#a15d23"/>
 <text x={x(row.temperature_C)} y={top+h+19} fontSize="13" textAnchor="middle" fill="currentColor">{row.temperature_C}</text>
 </g>)}
 <text x="5" y="12" fontSize="12" fill="currentColor">Па·с</text><text x="220" y="251" fontSize="13" textAnchor="middle" fill="currentColor">Температура, °C</text>
 </svg><div className="gl-published-legend"><span><i style={{background:'#176c82'}}/>Верхняя граница</span><span><i style={{background:'#a15d23'}}/>Нижняя граница</span></div><p className="muted">Шкала логарифмическая. Вертикальный отрезок показывает опубликованный диапазон при изменении скорости сдвига, не погрешность и не температурную интерполяцию.</p></div>
}
export function TemperatureObservationsPanel({workingTemperature}:{workingTemperature:number|null}){
 const [id,setId]=useState(samples[0].id),[temperature,setTemperature]=useState(20);
 const sample=samples.find(s=>s.id===id)!;
 const row=temperatureObservation(id,temperature)!,audit=temperatureAudit(id,temperature)!;
 return <section className="panel gl-published gl-temp-observations" data-testid="gl-temperature-library">
 <small className="eyebrow">НАУЧНЫЕ НАБЛЮДЕНИЯ · ОЦЕНКА ДАННЫХ</small><h2>Вязкость смазки при разных температурах</h2>
 <p className="notice" data-testid="temperature-scope">Исследованные в статье образцы, не паспортные свойства текущих смазок A/B. Расчётные HB-профили этого источника изолированы: опубликованные таблицы требуют дополнительной сверки. Перенос в L2, каталог и рабочие отчёты заблокирован.</p>
 <p>Ваш узел: <b data-testid="temperature-work-mode">{workingTemperature===null?'температура не задана':fmt(workingTemperature)+' °C'}</b>. Ниже выбирается температура опыта, независимо от вашего узла.</p>
 <h3>Исследованный образец</h3><div className="gl-profile-choices">{samples.map(s=><button type="button" className="gl-profile-choice" key={s.id} data-testid={'temperature-pick-'+s.sample} aria-pressed={id===s.id} onClick={()=>setId(s.id)}><b>{s.label}</b><small>Образец {s.sample} · публикация 2023</small></button>)}</div>
 <h3>Температура опыта</h3><div className="actions">{levels.map(T=><button type="button" key={T} data-testid={'temperature-pick-T'+T} aria-pressed={temperature===T} onClick={()=>setTemperature(T)}>{T} °C</button>)}</div>
 <div className="gl-source"><b>{sample.label} · <span data-testid="temperature-selected">{temperature} °C</span></b><p>Таблица 4: изменение кажущейся динамической вязкости при скорости сдвига 0,01–100 с⁻¹.</p>
 <div className="gl-practical-kpis"><div className="gl-practical-value"><small>Нижняя граница</small><b data-testid="temperature-lower" data-value={row.reported_lower_Pa_s}>{fmt(row.reported_lower_Pa_s)} Па·с</b></div><div className="gl-practical-value"><small>Верхняя граница</small><b data-testid="temperature-upper" data-value={row.reported_upper_Pa_s}>{fmt(row.reported_upper_Pa_s)} Па·с</b></div></div></div>
 <RangePlot sample={sample} selected={temperature}/>
 <div className="gl-temp-table" role="table" aria-label="Опубликованные границы вязкости"><div role="row" className="gl-temp-row gl-temp-head"><span role="columnheader">°C</span><span role="columnheader">Нижняя, Па·с</span><span role="columnheader">Верхняя, Па·с</span></div>{sample.rows.map(r=><div role="row" key={r.temperature_C} className={'gl-temp-row'+(r.temperature_C===temperature?' selected':'')}><span role="cell">{r.temperature_C}</span><span role="cell">{fmt(r.reported_lower_Pa_s)}</span><span role="cell">{fmt(r.reported_upper_Pa_s)}</span></div>)}</div>
 <section className="gl-source" data-testid="temperature-audit" data-status="review-only"><h3>Проверка источника — почему модель не используется</h3>
 <p>Из уравнения таблицы 5 вычислена вязкость при 100 с⁻¹. Она сопоставлена с нижней границей таблицы 4, поскольку авторы описывают уменьшение вязкости при увеличении скорости сдвига. Это проверка согласованности публикации, а не новый замер.</p>
 <div className="gl-practical-kpis"><div className="gl-practical-value"><small>HB при 100 с⁻¹ (только проверка)</small><b data-testid="temperature-fit" data-value={audit.fit_at_100_Pa_s}>{fmt(audit.fit_at_100_Pa_s)} Па·с</b></div><div className="gl-practical-value"><small>Отношение HB к нижней границе</small><b data-testid="temperature-ratio" data-value={audit.ratio_to_reported_lower}>{fmt(audit.ratio_to_reported_lower)}×</b></div></div>
 <p>Часть расхождений существенна. Даже близкое совпадение одной точки не подтверждает кривую. Все 12 наборов HB имеют статус «Только проверка источника» до получения уточнённых данных. Программа не исправляет опубликованные коэффициенты по догадке.</p></section>
 <div className="gl-source"><h3>Источник и условия</h3><p>{source.authors}. {source.title}. Lubricants 2023, 11(7), 299. {source.locator}.</p><p><a href={source.url} target="_blank" rel="noreferrer">DOI: {source.doi}</a> · <a href={source.license_url} target="_blank" rel="noreferrer">{source.license}</a></p><p>Реометр MCR302, PP25, зазор 1 мм, контролируемая скорость сдвига. Условия −20, 20, 60 и 100 °C. Исходные ряды, идентификатор партии и погрешность в таблицах не указаны. Отсутствует интерполяция, вывод температуры пуска, пригодности смазки или реального течения в подшипнике.</p></div>
 </section>
}
