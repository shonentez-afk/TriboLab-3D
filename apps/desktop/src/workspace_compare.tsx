import {useState} from 'react';
import type {CameraState} from './scene';
import type {SharedIllustrationView} from './assembly';
import {compatibleGroups,selectedGroups,resultRelation,inputDifferences} from './comparison_model';
import type {ComparisonRow} from './comparison_model';
import {MethodIllustration,routeNames} from './assembly';
import {kind,statuses,basisLabel} from './result_labels';
import type {Method,Report,Result} from './types';

export type ScenarioPair={A:Report|null;B:Report|null};
const fmt=(n:number|null)=>n==null?'—':n.toLocaleString('ru-RU',{maximumFractionDigits:5});
function resultExplanation(r:Result){
 const k=r.trace.find(step=>typeof step.k==='number')?.k;
 if(r.method_id==='Q-SKF-SIDE'&&r.basis==='open:side')
   return 'Доза для боковой подачи'+(typeof k==='number'?' · коэффициент '+fmt(k)+' г/мм²':'')+'. Не заменяет норму через кольцо.';
 if(r.method_id==='Q-SKF-RING'&&r.basis==='open:ring')
   return 'Доза для подачи через кольцо'+(typeof k==='number'?' · коэффициент '+fmt(k)+' г/мм²':'')+'. Не заменяет норму боковой подачи.';
 if(r.method_id==='T-SKF')return 'Базовый интервал с диаграммы SKF и собственные поправки температуры и условий.';
 if(r.method_id==='T-SNR')return 'Базовый интервал SNR и коэффициенты Te, Ta, Tt из его источника.';
 return 'Сопоставьте формулу, собственные параметры и область применения источника; одинаковая единица не означает одинаковый смысл.';
}
export function ComparisonChart({report,ids}:{report:Report;ids?:ReadonlySet<string>}){
 const groups=selectedGroups(report,ids);
 const omitted=report.comparisons.length-compatibleGroups(report).length;
 const visible=report.results.filter(r=>!ids||ids.has(r.method_id));
 const grouped=new Set(groups.flatMap(g=>g.rows.map(r=>r.method_id)));
 return <section className="comparison-charts" aria-label="Графики совместимых результатов">
  <h3>Графики совместимых результатов</h3>
  <p className="muted">Только группы, разрешённые ядром в данном паспорте (вид, основание, единица). Порядок методов не означает приоритет. Длина полосы показывает модуль значения; знаки и единицы указаны рядом.</p>
  {!groups.length&&<p className="note" data-testid="no-comparison-groups">Нет группы совместимых числовых результатов для общего графика. Смотрите отдельные карточки.</p>}
  {omitted>0&&<p className="notice">Некорректная или неполная группа паспорта не отображается графиком. Проверьте исходный снимок.</p>}
  {groups.map(({group:g,index,rows})=>{const max=Math.max(0,...rows.map(r=>Math.abs(r.value!)));return <div key={index} className="compare-chart" data-testid="compatible-group" data-kind={g.kind} data-basis={g.basis} data-unit={g.unit}><b title={g.kind+' · '+g.basis}>{kind[g.kind]??g.kind} · {basisLabel(g.basis)} · {g.unit}</b><p className="muted">Диапазон в группе: {fmt(Math.min(...rows.map(r=>r.value!)))} – {fmt(Math.max(...rows.map(r=>r.value!)))} {g.unit}. Не рекомендация нормы.</p>{rows.map(r=><div className="compare-row" data-testid="compatible-row" data-method-id={r.method_id} key={r.method_id}><span>{r.method_id}</span><div className="compare-track"><div style={{width:((max?Math.abs(r.value!)/max:0)*100)+'%'}}/></div><b>{fmt(r.value)} {r.unit}</b></div>)}</div>})}
  {visible.some(r=>!grouped.has(r.method_id))&&<p className="muted">Вне общего графика: {visible.filter(r=>!grouped.has(r.method_id)).map(r=>r.method_id).join(', ')}. Одинаковая единица не разрешает объединение.</p>}
 </section>
}
const comparisonStates={pending:'Ожидает расчёта',current:'Актуальный ответ ядра',arithmetic:'Арифметика прежнего паспорта',stale:'Устарел',historical:'Исторический паспорт'};
export function ComparisonWorkspace({report,rows,pair,onCalc,onPair,onStand,onTeaching,onOpen,onRemove,onResultStand}:{report:Report|null;rows:ComparisonRow[];pair:ScenarioPair;onCalc:()=>void;onPair:()=>void;onStand:()=>void;onTeaching:()=>void;onOpen:(id:string)=>void;onRemove:(id:string)=>void;onResultStand:(id:string)=>void}){
 // Only the verified original report may authorize an aggregate graph. A
 // subset can be displayed, but results from different SHA are never fused.
 const charts=new Map<string,{report:Report;ids:Set<string>}>();
 for(const row of rows){
   if(!row.report||!row.result||(row.state!=='current'&&row.state!=='historical'))continue;
   let group=charts.get(row.report.sha256);
   if(!group){group={report:row.report,ids:new Set()};charts.set(row.report.sha256,group);}
   group.ids.add(row.id);
 }
 const chartGroups=[...charts.values()].filter(x=>selectedGroups(x.report,x.ids).length>0);
 return <section className="panel" data-testid="comparison-workspace"><div className="sectionhead"><h2>Сравнение выбранных методик</h2><span className="tag" data-testid="comparison-selected-count">Отмечено: {rows.length}</span></div>
 <p className="notice">Галочки не запускают расчёт и не меняют рабочий выбор. Устаревшие результаты и арифметика прежних условий не участвуют в числовых шкалах. Разные операции, объекты и пути подачи не усредняются.</p>
 <div className="actions"><button type="button" onClick={onCalc}>К расчёту и паспорту</button><button type="button" onClick={onPair}>К независимым сценариям A/B ({Number(!!pair.A)+Number(!!pair.B)}/2)</button><button type="button" onClick={onStand}>К 3D текущего узла</button><button type="button" onClick={onTeaching}>Учебный стенд подачи</button></div>
 {report&&<p className="muted comparison-sha">Открытый паспорт: <span data-testid="comparison-sha">{report.sha256}</span></p>}
 {!rows.length?<p className="note" data-testid="comparison-empty">Нет отмеченных методик. Откройте карточку или результат и поставьте галочку «Добавить в сравнение».</p>:<div className="tablewrap comparison-wrap"><table className="comparison-table" role="table" aria-label="Выбранные результаты методик"><colgroup><col className="compare-col-method"/><col className="compare-col-value"/><col className="compare-col-status"/><col className="compare-col-basis"/><col className="compare-col-source"/></colgroup><thead role="rowgroup"><tr role="row"><th scope="col" role="columnheader">Метод</th><th scope="col" role="columnheader">Значение</th><th scope="col" role="columnheader">Актуальность / статус</th><th scope="col" role="columnheader">Вид / основание</th><th scope="col" role="columnheader">Конфигурация / источник</th></tr></thead><tbody role="rowgroup">
 {rows.map(row=>{const r=row.result,p=row.report;return <tr role="row" data-testid="comparison-result-row" data-method-id={row.id} data-state={row.state} key={row.id}>
 <td role="cell" data-column="method" data-column-label="Метод"><label className="confirm"><input type="checkbox" aria-label={'Добавить в сравнение '+row.id} checked onChange={()=>onRemove(row.id)}/><b>{row.id}</b></label><p>{row.method?.name??'Историческая карточка'}</p><button type="button" disabled={!row.method} onClick={()=>onOpen(row.id)}>К методике {row.id}</button>{r&&p&&(row.state==='current'||row.state==='historical')&&r.status==='conditional'&&r.value!==null&&<button type="button" onClick={()=>onResultStand(row.id)}>3D результата {row.id}</button>}</td>
 <td role="cell" data-column="value" data-column-label="Значение" data-testid="comparison-value"><span className="compare-amount">{r?fmt(r.value):'—'}</span> {r&&r.value!==null?<span className="compare-unit">{r.unit}</span>:''}</td>
 <td role="cell" data-column="status" data-column-label="Актуальность / статус"><b data-testid="comparison-state-label">{comparisonStates[row.state]}</b>{r&&<p title={r.status}>{statuses[r.status]??r.status}</p>}<p data-testid="comparison-reason">{row.reason}</p>{r&&r.status!=='conditional'&&<p>{r.notes.at(-1)}</p>}</td>
 <td role="cell" data-column="basis" data-column-label="Вид / основание"><span className="compare-kind" title={r?.kind??row.method?.kind}>{kind[r?.kind??row.method?.kind??'']??r?.kind??row.method?.kind??'—'}</span><br/><span title={r?.basis??row.method?.basis}>{basisLabel(r?.basis??row.method?.basis)}</span> · {r?.unit??row.method?.unit??'—'}</td>
 <td role="cell" data-column="source" data-column-label="Конфигурация / источник">{r?.source_location||row.method?.source_location||'Источник не подтверждён'}{r&&r.status==='conditional'&&(row.state==='current'||row.state==='historical')&&<div className="comparison-explanation" data-testid="comparison-explanation"><p className="formula">{r.formula}</p><p>{resultExplanation(r)}</p></div>}{p&&<details><summary>{row.state==='stale'?'Исходные условия устаревшего снимка':'Исходные условия результата'}</summary><p>{p.input.bearing.designation} · {p.input.assembly?.designation||p.input.assembly?.family||'Без карточки корпуса'} · {p.input.grease.name} · {p.input.rpm??'—'} об/мин · {p.input.temperature_c??'—'} °C</p><p className="muted comparison-sha">SHA-256: {p.sha256}</p>{r&&<><p>{r.formula} · {r.scene?.route?(routeNames[r.scene.route]??r.scene.route):'маршрут не указан'}</p><p className="muted">Коды паспорта: {r.kind} · {r.basis} · {r.status} · {r.unit}</p><p className="muted">{r.notes.join(' · ')}</p><pre>{JSON.stringify(p.input.methods.find(x=>x.id===row.id)?.params??{},null,2)}</pre></>}</details>}</td>
 </tr>})}</tbody></table></div>}
 {chartGroups.map(x=><ComparisonChart key={x.report.sha256} report={x.report} ids={x.ids}/>)}
 {rows.length>0&&chartGroups.length===0&&<p className="note" data-testid="no-comparison-groups">Нет группы выбранных актуальных совместимых результатов из одного паспорта. Пересчитайте нужные методы вместе, если требуется общая шкала.</p>}
 {charts.size>1&&<p className="muted">Результаты из разных паспортов показаны раздельно. Для общей шкалы требуется один проверенный совместный расчёт.</p>}
 </section>
}

function cell(v:unknown){let s=typeof v==='string'?v:JSON.stringify(v??'');if(/^[\s]*[=+@-]/.test(s)&&typeof v!=='number')s="'"+s;return '"'+s.replace(/"/g,'""')+'"';}
export function reportCSV(r:Report){
 const header=['sha256','revision','bearing','assembly','method_id','kind','basis','unit','status','value','formula','source_location','source_url','review','notes','trace','input'];
 const rows=r.results.map(x=>[r.sha256,r.revision,r.input.bearing.designation,r.input.assembly?.designation??'',x.method_id,x.kind,x.basis,x.unit,x.status,x.value,x.formula,x.source_location,x.source_url,x.review,x.notes,x.trace,r.input]);
 return '\ufeff'+[header,...rows].map(row=>row.map(cell).join(';')).join('\r\n');
}
const formatInput=(v:unknown)=>v==null?'Не задано':typeof v==='boolean'?(v?'Да':'Нет'):typeof v==='object'?JSON.stringify(v,null,2):String(v);
const resultText={absent:'Выберите результаты в обоих паспортах.',not_numeric:'Хотя бы один результат не вычислен: числовое сравнение недоступно.',different_basis:'Разные вид, основание или единица: общая числовая шкала недопустима.',same_basis:'Одинаковый вид, основание и единица. Это разные снимки; сопоставьте исходные условия. Автоматический выбор нормы и усреднение не выполняются.'};
function ScenarioCard({slot,report,methods,chosen,onChoose,onClear,onRestore,onCopy,replaceAllowed,sharedView}:{slot:'A'|'B';report:Report|null;methods:Method[];chosen:string;onChoose:(id:string)=>void;onClear:()=>void;onRestore:(r:Report)=>void;onCopy:(r:Report)=>void;replaceAllowed:boolean;sharedView?:SharedIllustrationView}){
 const selected=report?.results.find(x=>x.method_id===chosen)??report?.results[0];
 const current=methods.find(x=>x.id===selected?.method_id);
 return <section className="panel scenario-card" data-scenario={slot}><h2>Сценарий {slot}</h2>{!report?<p className="note">В мультикалькуляторе выполните отдельный расчёт и зафиксируйте его как {slot}.</p>:<>
 <h3>{report.input.bearing.designation} · {report.input.assembly?.designation||report.input.assembly?.family||'Без карточки узла'}</h3>
 <p className="muted">{report.revision} · SHA-256 <span data-testid={'scenario-sha-'+slot} title={report.sha256}>{report.sha256.slice(0,16)}…</span> · {report.input.rpm??'—'} об/мин · {report.input.temperature_c??'—'} °C</p>
 <p>{report.input.grease.name} · {report.input.assembly?.reference||'Источник узла не указан'}</p>
 <label className="field"><span>Метод сценария {slot}</span><select aria-label={'Метод сценария '+slot} value={selected?.method_id??''} onChange={e=>onChoose(e.target.value)}>{report.results.map(x=><option key={x.method_id} value={x.method_id}>{x.method_id} · {x.status}</option>)}</select></label>
 {selected&&<><div className="scenario-result" data-testid={'scenario-result-'+slot} data-status={selected.status} data-kind={selected.kind} data-basis={selected.basis}><b>{selected.method_id}</b><h3>{fmt(selected.value)} {selected.value===null?'':selected.unit}</h3><p><span data-testid="scenario-result-status">{statuses[selected.status]??selected.status}</span> · {kind[selected.kind]??selected.kind} · {basisLabel(selected.basis)}</p><p>{selected.formula} · {selected.source_location}</p><p className="muted">{selected.notes.join(' · ')}</p></div>
 {report.input.assembly&&<MethodIllustration key={report.sha256+selected.method_id} method={current} input={report.input} result={selected} sharedView={sharedView}/>}
 {!report.input.assembly&&<p className="note">Исторический паспорт без сборки: не подменяем его современной геометрией.</p>}</>}
 <details><summary>Исходные данные и весь набор результатов</summary><pre>{JSON.stringify(report.input,null,2)}</pre><div className="tablewrap"><table><thead><tr><th>Метод</th><th>Статус</th><th>Значение</th></tr></thead><tbody>{report.results.map(r=><tr key={r.method_id}><td>{r.method_id}</td><td>{r.status}</td><td>{fmt(r.value)} {r.value==null?'':r.unit}</td></tr>)}</tbody></table></div></details>
 <div className="actions"><button type="button" disabled={!replaceAllowed} onClick={()=>onRestore(report)}>Открыть паспорт {slot}</button><button type="button" disabled={!replaceAllowed} onClick={()=>onCopy(report)}>Копировать {slot} в черновик</button><button type="button" onClick={onClear}>Очистить {slot}</button></div>
 </>}</section>
}
export function ScenarioPanel({pair,methods,hasDraft,onClear,onRestore,onCopy,onImport,onExport,onCalc}:{pair:ScenarioPair;methods:Method[];hasDraft:boolean;onClear:(slot:'A'|'B')=>void;onRestore:(r:Report)=>void;onCopy:(r:Report)=>void;onImport:(file:File)=>void;onExport:()=>void;onCalc:()=>void}){
 const [chosenA,setChosenA]=useState(''),[chosenB,setChosenB]=useState('');
 const [replace,setReplace]=useState(false),[linked,setLinked]=useState(true),[camera,setCamera]=useState<CameraState>({yaw:.85,pitch:.42,zoom:4.7}),[cut,setCut]=useState(true),[outer,setOuter]=useState(true),[playing,setPlaying]=useState(false);
 const a=pair.A?.results.find(x=>x.method_id===chosenA)??pair.A?.results[0],b=pair.B?.results.find(x=>x.method_id===chosenB)??pair.B?.results[0];
 const relation=resultRelation(a,b),diff=pair.A&&pair.B?inputDifferences(pair.A.input,pair.B.input):[];
 const sharedView:SharedIllustrationView|undefined=linked?{camera,onCamera:setCamera,cut,outer,playing}:undefined;
 const replaceAllowed=!hasDraft||replace;
 function restore(r:Report){if(!replaceAllowed)return;setReplace(false);onRestore(r)}
 function copy(r:Report){if(!replaceAllowed)return;setReplace(false);onCopy(r)}
 return <><section className="panel"><h2>Два независимых паспорта</h2><p className="notice">A и B имеют собственные сборки, смазки, исходные данные и ревизии расчёта. Показанные значения нельзя усреднять. Даже совпадающие единицы не означают одинаковой операции. Сохраните отдельные паспорта в архиве или экспортируйте пару JSON.</p><div className="actions"><button type="button" onClick={onCalc}>К мультикалькулятору</button><button disabled={!pair.A||!pair.B} onClick={onExport}>Экспорт пары A/B JSON</button><label className="filebutton">Импорт пары A/B JSON<input aria-label="Импорт пары A/B JSON" type="file" accept=".json" onChange={e=>{const f=e.target.files?.[0];e.target.value='';if(f){setReplace(false);setPlaying(false);onImport(f)}}}/></label></div>
 {hasDraft&&<label className="confirm"><input type="checkbox" checked={replace} onChange={e=>setReplace(e.target.checked)}/>Подтверждаю замену открытого черновика или результата при открытии/копировании A/B (сохранённые паспорта и слоты A/B не изменяются).</label>}
 <p className="muted">Копирование создаёт отдельный черновик без результата; подтверждения методов и совместимости материала снимаются. Открытие паспорта сохраняет исторические результаты.</p>
 </section>
 {pair.A&&pair.B&&<section className="panel" data-testid="scenario-comparison"><h2>Сопоставление исходных условий</h2><p className="notice" data-testid="scenario-relation" data-relation={relation}>{resultText[relation]}</p><p className="muted">Совпадают {diff.filter(d=>d.equal).length} из {diff.length} групп входных данных; отличия приведены ниже. Это структурное сравнение снимков, не оценка физического равенства.</p><p className="muted">Ревизия A: {pair.A.revision} · B: {pair.B.revision}. {pair.A.sha256===pair.B.sha256?'Снимки идентичны.':'Разные SHA-256.'}</p><details><summary>Точные различия и совпадения исходных данных</summary><div className="tablewrap"><table className="scenario-input-table"><thead><tr><th>Группа</th><th>A</th><th>B</th><th>Совпадение</th></tr></thead><tbody>{diff.map(row=><tr key={row.key} data-testid="scenario-input-difference" data-key={row.key} data-equal={String(row.equal)}><td>{row.label}</td><td><pre>{formatInput(row.A)}</pre></td><td><pre>{formatInput(row.B)}</pre></td><td>{row.equal?'Совпадает':'Различается'}</td></tr>)}</tbody></table></div></details></section>}
 <section className="panel" data-testid="scenario-view-controls"><h2>Ракурс двух независимых схем G1</h2><label className="confirm"><input aria-label="Связать ракурсы A/B" type="checkbox" checked={linked} onChange={e=>{setLinked(e.target.checked);setPlaying(false)}}/>Связать ракурсы, разрез и условное вращение A/B</label>{linked&&<div className="actions"><button type="button" onClick={()=>setCut(!cut)}>{cut?'Убрать общий разрез':'Включить общий разрез'}</button><button type="button" onClick={()=>setOuter(!outer)}>{outer?'Скрыть оба наружных кольца':'Показать оба наружных кольца'}</button><button type="button" onClick={()=>setPlaying(!playing)}>{playing?'Пауза A/B':'Условное вращение A/B'}</button><button type="button" onClick={()=>setCamera({yaw:.85,pitch:.42,zoom:4.7})}>Сброс общего ракурса</button></div>}<p className="muted">Связь управляет только отображением. Разные размеры, полости и результаты не меняются; угол поворота не является кинематическим расчётом.</p></section>
 <div className="two scenario-pair"><ScenarioCard slot="A" report={pair.A} methods={methods} chosen={chosenA} onChoose={setChosenA} onClear={()=>{setReplace(false);onClear('A')}} onRestore={restore} onCopy={copy} replaceAllowed={replaceAllowed} sharedView={sharedView}/><ScenarioCard slot="B" report={pair.B} methods={methods} chosen={chosenB} onChoose={setChosenB} onClear={()=>{setReplace(false);onClear('B')}} onRestore={restore} onCopy={copy} replaceAllowed={replaceAllowed} sharedView={sharedView}/></div></>
}
