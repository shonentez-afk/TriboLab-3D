import {useState} from 'react';
import type {Catalog} from '../types';
import type {StudyContext} from './study_core.mjs';
import {densityPoint,optionalDecimal,quantities,lineScreen,temperatureDifference} from './practical_screen.mjs';
import type {DensityPoint} from './practical_screen.mjs';
type Material=StudyContext['material'];
const fmt=(n:number|null)=>n===null?'—':Math.abs(n)>0&&Math.abs(n)<.001?n.toExponential(3):n.toLocaleString('ru-RU',{maximumFractionDigits:4});
type Key='mass'|'volume'|'diameter'|'length'|'dp'|'ambient';
const fields:Record<Key,{label:string;lo:number;hi:number;hint:string}>={
 mass:{label:'Известная масса смазки, г',lo:0,hi:1e9,hint:'Доза из калькулятора, масса порции или показание весов.'},
 volume:{label:'Известный объём смазки, см³ (мл)',lo:0,hi:1e9,hint:'Например, объём мерной ёмкости. Не внешний объём корпуса.'},
 diameter:{label:'Внутренний диаметр трубки, мм',lo:.001,hi:1000,hint:'Из маркировки или чертежа трубки; не наружный диаметр.'},
 length:{label:'Длина участка трубки, м',lo:.001,hi:10000,hint:'Длина одного участка постоянного диаметра.'},
 dp:{label:'Измеренный перепад давления на участке, бар',lo:0,hi:10000,hint:'Не номинальное давление насоса. Если перепад неизвестен, оставьте пустым.'},
 ambient:{label:'Температура окружающей среды, °C',lo:-100,hi:300,hint:'Замер воздуха рядом с узлом при том же рабочем режиме.'}
};
function Value({id,label,value,unit}:{id:string;label:string;value:number|null;unit:string}){
 return <div className="gl-practical-value"><small>{label}</small><b data-testid={id} data-value={value===null?'':String(value)}>{fmt(value)}{value===null?'':' '+unit}</b></div>
}
function DensityCard({side,m,point,mass,volume,line}:{side:'A'|'B';m:Material;point:DensityPoint|null;mass:number|null;volume:number|null;line:number|null}){
 const result=quantities(point,mass,volume),lineMass=quantities(point,null,line).mass_g;
 return <article className="gl-sample" data-testid={'gl-practical-density-'+side}><h3>{side} · {m.name||'Смазка не задана'}</h3>
 {point?<><p><b data-testid={'gl-practical-rho-'+side}>{fmt(point.rho_kg_m3)} кг/м³</b> · <span data-testid={'gl-practical-rho-temperature-'+side}>{point.temperature_C===null?'Температура плотности неизвестна':fmt(point.temperature_C)+' °C'}</span></p><p className="muted">{point.origin==='catalog_density'?'Температура найдена по точному совпадению встроенной карточки и источника.':point.origin==='context_density'?'Температура из исходной карточки.':'Указанная плотность, без привязки к температуре.'} Не пересчитывается на рабочую температуру.</p></>:<p className="notice">Нет плотности с указанным источником. Пересчёт массы и объёма для этой смазки недоступен. Остальные задачи работают.</p>}
 <div className="gl-practical-kpis"><Value id={'gl-practical-volume-'+side} label="Объём по массе" value={result.volume_cm3} unit="см³"/><Value id={'gl-practical-mass-'+side} label="Масса по объёму" value={result.mass_g} unit="г"/><Value id={'gl-practical-line-mass-'+side} label="Масса полностью заполненной трубки по указанной плотности" value={lineMass} unit="г"/></div>
 {point&&<p className="muted">Источник: {point.reference}</p>}
 </article>
}
export function PracticalTools({context:c,second,catalog}:{context:StudyContext;second:Material|null;catalog?:Catalog|null}){
 const [raw,setRaw]=useState<Record<Key,string>>({mass:'',volume:'',diameter:'',length:'',dp:'',ambient:''});
 function read(k:Key){const f=fields[k];return optionalDecimal(raw[k],f.lo,f.hi)}
 function field(k:Key){const f=fields[k],p=read(k);return <label className="field" key={k}><span>{f.label}</span><input aria-label={f.label} data-testid={'gl-practical-input-'+k} inputMode="decimal" maxLength={60} value={raw[k]} aria-invalid={!!p.issue} onChange={e=>setRaw(o=>({...o,[k]:e.target.value}))}/><small>{p.issue?<span role="alert">{p.issue}</span>:f.hint}</small></label>}
 const a=densityPoint(c.material,catalog),b=densityPoint(second,catalog);
 const line=lineScreen(read('diameter').value,read('length').value,read('dp').value);
 const delta=temperatureDifference(c.operating.temperature_C,read('ambient').value);
 return <section className="panel gl-practical" data-testid="gl-practical-tools">
 <div className="sectionhead"><div><small className="eyebrow">ИНЖЕНЕРНЫЙ РЕЖИМ</small><h2>Практические задачи без лабораторных измерений</h2></div></div>
 <p>Используются карточки A/B и применённый режим сверху. Вводите только то, что известно. Каждый результат независим; пустое поле не равно нулю.</p>
 <div className="dev110-lab-workbench"><section className="dev110-lab-inputs"><h3>Исходные данные</h3><div className="gl-practical-task"><h3>1. Перевести массу смазки в объём и обратно</h3><div className="fields">{field('mass')}{field('volume')}</div><small>m = ρV. Это арифметика по указанной плотности, не фактическое заполнение подшипника при рабочей температуре.</small></div>
 <div className="gl-practical-task"><h3>2. Определить вместимость трубки и условия подачи</h3><div className="fields">{field('diameter')}{field('length')}{field('dp')}</div><div className="gl-practical-kpis"><Value id="gl-practical-line-volume" label="Геометрическая вместимость" value={line.volume_cm3} unit="см³"/><Value id="gl-practical-wall" label="Напряжение на стенке" value={line.wall_Pa} unit="Па"/></div><p>V = πd²L/4; τw = Δp·d/(4L) при установившемся течении в прямой круглой трубе. Вместимость не включает фитинги и воздух. Расход и давление пуска требуют реологии; здесь не вычисляются.</p></div>
 </section><section className="dev110-lab-outcomes" data-testid="dev110-outcome-practical"><h3>Пересчёт по плотности A/B</h3><div className="gl-pair"><DensityCard side="A" m={c.material} point={a} mass={read('mass').value} volume={read('volume').value} line={line.volume_cm3}/>{second&&<DensityCard side="B" m={second} point={b} mass={read('mass').value} volume={read('volume').value} line={line.volume_cm3}/>}</div>
 </section></div><div className="gl-practical-task"><h3>3. Оценить разницу температур</h3><p>Применённая температура узла: {fmt(c.operating.temperature_C)}{c.operating.temperature_C===null?'':' °C'}</p><div className="fields">{field('ambient')}</div><div className="gl-practical-kpis"><Value id="gl-practical-temperature-difference" label="Узел минус окружающий воздух" value={delta} unit="°C"/></div><p>Разность температур — наблюдение, не прогноз нагрева и не оценка причин неисправности.</p></div>
 <div className="gl-source"><h3>Что нельзя определить по одной марке смазки</h3><p>Реология: нужны измеренные кривые или опубликованный профиль конкретного образца. Пенетрация: нужны сопоставимые измерения. Прогноз тепла: нужны момент, теплоёмкость и теплоотдача. EHL: нужны параметры контакта. L2: нужны геометрия слоя и данные материала. Если их нет, используйте учебный пример для изучения принципа работы; исследовательские инструменты сохранены отдельно.</p><small>Результаты этой вкладки не добавляются в архив, отчёт L1, опыт L2 или рабочий калькулятор.</small></div>
 </section>
}
