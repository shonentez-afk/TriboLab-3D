import type {Catalog} from '../types';
import type {StudyContext} from './study_core.mjs';
import {readinessMap} from './property_readiness.mjs';
import type {ReadinessRow,ReadinessState} from './property_readiness.mjs';
const status:Record<ReadinessState,string>={known:'Есть в карточке',unverified:'Нет источника',ready:'Можно рассчитать',conditional:'Оценка по условиям',missing:'Не хватает данных',outside:'Вне диапазона',input:'Нужен обычный ввод'};
function Rows({items,group}:{items:ReadinessRow[];group:string}){
 return <div className="gl-passport gl-readiness-rows"><dl>{items.map(r=><div key={r.id} data-testid={'gl-ready-'+group+'-'+r.id} data-state={r.state}><dt><b>{r.label}</b></dt><dd className="gl-ready-value"><span className="tag">{status[r.state]}</span>{r.value!==null&&<span className="gl-ready-number">{r.value}</span>}</dd><dd className="gl-ready-detail">{r.detail}</dd></div>)}</dl></div>;
}
export function PropertyReadinessPanel({context,second,catalog,onGo}:{context:StudyContext;second:StudyContext['material']|null;catalog?:Catalog|null;onGo:(tab:'selection'|'practical'|'other')=>void}){
 const map=readinessMap(context,second,catalog);
 return <section className="panel gl-practical" data-testid="gl-property-readiness">
  <div className="sectionhead"><div><small className="eyebrow">ИНЖЕНЕРНЫЙ РЕЖИМ</small><h2>Карта готовности свойств</h2></div></div>
  <p>Проверка данных выбранных смазок A/B и применённого режима. Каждая задача независима. Неизвестное свойство не заменяется данными другой марки или исследовательского образца. Карта не утверждает нормы.</p>
  <div className="actions"><button type="button" onClick={()=>onGo('selection')}>Подбор и сравнение</button><button type="button" onClick={()=>onGo('practical')}>Практические расчёты</button></div>
  <div className="gl-practical-task" data-testid="gl-ready-common"><h3>1. Что можно сделать независимо от смазки</h3><Rows group="common" items={map.common.tasks}/></div>
  <div className="gl-practical-task"><h3>2. Исходные данные узла и режима</h3><Rows group="node" items={map.common.properties}/><p className="muted">Подшипник: {context.node.reference||'источник не указан'}<br/>Корпус: {context.node.housing_reference||'источник не указан'}<br/>Режим: {context.source||'применённый режим лаборатории'} · {context.source_revision||'черновик'}.</p></div>
  <div><h3>3. Свойства и расчёты по каждой смазке</h3><p className="muted">Источник приведён для текущей карточки целиком. Типовые паспортные значения не являются измерениями партии.</p><div className={second?'gl-pair':'gl-ab-single'}>{map.sides.map(s=><article key={s.side} className="gl-sample" data-testid={'gl-ready-side-'+s.side}><h3>{s.side} · {s.name}</h3><h4>Доступные задачи</h4><Rows group={s.side} items={s.tasks}/><h4>Свойства карточки</h4><Rows group={s.side} items={s.properties}/><p className="muted">Указанный источник: {s.reference||'не указан; уточнить паспорт точной марки.'}</p></article>)}</div>{!second&&<p className="muted">Смазка B не выбрана. Это не ограничивает расчёты A.</p>}</div>
  <div className="gl-practical-task" data-testid="gl-ready-research"><h3>4. Исследовательские данные и недостающие свойства</h3><p>Это отдельная библиотека и инструменты; ни одна запись не переносится автоматически в A/B, L2, рабочий калькулятор или архивы.</p>{map.research.map(r=><div key={r.id} className="gl-source" data-testid={'gl-ready-research-'+r.id}><b>{r.label}</b><p>{r.available}</p><p>{r.scope}</p><small>Источник / где получить: {r.source}</small>{r.id==='thermal-conductivity'&&<div className="actions"><button type="button" data-testid="gl-conduction-open" onClick={()=>onGo('other')}>Теплопередача слоя · свои данные</button></div>}</div>)}<p className="muted">CFD не запускается. Открытые исследовательские вопросы не блокируют независимую инженерную арифметику.</p></div>
 </section>;
}
