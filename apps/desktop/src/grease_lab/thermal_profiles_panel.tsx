import {useState} from 'react';
import {AgingObservationsPanel} from './aging_observations_panel';
import {thermalSource as source,thermalSamples as samples,thermalPortion} from './thermal_profiles.mjs';
import type {ThermalSample,ThermalPortion} from './thermal_profiles.mjs';
import {optionalDecimal} from './practical_screen.mjs';
const prefix=source.id+':';
const fmt=(n:number|null,digits=4)=>n===null?'—':n.toLocaleString('ru-RU',{maximumFractionDigits:digits});
type Kind='mass'|'volume';
function Metric({id,label,value,unit}:{id:string;label:string;value:number|null;unit:string}){
 return <div className="gl-practical-value"><small>{label}</small><b data-testid={id} data-value={value===null?'':String(value)}>{fmt(value)}{value===null?'':' '+unit}</b></div>
}
function Result({p,result}:{p:ThermalSample;result:ThermalPortion}){
 return <article className="gl-sample gl-thermal-result" data-testid={'thermal-result-'+p.sample}>
 <h3>{p.sample} · {p.label}</h3>
 {p.nlgi!==null&&<p className="muted">NLGI {p.nlgi}; загуститель {fmt(p.thickener_pct)} % по массе; вязкость базового масла при 40 °C: {fmt(p.oil_nu40_mm2_s)} мм²/с.</p>}
 <div className="gl-practical-kpis">
 <Metric id={'thermal-rho-'+p.sample} label="Экспериментальная плотность" value={p.rho_kg_m3} unit="кг/м³"/>
 <Metric id={'thermal-cp-'+p.sample} label="Удельная теплоёмкость" value={p.cp_J_kg_K} unit="Дж/(кг·К)"/>
 <Metric id={'thermal-volumetric-'+p.sample} label="Объёмная теплоёмкость" value={result.volumetric_capacity_J_cm3_K} unit="Дж/(см³·К)"/>
 <Metric id={'thermal-mass-'+p.sample} label="Масса порции" value={result.mass_g} unit="г"/>
 <Metric id={'thermal-volume-'+p.sample} label="Объём порции" value={result.volume_cm3} unit="см³"/>
 <Metric id={'thermal-capacity-'+p.sample} label="Теплоёмкость порции при 20 °C" value={result.capacity_J_K} unit="Дж/К"/>
 </div><small>Плотность из экспериментального столбца таблицы 4, не расчётная плотность смеси ({fmt(p.theoretical_rho_g_cm3*1000)} кг/м³). Погрешность не указана.</small>
 </article>
}
function HeatCapacityPanel({workingTemperature}:{workingTemperature:number|null}){
 const [chosen,setChosen]=useState<string[]>([prefix+'C4',prefix+'C7']);
 const [kind,setKind]=useState<Kind>('mass'),[raw,setRaw]=useState<Record<Kind,string>>({mass:'100',volume:''});
 const input=optionalDecimal(raw[kind],0,1e6);
 const rows=chosen.flatMap(id=>{const p=samples.find(p=>p.id===id),result=thermalPortion(id,20,kind,input.value);return p&&result?[{p,result}]:[]});
 const maximum=Math.max(0,...rows.map(({result})=>result.capacity_J_K??0));
 function toggle(id:string){setChosen(old=>old.includes(id)?old.filter(x=>x!==id):old.length<2?[...old,id]:old)}
 return <section className="panel gl-published gl-thermal" data-testid="gl-thermal-library">
 <small className="eyebrow">ОЦЕНОЧНЫЙ СЦЕНАРИЙ · ТЕПЛОФИЗИКА</small><h2>Теплоёмкость смазки</h2>
 <p className="notice" data-testid="thermal-scope">Справочные данные исследовательских образцов, не свойства ваших смазок A/B. Расчёт только для порции смазки около 20 °C, не для всего подшипникового узла. Перенос в рабочий отчёт или L2 отсутствует.</p>
 <div className="gl-source"><b>Температура свойств: <span data-testid="thermal-reference-temperature">20 °C</span></b><p>Температура вашего узла: <span data-testid="thermal-work-mode">{workingTemperature===null?'не задана':fmt(workingTemperature)+' °C'}</span>. Температурная зависимость теплоёмкости этих образцов не задана.</p></div>
 <h3>Выберите до двух образцов</h3><div className="gl-profile-choices">{samples.map(p=><button type="button" className="gl-profile-choice" key={p.id} data-testid={'thermal-pick-'+p.sample} aria-pressed={chosen.includes(p.id)} disabled={!chosen.includes(p.id)&&chosen.length===2} onClick={()=>toggle(p.id)}><b>{p.sample} · {p.label}</b><small>{p.nlgi===null?'Биогенная серия':'NLGI '+p.nlgi+' · '+fmt(p.oil_nu40_mm2_s)+' мм²/с'}</small></button>)}</div>
 <p className="muted" data-testid="thermal-count">Выбрано {chosen.length} из 2. Чтобы выбрать другой, снимите один из отмеченных образцов.</p>
 <div className="gl-practical-task"><h3>Известный размер порции</h3><div className="actions"><button type="button" aria-pressed={kind==='mass'} data-testid="thermal-mode-mass" onClick={()=>setKind('mass')}>Масса, г</button><button type="button" aria-pressed={kind==='volume'} data-testid="thermal-mode-volume" onClick={()=>setKind('volume')}>Объём, см³</button></div>
 <label className="field"><span>{kind==='mass'?'Одинаковая масса образцов, г':'Одинаковый объём образцов, см³'}</span><input inputMode="decimal" maxLength={60} data-testid="thermal-amount" aria-invalid={!!input.issue} value={raw[kind]} onChange={e=>setRaw(o=>({...o,[kind]:e.target.value}))}/><small>{input.issue?<span role="alert">{input.issue}</span>:'100 г — стартовый условный пример. Можно ввести известное количество или оставить поле пустым.'}</small></label>
 <p>Для сравнения по объёму используется экспериментальная плотность. При переключении массы/объёма значение не копируется и не подменяется.</p></div>
 {rows.length>0?<><div className="gl-thermal-results">{rows.map(({p,result})=><Result key={p.id} p={p} result={result}/>)}</div>
 {maximum>0&&<div className="gl-source" data-testid="thermal-comparison"><h3>Сравнение теплоёмкости одинаковой {kind==='mass'?'массы':'вместимости'}</h3>{rows.map(({p,result})=><div key={p.id} className="gl-thermal-bar-row"><span>{p.sample}</span><div className="gl-thermal-bar-track"><div className="gl-thermal-bar" style={{width:100*(result.capacity_J_K??0)/maximum+'%'}}/></div><b>{fmt(result.capacity_J_K,2)} Дж/К</b></div>)}</div>}</>:<p className="muted">Выберите хотя бы один образец.</p>}
 <div className="gl-source" data-testid="thermal-source"><h3>Происхождение данных и смысл результата</h3><p>{source.authors}. {source.title}. {source.publication}. {source.locator}.</p><p><a href={source.url} target="_blank" rel="noreferrer">DOI: {source.doi}</a> · <a href={source.license_url} target="_blank" rel="noreferrer">{source.license}</a></p><p>C = m·c; при известном объёме m = ρV. Теплоёмкость в Дж/К характеризует изменение тепловой энергии на малое изменение температуры около 20 °C. Это не прогноз конечного нагрева. Для него требуются тепловыделение, теплопередача, теплоёмкости деталей и свойства при рабочей температуре. Не используем эти образцы как паспорт марки и не подбираем по NLGI.</p></div>
 </section>
}

// A separate reference library, not shared material inputs or a new solver.
export function ThermalProfilesPanel({workingTemperature}:{workingTemperature:number|null}){
 const [mode,setMode]=useState<'capacity'|'aging'>('capacity');
 return <div data-testid="gl-thermal-modes"><div className="actions gl-curve-mode" aria-label="Раздел теплофизики"><button type="button" aria-pressed={mode==='capacity'} data-testid="thermal-library-capacity" onClick={()=>setMode('capacity')}>Теплоёмкость порции</button><button type="button" aria-pressed={mode==='aging'} data-testid="thermal-library-aging" onClick={()=>setMode('aging')}>Термическое старение</button></div><div hidden={mode!=='capacity'}><HeatCapacityPanel workingTemperature={workingTemperature}/></div><div hidden={mode!=='aging'}><AgingObservationsPanel workingTemperature={workingTemperature}/></div></div>
}
