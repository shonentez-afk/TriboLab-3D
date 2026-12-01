import {useState} from 'react';
import {MethodIllustration,routeNames} from './assembly';
import type {CalcInput,Method,Report} from './types';

export function NodeStand({input,report,snapshotView,methods,initialMethod,download,onNode,onCalc}:{input:CalcInput;report:Report|null;snapshotView:boolean;methods:Method[];initialMethod:string;download:(name:string,data:string,mime:string)=>void;onNode:()=>void;onCalc:()=>void}){
 const [chosen,setChosen]=useState(initialMethod);
 const context=report?.input??input;
 const ids=report?report.results.map(r=>r.method_id):context.methods.map(s=>s.id);
 const id=ids.includes(chosen)?chosen:'';
 const result=report?.results.find(r=>r.method_id===id);
 const method=methods.find(m=>m.id===id);
 const historicalWithoutAssembly=!!report&&!context.assembly;
 const b=context.bearing,g=context.grease,a=context.assembly;
 return <div data-testid="node-stand" className="node-stand-grid"><section className="panel node-stand-controls"><h2>3D текущего узла</h2><p className="notice">G1 — параметрическая иллюстрация, L1 — расчётные значения. Обороты задают только условное движение. Температура и свойства материала не моделируют течение смазки; CFD, давление, контакт и реология не рассчитаны.</p><div className="node-summary-grid"><div><small>Подшипник</small><b>{b.designation||'Не выбран'}</b><span>d / D / {b.width_kind}: {b.bore_mm??'—'} / {b.outer_mm??'—'} / {b.width_mm??'—'} мм</span></div><div><small>Корпус</small><b>{a?.designation||a?.family||'Нет карточки'}</b><span>Свободные полости: только введённые данные</span></div><div><small>Смазка</small><b>{g.name||'Не выбрана'}</b><span>ρ {g.density??'—'} г/см³</span></div><div><small>Режим</small><b>{context.rpm??'—'} об/мин</b><span>{context.temperature_c??'—'} °C</span></div></div><p className="muted">{report?'Используется неизменяемый результат расчёта.':'Используется черновик: численные результаты и заполнение не рассчитаны.'}</p>{report&&<p className="muted comparison-sha" data-testid="node-stand-sha">{report.sha256}</p>}<div className="actions"><button type="button" onClick={onNode}>{snapshotView?'Посмотреть исходный узел':'Редактировать исходный узел'}</button><button type="button" onClick={onCalc}>К расчёту</button></div><label className="field"><span>Метод на 3D-стенде</span><select aria-label="Метод на 3D-стенде" value={id} onChange={e=>setChosen(e.target.value)}><option value="">Общая схема узла</option>{ids.map(id=><option key={id} value={id}>{id} · {methods.find(m=>m.id===id)?.name??'историческая карточка'}</option>)}</select></label>{result&&<div className="scenario-result" data-testid="node-stand-result" data-status={result.status}><b>{result.method_id} · {result.status}</b><h3>{result.value==null?'—':result.value.toLocaleString('ru-RU',{maximumFractionDigits:4})} {result.value===null?'':result.unit}</h3><p>{result.kind} · {result.basis} · {result.source_location}</p><p>Маршрут по снимку: {routeNames[result.scene?.route??'unknown']??'Не определён'}</p><p className="muted">{result.notes.join(' · ')}</p></div>}</section>
 {historicalWithoutAssembly?<section className="panel"><p className="note">Исторический паспорт не содержит сборки. 3D современного узла не подставляется вместо него.</p></section>:<MethodIllustration key={(report?.sha256??'draft')+':'+id} method={method} input={context} result={result} diagnosticDownload={download}/>}
 </div>
}
