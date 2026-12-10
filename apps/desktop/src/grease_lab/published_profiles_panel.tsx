import {useState} from 'react';
import {publication,publishedProfiles,publishedPoint,publishedCurve} from './published_profiles.mjs';
import type {PublishedProfile,PublishedPoint} from './published_profiles.mjs';
const fmt=(n:number,digits=2)=>n.toLocaleString('ru-RU',{maximumFractionDigits:digits});
const colors=['#176c82','#a15d23'];
const prefix=publication.id+':';
function CurvePlot({profiles,gamma,quantity,title,unit}:{profiles:PublishedProfile[];gamma:number;quantity:'stress_Pa'|'apparent_Pa_s';title:string;unit:string}){
 const curves=profiles.map(p=>({p,points:publishedCurve(p.id,publication.temperature_C)}));
 const max=Math.max(1,...curves.flatMap(c=>c.points.map(p=>p[quantity])));
 const step=10**Math.floor(Math.log10(max/4)),top=Math.ceil(max/(step*2))*step*2;
 const l=56,t=20,w=326,h=150;
 const x=(v:number)=>l+w*Math.log10(v/10),y=(v:number)=>t+h*(1-v/top);
 const ticks=[10,20,50,100];
 return <div className="gl-published-chart"><h3>{title}</h3>
 <svg role="img" aria-label={title+' при 25 °C, от 10 до 100 обратных секунд'} viewBox="0 0 402 218">
 {[0,1,2,3,4].map(i=>{const v=top*i/4,yy=y(v);return <g key={i}><line x1={l} y1={yy} x2={l+w} y2={yy} stroke="#d7e1e5"/><text x={l-7} y={yy+4} textAnchor="end" fontSize="13" fill="currentColor">{fmt(v,0)}</text></g>})}
 {ticks.map(v=><g key={v}><line x1={x(v)} y1={t} x2={x(v)} y2={t+h} stroke="#e1e8eb"/><text x={x(v)} y={t+h+17} textAnchor="middle" fontSize="13" fill="currentColor">{v}</text></g>)}
 <line x1={l} y1={t+h} x2={l+w} y2={t+h} stroke="#70818a"/>
 <line x1={l} y1={t} x2={l} y2={t+h} stroke="#70818a"/>
 <text x="5" y="12" fontSize="13" fill="currentColor">{unit}</text><text x={l+w/2} y="215" textAnchor="middle" fontSize="14" fill="currentColor">Скорость сдвига, с⁻¹ (лог.)</text>
 <line x1={x(gamma)} y1={t} x2={x(gamma)} y2={t+h} stroke="#7d8d96" strokeDasharray="4 4"/>
 {curves.map((c,i)=>{const point=publishedPoint(c.p.id,25,gamma);return <g key={c.p.id}><polyline fill="none" stroke={colors[i]} strokeWidth="2.5" strokeDasharray={i===1?"6 3":undefined} points={c.points.map(p=>x(p.gamma_s_1)+','+y(p[quantity])).join(' ')}/>{point&&<circle cx={x(gamma)} cy={y(point[quantity])} r="4" fill={colors[i]}/>}</g>})}
 </svg><div className="gl-published-legend">{profiles.map((p,i)=><span key={p.id}><i style={{background:colors[i]}}/>{p.label}</span>)}</div></div>
}
function SampleResult({profile:p,point,color}:{profile:PublishedProfile;point:PublishedPoint;color:string}){
 const id=p.id.slice(prefix.length);
 return <article className="gl-sample gl-published-result" style={{borderTop:'3px solid '+color}} data-testid={'published-result-'+id}>
 <small>Исследовательский образец · {p.original}</small><h3>{p.label} · NLGI {p.nlgi}</h3>
 <div className="gl-practical-kpis">
 <div className="gl-practical-value"><small>Предел текучести τ₀</small><b data-testid={'published-tau-'+id}>{fmt(p.tau)} Па</b></div>
 <div className="gl-practical-value"><small>Коэффициент K</small><b>{fmt(p.K)} Па·сⁿ</b></div>
 <div className="gl-practical-value"><small>Индекс течения n</small><b>{fmt(p.n)}</b></div>
 <div className="gl-practical-value"><small>Напряжение сдвига</small><b data-testid={'published-stress-'+id} data-value={point.stress_Pa}>{fmt(point.stress_Pa)} Па</b></div>
 <div className="gl-practical-value"><small>Кажущаяся динамическая вязкость</small><b data-testid={'published-viscosity-'+id} data-value={point.apparent_Pa_s}>{fmt(point.apparent_Pa_s)} Па·с</b></div>
 </div><small>Базовое масло: минеральное, динамическая вязкость при 40 °C: {p.base_oil_dynamic_cP_40} мПа·с (табл. 1). Не вязкость пластичной смазки и не мм²/с.</small>
 </article>
}
export function PublishedProfilesPanel({workingTemperature}:{workingTemperature:number|null}){
 const [chosen,setChosen]=useState<string[]>([prefix+'lithium',prefix+'polyurea']),[gamma,setGamma]=useState(20);
 const profiles=chosen.flatMap(id=>{const p=publishedProfiles.find(x=>x.id===id);return p?[p]:[]});
 function toggle(id:string){setChosen(old=>old.includes(id)?old.filter(x=>x!==id):old.length<2?[...old,id]:old)}
 return <section className="panel gl-published" data-testid="gl-published-library">
 <small className="eyebrow">ОЦЕНОЧНЫЕ СЦЕНАРИИ · НАУЧНЫЕ ДАННЫЕ</small><h2>Библиотека реологических профилей</h2>
 <p className="notice" data-testid="published-scope">Это опубликованные аппроксимации отдельных образцов, не характеристики выбранных смазок A/B. Марки и партии не раскрыты. Автоматического переноса в реометр, L2, рабочий отчёт или каталог нет.</p>
 <div className="gl-source"><b>Температура исследования: <span data-testid="published-temperature">25 °C</span></b><p data-testid="published-context">Температура вашего узла: {workingTemperature===null?'не задана':fmt(workingTemperature)+' °C'}. Сравнение ниже всегда при 25 °C; температурная зависимость неизвестна.</p></div>
 <h3>Выберите до двух образцов</h3><div className="gl-profile-choices">{publishedProfiles.map(p=><button type="button" className="gl-profile-choice" key={p.id} data-testid={'published-pick-'+p.id.slice(prefix.length)} aria-pressed={chosen.includes(p.id)} disabled={!chosen.includes(p.id)&&chosen.length===2} onClick={()=>toggle(p.id)}><b>{p.label}</b><small>NLGI {p.nlgi} · τ₀ {fmt(p.tau)} Па</small></button>)}</div>
 <p className="muted" data-testid="published-selected-count">Выбрано {chosen.length} из 2. Чтобы выбрать другой, снимите один из отмеченных образцов.</p>
 <div className="gl-practical-task"><h3>Скорость сдвига, с⁻¹</h3><p>Один режим для обоих образцов. Это не обороты вала; связи с оборотами конкретного подшипника здесь нет.</p><div className="actions">{[10,20,50,100].map(v=><button type="button" key={v} data-testid={'published-gamma-'+v} aria-pressed={v===gamma} onClick={()=>setGamma(v)}>{v}</button>)}</div><p>Выбранная точка: <b data-testid="published-gamma">{gamma} с⁻¹</b>. Показан ограниченный диапазон 10–100 с⁻¹ из режима испытаний. Это ограничение программы, а не доверительный интервал.</p></div>
 {profiles.length>0?<><div className="gl-pair">{profiles.map((p,i)=>{const point=publishedPoint(p.id,25,gamma);return point?<SampleResult key={p.id} profile={p} point={point} color={colors[i]}/>:null})}</div><div className="gl-published-plots"><CurvePlot profiles={profiles} gamma={gamma} quantity="stress_Pa" title="Напряжение сдвига" unit="Па"/><CurvePlot profiles={profiles} gamma={gamma} quantity="apparent_Pa_s" title="Кажущаяся вязкость" unit="Па·с"/></div></>:<p className="muted">Выберите хотя бы один профиль для расчёта кривой.</p>}
 <div className="gl-source" data-testid="published-source"><h3>Происхождение данных</h3><p>{publication.authors}. {publication.title}. Fluids 2019, 4(1), 6. {publication.locator}.</p><p><a href={publication.url} target="_blank" rel="noreferrer">DOI: {publication.doi}</a> · <a href={publication.license_url} target="_blank" rel="noreferrer">{publication.license}</a></p><p>Коэффициенты опубликованной модели Гершеля–Балкли: τ = τ₀ + Kγⁿ; μ = τ/γ. Испытания при 25 °C, шероховатые параллельные пластины, зазор 1 мм, выдержка 30 минут. Ступенчатые измерения дополнены длительными тестами ползучести и роста напряжения. Для кальциевого комплекса и полимочевины были сложности с достижением равновесия.</p><p>Погрешности конкретных коэффициентов и температурная зависимость не заданы. Плотность, β и параметры восстановления структуры не выводятся из этих данных. Нельзя оценивать производственную пригодность, давление запуска насоса или течение в подшипнике по этому экрану.</p></div>
 </section>
}
