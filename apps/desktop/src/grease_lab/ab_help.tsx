import {useEffect,useRef,useState} from 'react';
export type HelpTopic='route'|'node'|'rpm'|'temperature'|'B'|'tds'|'compat';
type Illustration={image:string;step:number;narrowOnly?:boolean};
const topics:Record<HelpTopic,{title:string;why:string;prepare:string;steps:string[];mistake:string;missing:string;images:Illustration[]}>={
 route:{title:'Рабочий маршрут A/B',why:'Проверить базовое масло A либо сравнить с возможной заменой B на одном узле. Это оценка, а не утверждение нормы.',prepare:'Точная комплектация, карточка смазки A, обороты вала и рабочая температура. Для сравнения — паспорт B.',steps:['Сверьте узел и источник, перенесённые из калькулятора.','Заполните общие обороты и температуру; нажмите «Применить режим».','Для одной смазки выберите «Проверить текущую смазку». Для замены — «Сравнить с заменой» и найдите точную B.','Прочитайте ν, ν₁, κ, свойства паспорта и открытые вопросы. При необходимости откройте инженерный отчёт.'],mistake:'Не считать одинаковый класс NLGI доказательством совместимости.',missing:'Паспортные данные остаются видны; неизвестный режим или вязкость оставьте незаданными.',images:[{image:'ab-node',step:1},{image:'ab-input',step:2},{image:'ab-mode',step:2},{image:'ab-A-only',step:3},{image:'ab-B',step:3},{image:'ab-result',step:4},{image:'ab-result-B',step:4,narrowOnly:true}]},
 node:{title:'Ваш узел из калькулятора',why:'Обе смазки относятся к одному выбранному подшипнику и корпусу.',prepare:'Проверьте точное обозначение, d/D/B и редакцию источника.',steps:['Откройте «Источники и привязка узла».','Сверьте обозначения и размеры с карточкой.','Если узел другой — явно вернитесь к исходному расчёту.'],mistake:'Не подставляйте габариты подшипника в свободную полость L2.',missing:'Ручные размеры не подтверждают точную каталожную модель.',images:[{image:'ab-node',step:1},{image:'ab-input',step:2}]},
 rpm:{title:'Где взять обороты вала',why:'Частота вращения нужна для оценки опорной вязкости и κ.',prepare:'Замер тахометром на этом валу или данные привода с учётом передачи.',steps:['Определите, какой вал относится к подшипнику.','Введите число в об/мин, например 900 (учебный формат), без единиц.','Нажмите «Применить режим». Происхождение числа отмечается автоматически; ручной ввод не считается замером.'],mistake:'Не копируйте обороты двигателя при наличии редуктора. Ноль — только осознанная остановка: κ при ней не определяется.',missing:'Оставьте поле пустым; паспортные свойства будут доступны без расчёта κ.',images:[{image:'ab-input',step:2},{image:'ab-mode',step:3},{image:'ab-A-only',step:3}]},
 temperature:{title:'Где взять рабочую температуру',why:'Оценка вязкости относится к рабочей температуре этого узла, а не к пределу применения смазки.',prepare:'Рабочий замер и понимание, где измерена температура; при оценке — обоснование для себя.',steps:['Определите, измерена ли температура внутри узла или на корпусе.','Введите число в °C, например 70 (учебный формат).','Нажмите «Применить режим». Отдельную справочную запись вводить не нужно; ручное число остаётся неподтверждённым.'],mistake:'Температура корпуса не равна автоматически температуре внутри подшипника. Не подставляйте температуру воздуха или паспортный предел.',missing:'Оставьте поле пустым. Не вводите 0 вместо отсутствующего замера.',images:[{image:'ab-input',step:2},{image:'ab-mode',step:3},{image:'ab-A-only',step:3}]},
 B:{title:'Как выбрать смазку B',why:'B — возможная замена, а не второй подшипник.',prepare:'Полное название марки, TDS и при необходимости редакция.',steps:['Введите точную марку в единственном поиске карточки B.','Сверьте наименование, источник и идентификатор карточки.','Выберите конкретную запись. Если её нет, добавьте новую ревизию по паспорту.','Сравните результаты на том же n/T; заключение по прежней B не переносится.'],mistake:'Не выбирайте похожее название или другую редакцию автоматически.',missing:'Добавьте данные из точного TDS; отсутствующие свойства оставьте пустыми.',images:[{image:'ab-B',step:1},{image:'ab-tds',step:3},{image:'ab-result',step:4},{image:'ab-result-B',step:4,narrowOnly:true}]},
 tds:{title:'Где искать вязкости в паспорте',why:'Для оценки κ требуются кинематические вязкости базового масла при 40 и 100 °C.',prepare:'TDS именно выбранной марки и редакции, единицы мм²/с (cSt).',steps:['Найдите раздел Base oil viscosity / кинематическая вязкость базового масла.','Сверьте ν40 и ν100 и их единицы.','Если нужна новая редакция B, откройте «Уточнить B по паспорту», заполните известные значения и сохраните её в общем каталоге.'],mistake:'Не используйте кажущуюся вязкость пластичной смазки вместо ν базового масла и не выводите ν100 из NLGI.',missing:'Запросите TDS/значение у поставщика. Расчёт κ останется недоступным, остальные свойства видны.',images:[{image:'ab-missing',step:2},{image:'ab-tds',step:3}]},
 compat:{title:'Что означает совместимость',why:'Паспортные свойства и κ не доказывают совместимость двух пластичных смазок.',prepare:'Документ OEM или изготовителя смазок либо протокол испытания смеси.',steps:['Сверьте требования оборудования.','Если есть документ, укажите статус и точную ссылку/номер протокола.','После смены B повторите проверку, не используйте прежнее заключение.'],mistake:'Совпадение загустителя, NLGI и базового масла не подтверждает совместимость.',missing:'Оставьте «Не определено». Не объявляйте замену разрешённой.',images:[{image:'ab-compat',step:2}]}
};
// Every image is a PNG data URI bundled by Vite (no extra HTTP route or CSP changes),
// derived from the exact accepted #183
// wheel in an isolated synthetic scenario. The working form has not changed.
const assets=import.meta.glob('./help_assets/*.png',{eager:true,query:'?inline',import:'default'}) as Record<string,string>;
const descriptions:Record<string,string>={
 'ab-node':'Узел 22220 EK и SNL 520-617, исходные размеры и кнопка проверки источников.',
 'ab-input':'Общий режим: 900 об/мин введены, температура ещё не задана. Режим не применён.',
 'ab-mode':'Применены общие 900 об/мин и 70 °C; видна отметка происхождения режима.',
 'ab-A-only':'Результат проверки одной смазки A без выбранной замены B.',
 'ab-B':'Поиск точного наименования B, карточка с источником и редакцией.',
 'ab-result':'Сравнение ν, ν₁ и κ при одном режиме. На узком экране сначала показана A, ниже B.',
 'ab-result-B':'Продолжение сравнения на узком экране: карточка B с результатом.',
 'ab-missing':'При отсутствии ν100 значение κ недоступно; видны паспорт и действия для уточнения.',
 'ab-tds':'Редактирование новой ревизии B: поле ν100 и паспортный источник.',
 'ab-compat':'Совместимость не подтверждена; можно указать документ или протокол испытания.'
};
function HelpFigure({item}:{item:Illustration}){
 const desktop=assets['./help_assets/'+item.image+'-1366.png'],mobile=assets['./help_assets/'+item.image+'-390.png'];
 if(!desktop||!mobile)return <p data-testid="gl-help-image-pending" role="status">Иллюстрация недоступна. Используйте текст соответствующего шага.</p>;
 const desc=descriptions[item.image];
 return <figure className={item.narrowOnly?'gl-help-narrow':''} data-testid="gl-help-figure" data-step={item.step} data-image={item.image}>
  <div className="gl-help-imageframe"><span className="gl-help-step" aria-hidden="true">{item.step}</span><picture><source media="(max-width:620px)" srcSet={mobile}/><img src={desktop} alt={'Шаг '+item.step+'. '+desc} /></picture></div>
  <figcaption><b>Шаг {item.step}.</b> {desc}<br/>Учебный режим и контрольные вводы; не производственная норма. Кадр прежнего интерфейса (CI 183); отдельное поле источника больше не требуется.</figcaption>
 </figure>
}
export function ABHelpDialog({topic,onClose}:{topic:HelpTopic;onClose:()=>void}){
 const ref=useRef<HTMLDialogElement>(null),heading=useRef<HTMLHeadingElement>(null);
 const [expanded,setExpanded]=useState(false);
 useEffect(()=>{const el=ref.current;if(el&&!el.open)el.showModal();heading.current?.focus({preventScroll:true});return()=>{if(el?.open)el.close()}},[]);
 const article=topics[topic];
 // Put the first actual input frame before the numbered steps; remaining
 // frames belong to the step they illustrate, not a disconnected gallery.
 const first=article.images[0];
 return <dialog ref={ref} className={'gl-help-dialog'+(expanded?' gl-help-expanded':'')} data-testid="gl-help" data-topic={topic} aria-labelledby="gl-help-title" onCancel={e=>{e.preventDefault();onClose()}}>
 <div className="gl-help-head"><span className="tag">Встроенная справка · A/B</span><div className="actions"><button type="button" className="gl-help-expand" data-testid="gl-help-expand" aria-pressed={expanded} onClick={()=>setExpanded(v=>!v)}>{expanded?'Свернуть изображения':'Увеличить изображения'}</button><button type="button" onClick={onClose} data-testid="gl-help-close">Закрыть справку</button></div></div>
 <h2 id="gl-help-title" ref={heading} tabIndex={-1}>{article.title}</h2><p>{article.why}</p>
 <h3>Что подготовить</h3><p>{article.prepare}</p>
 {first&&<HelpFigure item={first}/>}
 <h3>Порядок действий</h3><ol>{article.steps.map((s,i)=><li key={s}>{s}{article.images.slice(1).filter(image=>image.step===i+1).map(item=><HelpFigure key={item.image} item={item}/>)}</li>)}</ol>
 <h3>Типичная ошибка</h3><p>{article.mistake}</p><h3>Если данных нет</h3><p>{article.missing}</p>
 <p className="muted">Справка не отправляет введённые данные в сеть. Примеры чисел показывают формат, а не рекомендуемый рабочий режим.</p>
 </dialog>
}
