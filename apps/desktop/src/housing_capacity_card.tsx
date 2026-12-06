import {useState} from 'react';
import {decimal} from './engineering_fields';
import type {QuickCadChoice,QuickCadContext} from './cad_exact_identity';
import {housingCapacityEvidence,housingCapacityOrigin,housingCapacityForInput} from './housing_capacity_evidence';
export function HousingCapacityCard({choice,context,disabled,onApply,onInvalidate,applied}:{choice:QuickCadChoice|null;context:QuickCadContext;disabled:boolean;onApply?:(v:number,source:string)=>void;onInvalidate:()=>void;applied:boolean}){
 const estimate=housingCapacityEvidence(choice,context);
 const [confirmed,setConfirmed]=useState(false);
 const active=!!estimate&&!!choice;
 return <section className="bearing-capacity-card housing-capacity-card" data-testid="housing-capacity-card" data-capacity-cm3={estimate?.cm3??''} data-applied={String(applied)}>
 <h4>Свободное пространство корпуса (вне подшипника)</h4>
 {active&&estimate&&choice?<><div className="bearing-capacity-metric"><strong>≈ {decimal(estimate.cm3,0)} см³</strong><span>Оценка по нормам начальной заправки, не измерение</span></div>
 <p>{choice.housing} · {choice.bearing} · вал Ø{choice.shaft_mm} мм · {choice.adapter??'без втулки'} · {choice.seal}</p>
 <dl className="housing-capacity-inputs"><div><dt>Заполнение 20%</dt><dd>{estimate.mass20} г</dd></div><div><dt>Заполнение 40%</dt><dd>{estimate.mass40} г</dd></div><div><dt>Плотность каталога</dt><dd>{decimal(estimate.referenceDensity,2)} г/см³</dd></div></dl>
 <p className="simple-formula">Vh = ({estimate.mass40} − {estimate.mass20}) / (0,2 × {decimal(estimate.referenceDensity,2)}) ≈ {decimal(estimate.cm3,0)} см³</p>
 <p>Разность норм исключает неизменную составляющую заправки подшипника и стандартных уплотнений. Плотность 0,95 — справочная для этой таблицы, не плотность выбранной смазки. Нормы округлены; точная геометрическая ёмкость может отличаться. При подстановке оценка округляется до 1 см³, без ложной точности.</p>
 <p><a href={estimate.source} target="_blank" rel="noopener noreferrer">SKF 13186/1 EN (2015), стр. 78, табл. 11 ↗</a></p>
 {onApply&&<><label className="confirm"><input type="checkbox" aria-label="Подтверждаю условия оценки SKF корпуса" checked={confirmed||applied} disabled={disabled} onChange={e=>{setConfirmed(e.target.checked);if(!e.target.checked&&applied)onInvalidate()}}/>Открытый подшипник, стандартные четырёхкромочные уплотнения, точная комплектация и применимость оценки проверены; подшипник и уплотнения не будут учтены в объёме корпуса второй раз.</label>
 <button type="button" disabled={disabled||!(confirmed||applied)} onClick={()=>onApply(housingCapacityForInput(estimate),housingCapacityOrigin(choice,estimate))}>Подставить оценку объёма корпуса</button>{applied&&<small>Оценка подставлена в выбранную методику.</small>}</>}
 </>:<p>Для этого исполнения автоматическая оценка не подтверждена. Нужна точная внутренняя геометрия, измерение или каталог с нормами для совпадающего узла. Наружные размеры корпуса и неподтверждённые GLB не используются для расчёта ёмкости.</p>}
 <small>Вместимость не определяет фактическое заполнение. Отдельный объём подшипника и уплотнений из этой оценки не выводится.</small>
 </section>
}
