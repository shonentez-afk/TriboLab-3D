import type {GuideSpec} from './method_guide';
import type {Param} from './types';
import {decimal} from './engineering_fields';
import {planningProgress} from './planning_progress.mjs';
export function PlanningProgress({spec,params}:{spec:GuideSpec;params:Record<string,Param>}){
 const result=planningProgress(spec,params);
 if(!result)return null;
 const available=result.rows.filter(x=>x.value!==null).length;
 return <section className="gl-source" data-testid="partial-planning" aria-label="Доступные результаты планирования">
  <h3>Доступные результаты · без лишних исходных данных</h3>
  <p data-testid="partial-planning-count">Рассчитано {available} из {result.rows.length}. Каждый показатель использует только свои исходные данные.</p>
  <div className="simple-derived">{result.rows.map(row=><div key={row.key} data-testid={'partial-card-'+row.key} data-state={row.value===null?'unavailable':'ready'}>
   <small>{row.label}</small>
   <b data-testid={'partial-value-'+row.key} data-value={row.value===null?'':String(row.value)}>{row.value===null?'—':typeof row.value==='boolean'?(row.value?'Да':'Нет'):decimal(row.value)+(row.unit?' '+row.unit:'')}</b>
   {row.value!==null?<small>{row.formula}</small>:<small>{row.issues.map(x=>x.label+' — '+x.reason).join('; ')}</small>}
  </div>)}</div>
  {spec.id==='PLAN-WORK'&&<small>Оценка при постоянной среднесуточной наработке; нулевое число полных циклов ППР не означает, что смазывание можно пропустить.</small>}
  {spec.id==='PLAN-STROKE'&&<small>Число ходов не является назначенной дозой. Для выбора округления необходим допустимый диапазон массы.</small>}
  <p className="muted">Условная арифметика из текущего ввода. Средняя подача не равна настройке насоса; данные не подтверждают применимость. Промежуточный экран не сохраняет паспорт и не добавляет результат в сравнение.</p>
 </section>
}
