// Read-only engineering readiness. Do not copy research profiles into commercial material A/B.
import {practicalScreen} from './engineering.mjs';
import {densityPoint} from './practical_screen.mjs';
import {publication,publishedProfiles} from './published_profiles.mjs';
import {temperatureSource,temperatureLevels,temperatureSamples} from './temperature_observations.mjs';
import {thermalSource,thermalSamples} from './thermal_profiles.mjs';
import {agingSource,agingSamples,agingDays} from './aging_observations.mjs';
import {recoveryStudy,recoveryObservations} from './rest_recovery.mjs';

const finite=v=>typeof v==='number'&&Number.isFinite(v);
const text=v=>typeof v==='string'&&v.trim().length>0;
const fmt=v=>finite(v)?v.toLocaleString('ru-RU',{maximumFractionDigits:4}):'—';
const row=(id,label,state,value,detail)=>({id,label,state,value,detail});
const numeric=(id,label,value,unit,detail,missing)=>row(id,label,finite(value)?'ready':'missing',finite(value)?fmt(value)+(unit?' '+unit:''):null,finite(value)?detail:missing);
const prop=(id,label,value,unit,source,detail)=>row(id,label,value==null||value===''?'missing':source?'known':'unverified',value==null||value===''?null:(typeof value==='number'?fmt(value):value)+(unit?' '+unit:''),detail);
const range=(lo,hi)=>lo==null&&hi==null?null:fmt(lo)+' … '+fmt(hi);

function commonMap(c){
 const n=c.node,o=c.operating;
 const v=practicalScreen({d:n.bore_mm,D:n.outer_mm,rpm:o.rpm,T:o.temperature_C,nu40:null,nu100:null,reference:'',tMin:null,tMax:null});
 return {
  properties:[
   prop('d','Посадочный диаметр d',n.bore_mm,'мм',text(n.reference),'Размер выбранного подшипника, не диаметр линии тел качения.'),
   prop('D','Наружный диаметр D',n.outer_mm,'мм',text(n.reference),'Габарит подшипника, не диаметр корпуса.'),
   prop('width','Ширина / высота '+(n.width_kind||'B/T/H'),n.width_mm,'мм',text(n.reference),'Точное определение размера зависит от методики.'),
   prop('rpm','Применённые обороты',o.rpm,'об/мин',true,'Из применённого режима лаборатории; 0 означает остановку.'),
   prop('temperature','Применённая температура',o.temperature_C,'°C',true,'Заданная температура узла, не расчёт нагрева и не обязательно температура смазки.'),
   prop('bearing-volume','Свободный объём подшипника',n.bearing_free_cm3,'см³',text(n.reference),'Только указанная геометрия; класс и точность объёма проверить в исходном расчёте.'),
   prop('housing-left','Свободный объём корпуса слева',n.housing_left_cm3,'см³',text(n.housing_reference),'Отдельная полость, не суммировать повторно с подшипником.'),
   prop('housing-right','Свободный объём корпуса справа',n.housing_right_cm3,'см³',text(n.housing_reference),'Отдельная полость, не суммировать повторно с подшипником.'),
   prop('load','Заданная нагрузка',o.load_kN,'кН',true,'Не нагрузка отдельного контакта; назначение нагрузки уточнить.'),
   prop('capacity','Заданная грузоподъёмность',o.capacity_kN,'кН',true,'Тип грузоподъёмности и источник проверить в расчёте.')
  ],
  tasks:[
   numeric('dm','Средний диаметр dₘ',v.dm_mm,'мм','Из d и D. Не зависит от марки смазки.','Нужны корректные d и D.'),
   numeric('speed','Скоростной параметр |n|·dₘ',v.speed_mm_rpm,'мм·об/мин','Из геометрии и применённых оборотов, не скорость поверхности.','Нужны d, D и применённые обороты.'),
   numeric('nu1','Опорная вязкость ν₁',v.nu1_mm2_s,'мм²/с','Оценка существующей модели, |n| = 1–100 000 об/мин. Независима от TDS.','Нужны d, D и |n| от 1 до 100 000 об/мин.'),
   row('tube-volume','Вместимость прямой круглой трубки','input',null,'Введите внутренний диаметр и длину в практических расчётах. Реология не требуется.'),
   row('wall','Напряжение на стенке трубки','input',null,'Нужны внутренний диаметр, длина и фактический перепад давления. Не прогноз расхода или давления пуска.'),
   row('delta-temperature','Разность температур',finite(o.temperature_C)?'input':'missing',null,finite(o.temperature_C)?'Введите измеренную температуру воздуха при том же режиме.':'Сначала примените температуру узла; затем введите температуру воздуха.'),
   row('working-norms','Доза, интервал, ресурс, автоподача','conditional',null,'Рабочий калькулятор остаётся независимым: готовность определяют входы и область каждой методики/OEM, не полнота физических свойств. Здесь не назначается норма.')
  ]
 };
}

function materialMap(c,m,catalog,side){
 const source=text(m.name)&&text(m.reference),ref=source?m.reference:'';
 const T=c.operating.temperature_C,pt=densityPoint(m,catalog);
 const v=practicalScreen({d:c.node.bore_mm,D:c.node.outer_mm,rpm:c.operating.rpm,T,nu40:m.nu40_mm2_s,nu100:m.nu100_mm2_s,reference:ref,tMin:m.t_min_C,tMax:m.t_max_C});
 const completeRange=finite(m.t_min_C)&&finite(m.t_max_C);
 const rhoDetail=pt?(pt.temperature_C==null?'Температура плотности неизвестна; только конверсия по указанному значению.':'При '+fmt(pt.temperature_C)+' °C; '+(pt.origin==='catalog_density'?'точное совпадение встроенной карточки и источника.':'температура из исходной карточки.')+' Не пересчитывается на рабочую T.'):'Нужна плотность точной марки с источником; не брать значение другого материала.';
 const nuDetail=v.nu_origin==='interpolated'?'Двухточечная оценка Walther, 40–100 °C; ν40 и ν100 > 2 мм²/с, ν100 ≤ ν40. Вязкость базового масла, не пластичной смазки.':v.nu_origin?'Точная паспортная точка при '+fmt(T)+' °C, не экстраполяция.':'Нужна применённая T и две допустимые точки ν40/ν100 либо одна точка ровно при 40 или 100 °C; источник обязателен.';
 const properties=[
  prop('oil','Базовое масло',m.base_oil,'',source,'Идентификация, не доказательство совместимости.'),
  prop('thickener','Загуститель',m.thickener,'',source,'Идентификация, не реологический профиль.'),
  prop('nlgi','Класс NLGI',m.nlgi,'',source,'Консистенция; нельзя получить τy, K, n или вязкость по NLGI.'),
  prop('nu40','Вязкость масла ν40',m.nu40_mm2_s,'мм²/с',source,'Паспортная точка при 40 °C.'),
  prop('nu100','Вязкость масла ν100',m.nu100_mm2_s,'мм²/с',source,'Паспортная точка при 100 °C.'),
  prop('density','Плотность ρ',m.density_kg_m3,'кг/м³',!!pt,rhoDetail),
  prop('temperature-range','Рабочий диапазон T',range(m.t_min_C,m.t_max_C),'°C',source,'Доступные пределы карточки; неполный диапазон не подтверждает пригодность. Не температура каплепадения.'),
  prop('penetration','Указанная пенетрация',m.penetration_01mm,'0,1 мм',source,'Значение карточки, не автоматически измерение партии. '+(m.penetration_standard||'Протокол/условия не указаны.')),
  prop('penetration-range','Паспортный диапазон пенетрации',range(m.penetration_min_01mm,m.penetration_max_01mm),'0,1 мм',source,'Пределы паспорта не заменяют измерения до/после. '+(m.penetration_standard||'Протокол/условия не указаны.'))
 ];
 const nuState=v.nu_mm2_s==null?'missing':v.outside_tds?'outside':'conditional';
 const kappaState=v.outside_tds?'outside':v.kappa==null?'missing':'conditional';
 return {side,name:m.name||'Смазка не задана',reference:ref,properties,tasks:[
  row('mass-volume','Пересчёт массы ↔ объёма',pt?'conditional':'missing',pt?fmt(pt.rho_kg_m3)+' кг/м³':null,rhoDetail+' Для результата введите массу или объём в практических расчётах.'),
  row('tube-mass','Масса полностью заполненной трубки',pt?'input':'missing',null,pt?'Нужны внутренний диаметр и длина; используется указанная плотность, не прогноз заполнения.':rhoDetail),
  row('nu','Вязкость базового масла при рабочей T',nuState,nuState==='conditional'?fmt(v.nu_mm2_s)+' мм²/с':null,nuState==='outside'?'Режим вне указанного паспортного диапазона; не считать применимой оценкой.':nuDetail),
  row('kappa','Отношение вязкостей κ',kappaState,kappaState==='conditional'?fmt(v.kappa):null,kappaState==='outside'?'Рабочая T выходит за указанный предел карточки.':v.kappa==null?'Нужны допустимые ν при T и опорная ν₁. Геометрические результаты не блокируются.':'Оценка базового масла, не допуск к эксплуатации.'+(completeRange?'':' Паспортные пределы температуры неполны.')),
  row('temperature-check','Сопоставление температуры с паспортом',v.outside_tds?'outside':finite(T)&&completeRange&&source?'conditional':'missing',v.outside_tds?'Вне указанного диапазона':finite(T)&&completeRange&&source?'В пределах указанных границ':null,v.outside_tds?'Сверить точную редакцию паспорта и температуру узла.':finite(T)&&completeRange&&source?'Это проверка только температурных границ, не пригодности.':'Нужны применённая T, оба предела и источник точной карточки.')
 ]};
}

// Only catalogue-independent observations here. No lookup of a profile by name,
// NLGI, alias, viscosity, thickener or matching temperature. No persistent links.
export const researchReadiness=Object.freeze([
 {id:'published',label:'Реологические профили HB',available:publishedProfiles.length+' опубликованных профилей при '+publication.temperature_C+' °C',scope:'Только образцы публикации, скорости сдвига 10–100 с⁻¹; для A/B нужны собственные кривые, температура и диапазон.',source:publication.doi},
 {id:'temperature-data',label:'Вязкость и температура',available:temperatureSamples.reduce((sum,s)=>sum+s.rows.length,0)+' наблюдений при '+temperatureLevels.join(', ')+' °C',scope:'Наблюдения отдельных образцов; опубликованные HB-параметры изолированы из-за расхождения с диапазонами. Для A/B — сопоставимая многотемпературная реометрия.',source:temperatureSource.doi},
 {id:'thermal-data',label:'Теплоёмкость и плотность образцов',available:thermalSamples.length+' записей при '+thermalSource.temperature_C+' °C',scope:'Теплоёмкость порции только для исследованных образцов. Не теплоёмкость всего узла и не свойства выбранной марки.',source:thermalSource.doi},
 {id:'rest-recovery',label:'Восстановление после остановки',available:recoveryObservations.length+' опубликованные точки при '+recoveryStudy.temperature_C+' °C и 3 условные кривые',scope:'3ITT и условная чувствительность без сдвига разделены. Доступны опубликованные итоги свежих/работавших образцов и отдельный анализ своего протокола 3ITT с диагностикой двух экспоненциальных моделей, проверкой на поздних точках и сопоставлением неизменных параметров с отдельно заявленным повторным опытом. Для A/B нужны подтверждённые временные ряды при известных T, истории сдвига и измерительных условиях.',source:recoveryStudy.doi},
 {id:'density-temperature',label:'Плотность при рабочей температуре / β',available:'Нет общего подтверждённого профиля A/B',scope:'Нужны ρref, Tref, измеренный β и температурный диапазон той же смазки; иначе только конверсия по указанной плотности.',source:'Исследовательский расчёт плотности; паспорт или измерения точного материала'},
 {id:'thermal-conductivity',label:'Теплопроводность и тепло узла',available:'Теплопроводность A/B не установлена этой картой',scope:'Отдельные расчёты неподвижного плоского слоя: постоянное k с подтверждённым диапазоном или свои температурные точки с явно принятой линейной интерполяцией; температуропроводность требует ρ и cp той же смазки при той же температуре. Для прогноза температуры узла нужны момент трения, внешнее тепло, суммарная теплоёмкость, теплоотдача и начальные/граничные условия.',source:'Исследовательский тепловой баланс; измерения/OEM'},
 {id:'penetration',label:'Механическая стабильность / пенетрация',available:'Паспортные данные показаны отдельно',scope:'Нужны измерения до/после одной пробы по сопоставимому протоколу, температуре и числу ходов. NLGI не является измерением.',source:'Пенетрометр, ISO 2137 / ASTM D217'},
 {id:'pipe',label:'Расход и давление пуска',available:'Геометрия трубки доступна отдельно',scope:'Нужны реология точной смазки при T и сдвиге, фактический перепад, геометрия; имеющаяся HB-модель — идеальная прямая труба.',source:'Исследовательский расчёт подачи'},
 {id:'ehl',label:'Толщина плёнки и λ',available:'Не выводятся из κ',scope:'Нужны параметры отдельного контакта, скорость вовлечения масла, давление–вязкость, упругость, кривизна, нагрузка и шероховатость; существующая корреляция для полностью заполненного контакта.',source:'Hamrock–Dowson / исследовательский EHL'},
 {id:'L2',label:'Поведение смазки L2',available:'Только исследовательский опыт',scope:'Два HB-набора при разных T для каждой смазки, ρ20, β, tRec, kBreak, остаточная доля, геометрия слоя и условия движения/подачи; не переносить из других образцов. Модель цилиндрического слоя, не весь подшипник.',source:'Существующий solver L2 / данные своего опыта'},
 {id:'aging',label:'Маслоотделение, термическое старение, окисление, совместимость',available:agingSamples.length*agingDays.length+' опубликованных строк выдержки при '+agingSource.oven_temperature_C+' °C; A/B не установлены',scope:'Теплофизика и старение → Термическое старение: наблюдения трёх составов и отдельные исходные характеристики базового масла/смазки, не прогноз ресурса. Для конкретного материала/смеси нужны сопоставимые испытания, условия эксплуатации и OEM. Не переносить лабораторные дни в периодичность.',source:agingSource.doi+' (таблицы 2–3; визуальная сверка страницы открыта), TDS/OEM'}
]);

export function readinessMap(context,second,catalog){
 return {common:commonMap(context),sides:[materialMap(context,context.material,catalog,'A'),...(second?[materialMap(context,second,catalog,'B')]:[])],research:researchReadiness,approved:false};
}
