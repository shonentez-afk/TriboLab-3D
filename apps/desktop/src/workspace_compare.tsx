import {useState} from 'react';
import {MethodIllustration} from './assembly';
import type {Method,Report} from './types';

export type ScenarioPair={A:Report|null;B:Report|null};
const fmt=(n:number|null)=>n==null?'—':n.toLocaleString('ru-RU',{maximumFractionDigits:5});
export function ComparisonChart({report}:{report:Report}){
 return <section className="comparison-charts" aria-label="Графики совместимых результатов">
  <h3>Графики совместимых результатов</h3>
  <p className="muted">Только группы, разрешённые ядром в данном паспорте (вид, основание, единица). Нет общей средней или автоматического выбора нормы.</p>
  {!report.comparisons.length&&<p className="note">Нет группы совместимых числовых результатов для общего графика. Смотрите отдельные карточки.</p>}
  {report.comparisons.map((g,i)=>{const rows=report.results.filter(r=>g.methods.includes(r.method_id)&&r.kind===g.kind&&r.basis===g.basis&&r.unit===g.unit&&r.value!=null&&Number.isFinite(r.value));const max=Math.max(0,...rows.map(r=>Math.abs(r.value!)));return <div key={i} className="compare-chart"><b>{g.kind} · {g.basis} · {g.unit}</b>{rows.map(r=><div className="compare-row" key={r.method_id}><span>{r.method_id}</span><div className="compare-track"><div style={{width:((max?Math.abs(r.value!)/max:0)*100)+'%'}}/></div><b>{fmt(r.value)} {r.unit}</b></div>)}</div>})}
 </section>
}
function cell(v:unknown){let s=typeof v==='string'?v:JSON.stringify(v??'');if(/^[\s]*[=+@-]/.test(s)&&typeof v!=='number')s="'"+s;return '"'+s.replace(/"/g,'""')+'"';}
export function reportCSV(r:Report){
 const header=['sha256','revision','bearing','assembly','method_id','kind','basis','unit','status','value','formula','source_location','source_url','review','notes','trace','input'];
 const rows=r.results.map(x=>[r.sha256,r.revision,r.input.bearing.designation,r.input.assembly?.designation??'',x.method_id,x.kind,x.basis,x.unit,x.status,x.value,x.formula,x.source_location,x.source_url,x.review,x.notes,x.trace,r.input]);
 return '\ufeff'+[header,...rows].map(row=>row.map(cell).join(';')).join('\r\n');
}
function ScenarioCard({slot,report,methods,onClear,onRestore}:{slot:'A'|'B';report:Report|null;methods:Method[];onClear:()=>void;onRestore:(r:Report)=>void}){
 const [chosen,setChosen]=useState('');
 const selected=report?.results.find(x=>x.method_id===chosen)??report?.results[0];
 const current=methods.find(x=>x.id===selected?.method_id);
 // Archived numbers are never calculated from the live method list. The current
 // renderer is explicitly a G1 illustration; stored scene metadata takes priority.
 return <section className="panel scenario-card" data-scenario={slot}><h2>Сценарий {slot}</h2>{!report?<p className="note">В мультикалькуляторе выполните отдельный расчёт и зафиксируйте его как {slot}.</p>:<>
 <h3>{report.input.bearing.designation} · {report.input.assembly?.designation||report.input.assembly?.family||'Без карточки узла'}</h3>
 <p className="muted">{report.revision} · SHA-256 {report.sha256.slice(0,16)}… · {report.input.rpm??'—'} об/мин · {report.input.temperature_c??'—'} °C</p>
 <p>{report.input.grease.name} · {report.input.assembly?.reference||'Источник узла не указан'}</p>
 <label className="field"><span>Метод сценария {slot}</span><select aria-label={'Метод сценария '+slot} value={selected?.method_id??''} onChange={e=>setChosen(e.target.value)}>{report.results.map(x=><option key={x.method_id} value={x.method_id}>{x.method_id} · {x.status}</option>)}</select></label>
 {selected&&<><div className="scenario-result" data-testid={'scenario-result-'+slot}><b>{selected.method_id}</b><h3>{fmt(selected.value)} {selected.value===null?'':selected.unit}</h3><p>{selected.status} · {selected.kind} · {selected.basis}</p><p>{selected.formula} · {selected.source_location}</p><p className="muted">{selected.notes.join(' · ')}</p></div>
 {report.input.assembly&&<MethodIllustration key={report.sha256+selected.method_id} method={current} input={report.input} result={selected}/>}
 {!report.input.assembly&&<p className="note">Исторический паспорт без сборки: не подменяем его современной геометрией.</p>}</>}
 <details><summary>Исходные данные и весь набор результатов</summary><pre>{JSON.stringify(report.input,null,2)}</pre><div className="tablewrap"><table><thead><tr><th>Метод</th><th>Статус</th><th>Значение</th></tr></thead><tbody>{report.results.map(r=><tr key={r.method_id}><td>{r.method_id}</td><td>{r.status}</td><td>{fmt(r.value)} {r.value==null?'':r.unit}</td></tr>)}</tbody></table></div></details>
 <div className="actions"><button onClick={()=>onRestore(report)}>Открыть паспорт {slot}</button><button onClick={onClear}>Очистить {slot}</button></div>
 </>}</section>
}
export function ScenarioPanel({pair,methods,onClear,onRestore,onImport,onExport}:{pair:ScenarioPair;methods:Method[];onClear:(slot:'A'|'B')=>void;onRestore:(r:Report)=>void;onImport:(file:File)=>void;onExport:()=>void}){
 return <><section className="panel"><h2>Два независимых паспорта</h2><p className="notice">A и B имеют собственные сборки, смазки, исходные данные и ревизии расчёта. Показанные значения нельзя усреднять. Даже совпадающие единицы не означают одинаковой операции. Сохраните отдельные паспорта в архиве или экспортируйте пару JSON.</p><div className="actions"><button disabled={!pair.A||!pair.B} onClick={onExport}>Экспорт пары A/B JSON</button><label className="filebutton">Импорт пары A/B JSON<input aria-label="Импорт пары A/B JSON" type="file" accept=".json" onChange={e=>{const f=e.target.files?.[0];e.target.value='';if(f)onImport(f)}}/></label></div></section><div className="two scenario-pair"><ScenarioCard slot="A" report={pair.A} methods={methods} onClear={()=>onClear('A')} onRestore={onRestore}/><ScenarioCard slot="B" report={pair.B} methods={methods} onClear={()=>onClear('B')} onRestore={onRestore}/></div></>
}
