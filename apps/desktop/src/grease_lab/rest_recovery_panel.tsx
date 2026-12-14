import {useState} from 'react';
import {Own3ittPanel,MiningRecoveryObservations} from './own_3itt_panel';
import {recoveryPresets as presets,recoveryAt,recoveryCurve,recoveryStudy as study,recoveryObservations,recoverySourceAudit} from './rest_recovery.mjs';
import {optionalDecimal} from './practical_screen.mjs';
const colors=['#176c82','#a15d23','#7658a1'];
const fmt=(n:number,digits=2)=>n.toLocaleString('ru-RU',{maximumFractionDigits:digits});
function RestPlot({minutes}:{minutes:number}){
 const left=48,top=18,w=330,h=160;
 const x=(t:number)=>left+t/minutes*w,y=(v:number)=>top+h*(1-v);
 return <div className="gl-published-chart gl-recovery-chart" data-testid="rest-curve">
 <h3>Как меняется доля восстановленного дефицита</h3>
 <svg role="img" aria-label="Три условные кривые восстановления при отсутствии сдвига" viewBox="0 0 402 222">
 {[0,.25,.5,.75,1].map(v=><g key={v}><line x1={left} x2={left+w} y1={y(v)} y2={y(v)} stroke="#d7e1e5"/><text x={left-6} y={y(v)+4} fontSize="12" textAnchor="end" fill="currentColor">{v*100}%</text></g>)}
 {[0,.25,.5,.75,1].map(v=><g key={v}><line x1={x(v*minutes)} x2={x(v*minutes)} y1={top} y2={top+h} stroke="#e1e8eb"/><text x={x(v*minutes)} y={top+h+17} fontSize="11" textAnchor="middle" fill="currentColor">{fmt(minutes*v,2)}</text></g>)}
 <text x="216" y="215" textAnchor="middle" fontSize="13" fill="currentColor">Время без сдвига, мин</text>
 {presets.map((p,i)=>{const end=recoveryAt(p.id,minutes)!;return <g key={p.id}><polyline points={recoveryCurve(p.id,minutes).map(v=>x(v.minutes)+','+y(v.restored_fraction)).join(' ')} fill="none" stroke={colors[i]} strokeWidth="2.5" strokeDasharray={i===1?'6 3':i===2?'2 3':undefined}/><circle cx={x(minutes)} cy={y(end.restored_fraction)} r="3.5" fill={colors[i]}/></g>})}
 </svg><div className="gl-published-legend">{presets.map((p,i)=><span key={p.id}><i style={{background:colors[i]}}/>{p.label}</span>)}</div>
 </div>
}
function RestSensitivityPanel({workingTemperature}:{workingTemperature:number|null}){
 const [raw,setRaw]=useState('60');
 const input=optionalDecimal(raw,0,1440),minutes=input.value;
 const audit=recoverySourceAudit();
 return <section className="panel gl-published gl-recovery" data-testid="gl-rest-recovery">
 <small className="eyebrow">ОЦЕНОЧНЫЙ СЦЕНАРИЙ · ТИКСОТРОПИЯ</small><h2>Остановка и восстановление структуры</h2>
 <p className="notice" data-testid="rest-scope">Условная чувствительность при отсутствии сдвига. Это не прогноз восстановления выбранной смазки и не разрешение на пуск. Остановка вала сама по себе не гарантирует отсутствия течения или сдвига внутри узла.</p>
 <p>Применённая температура узла: <b data-testid="rest-work-mode">{workingTemperature===null?'не задана':fmt(workingTemperature)+' °C'}</b>. В сценариях ниже температура не используется: зависимость скорости восстановления от температуры неизвестна.</p>
 <div className="gl-practical-task"><h3>1. Сколько оборудование стоит?</h3>
 <div className="actions gl-subtabs">{[0,5,30,60,240,480,1440].map(t=><button type="button" key={t} data-testid={'rest-pick-'+t} aria-pressed={minutes===t} onClick={()=>setRaw(String(t))}>{t===0?'Без паузы':t<60?t+' мин':t/60+' ч'}</button>)}</div>
 <label className="field"><span>Продолжительность условной паузы, мин</span><input inputMode="decimal" maxLength={60} data-testid="rest-duration" value={raw} aria-invalid={!!input.issue} onChange={e=>setRaw(e.target.value)}/><small>{input.issue?<span role="alert">{input.issue}</span>:'Стартовый пример: 60 минут. Допускается от 0 до 24 ч; пустое поле не равно нулю.'}</small></label>
 </div>
 <div className="gl-practical-task"><h3>2. Сравнение при неизвестном темпе восстановления</h3>
 <p>Три произвольных времени восстановления половины первоначального дефицита: 5 мин, 1 ч и 8 ч. Это учебные допущения для анализа чувствительности, не диапазон свойств смазок и не оценка погрешности. Выбирать коэффициент самостоятельно не нужно.</p>
 <div className="gl-recovery-results">{presets.map((p,i)=>{const v=recoveryAt(p.id,minutes);return <article key={p.id} className="gl-practical-value" style={{borderTop:'3px solid '+colors[i]}}><small>{p.label} · допущение</small><b data-testid={'rest-result-'+p.id} data-value={v===null?'':String(v.restored_fraction)}>{v===null?'—':fmt(100*v.restored_fraction)+' %'}</b><small>Доля восстановленного дефицита структуры</small><div className="gl-thermal-bar-track"><div className="gl-thermal-bar" style={{width:100*(v?.restored_fraction??0)+'%',background:colors[i]}}/></div></article>})}</div>
 {minutes!==null&&minutes>0&&<RestPlot minutes={minutes}/>}
 <p>Используется существующее уравнение структуры L2 в частном случае γ̇ = 0: R = 1 − exp(−t/tRec). Результат — доля восстановления начального дефицита в модели, а не процент от исходной прочности смазки. Начальное состояние и действительное время восстановления неизвестны. В L2 ничего не переносится.</p>
 </div>
 <div className="gl-source" data-testid="rest-observations"><h3>3. Что показал реальный эксперимент при 28 °C</h3>
 <p>Образец на минеральном масле {study.base_oil} с литиевым 12-гидроксистеаратом. После 60 мин сдвига 8,1 с⁻¹ измерялось восстановление G′ в слабом осциллирующем режиме (1 Гц; 0,090 %). Это не рабочий подшипник.</p>
 <div className="gl-recovery-results">{recoveryObservations.map(o=><div key={o.minutes} className="gl-practical-value"><small>После {o.minutes/60} ч восстановления</small><b data-testid={'rest-observed-'+o.minutes} data-value={o.recovery_percent}>{fmt(o.recovery_percent)} %</b><small>G′ = {fmt(o.storage_modulus_Pa)} Па</small></div>)}</div>
 <p>Показатель D<sub>R</sub> из уравнения 1 — доля восстановленного падения модуля G′, а не наблюдаемая переменная структуры L2. Между этими двумя опубликованными точками расчёт не выполняется.</p>
 <details><summary>Проверка пригодности одноэкспоненциальной модели</summary>
 <p>Если исключительно для диагностики предположить полное восстановление и одну экспоненту, по каждой точке отдельно получаются разные постоянные времени: {fmt(audit.implied[0].implied_tRec_min,1)} мин и {fmt(audit.implied[1].implied_tRec_min,1)} мин (в {fmt(audit.ratio_of_implied_constants,1)} раза). Это не идентификация параметров L2.</p>
 <p data-testid="rest-audit" data-status="review-only">Разность 34,92 − 24,05 = {fmt(audit.arithmetic_increment_pp)} процентного пункта; в тексте статьи указано 11,87 %. Исходные точки сохранены без исправления. Универсальная калибровка не допускается.</p></details>
 <p>{study.authors}. {study.citation}. {study.locator}. <a href={study.url} target="_blank" rel="noreferrer">DOI: {study.doi}</a>.</p>
 <p>Другой опыт (J. Bonta, J. T. Pham, 2025, <a href="https://doi.org/10.1115/1.4067661" target="_blank" rel="noreferrer">DOI: 10.1115/1.4067661</a>) показывает, что отношение восстановленного G′ к исходному G′ у отдельных образцов может даже превышать 100 %. Это другой показатель; ограниченная 0–1 модель структуры его не описывает напрямую. Исходные ряды для калибровки не получены.</p>
 </div>
 <MiningRecoveryObservations/>
 <small>Локальный оценочный экран. Не изменяет рабочие материалы A/B, черновик, архивы, расчётный паспорт и существующий опыт L2.</small>
 </section>
}

export function RestRecoveryPanel({workingTemperature}:{workingTemperature:number|null}){
 const [mode,setMode]=useState<'observations'|'own'>('observations');
 return <div data-testid="gl-rest-modes"><div className="actions gl-curve-mode" aria-label="Режим восстановления"><button type="button" aria-pressed={mode==='observations'} data-testid="rest-mode-observations" onClick={()=>setMode('observations')}>Оценка остановки и исследования</button><button type="button" aria-pressed={mode==='own'} data-testid="rest-mode-own" onClick={()=>setMode('own')}>Свой протокол 3ITT</button></div><div hidden={mode!=='observations'}><RestSensitivityPanel workingTemperature={workingTemperature}/></div><div hidden={mode!=='own'}><Own3ittPanel/></div></div>
}
