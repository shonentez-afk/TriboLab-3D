import {QuickSection,QuickFlatContext} from './quick_sections';
import {fillModeRequired,generalFill,shownFillFields,zoneMode} from './fill_scope';
import {useContext} from 'react';
import {SourceChartGuide} from './source_chart_guide';
import {useEffect,useState} from 'react';
import {rpc} from './api';
import {nkeLabel} from './focused_method';
import type {FieldSpec,Method,MethodScope,Param} from './types';
import {reviewLabels} from './method_library_facets';
import {Sensitivity} from './sensitivity';
import {engineeringUnit,engineeringRange,decimal,SNR_REFERENCE} from './engineering_fields';
type GuideField=FieldSpec&{optional?:boolean;when?:'hot';option_labels?:Record<string,string>};
type TeachingExample={shared:Record<string,Param>;params:Record<string,Param>;value:number;unit:string;kind:string;basis:string;scope:'synthetic_teaching_only';production_approved:false};
export type GuideSpec={id:string;enabled:boolean;scope_info?:MethodScope;shared:GuideField[];local:GuideField[];conditions:string[];nke_rows:Record<string,[number,number]>;example?:TeachingExample};
const fmt=decimal;
const unit=(u?:string)=>u==='1'?'безразмерный':engineeringUnit(u);
const meanings:Record<string,string>={
 bore_mm:'Каталог точного подшипника или измерение отверстия. Для UK с втулкой это не диаметр вала.',
 outer_mm:'Каталог подшипника или измерение наружного диаметра. Не габарит корпуса.',
 width_mm:'Каталожная ширина, соответствующая обозначению формулы: B, T или H. Не ширина корпуса.',
 family:'Маркировка и конструкция подшипника; сверить точное исполнение.',
 rpm:'Фактические обороты вала / вращающегося кольца по режиму машины; не предельные обороты.',
 temperature_c:'Рабочая температура в месте, указанном методикой; не комнатная температура.',
 density:'Паспорт (TDS) точной смазки при относящейся к расчёту температуре. Не заменять произвольным числом.',
 base_oil:'Тип базового масла в паспорте смазки.',
 mass_kg:'Масса точного подшипника, не корпуса, втулки или всего узла. Каталог / взвешивание.',
 capacity:'Свободная полость указанного объекта; измерение, проверенная геометрия или допустимая оценка. Не внешний объём.',
 bearing_volume:'Отдельная свободная полость подшипника. Измерение, проверенная геометрия или допустимая оценка SKF/NTN.',
 housing_volume:'Внутреннее пространство корпуса вне подшипника и деталей. Не масса OEM-заправки.',
 additional_mass:'Масса отдельно учитываемых полостей, исключённых из остальных слагаемых.',
 fraction:'Доля по применимой методике; смотрите единицу и допустимый диапазон этого поля. Не произвольный процент.',
 bearing_fraction:'Доля свободного объёма самого подшипника, выбранная по методике.',
 housing_fraction:'Доля свободной полости корпуса по условиям источника.',
 nmax:'Предельная частота точного исполнения и режима смазки по каталогу; не рабочие обороты.',
 n_limit:'Допустимая скорость конкретного подшипника по оригиналу.',
 inner_width:'Ширина именно внутреннего кольца по чертежу точного исполнения.',
 series:'Точная серия по таблице NKE 9.5; коэффициенты a и b берутся из одной строки.',
 k_space:'Коэффициент строки NTN 11.4 для точного типа и конструкции; не из другой серии.',
 interval:'Подтверждённый интервал работы в моточасах из метода или руководства.',
 life:'Подтверждённый ресурс именно смазки / узла по смыслу поля; не подменять усталостным L10.',
 dose:'Уже рассчитанная и обоснованная порция на указанную точку; сверить граммы и см³.',
 initial_mass:'Первоначальная подтверждённая масса заправки точного исполнения.',
 value:'Точное значение оригинального руководства для выбранной операции и узла; не среднее по аналогам.',
 before:'Взвешивание пустой или исходной тары перед калибровкой шприца.',
 after:'Взвешивание той же тары после серии полных ходов.',
 strokes:'Фактическое число полных ходов при калибровке.',
 stroke:'Калибровка фактического шприца: масса выданной смазки / полные ходы.',
 cartridge:'Полезная масса смазки в картридже, по паспорту дозатора.',
 hours_day:'Фактическое количество часов работы или подачи в сутки согласно смыслу поля.',
 annual_hours:'Годовая наработка данного оборудования.',
 operating_hours:'Фактическая или плановая годовая наработка.',
 supports:'Число одинаковых опор; разные опоры считать раздельно.',
 ppr_days:'Календарный цикл ППР по производственному графику.',
 done:'Фактическое число ранее выполненных пополнений.',
 limit:'Подтверждённая граница из применимого руководства, не универсальная кратность.',
 fr:'Расчётная радиальная нагрузка на подшипник из схемы сил.',
 fa:'Расчётная осевая нагрузка на подшипник из схемы сил.',
 p:'Эквивалентная динамическая нагрузка по применимой формуле.',
 load_ratio:'Отношение нагрузки к грузоподъёмности по определению источника.',
 c0_p:'Статическая грузоподъёмность C₀ / нагрузка P по точному каталогу и расчёту нагрузки.',
 c_p:'Динамическая грузоподъёмность C / нагрузка P по точному каталогу и расчёту нагрузки.',
 base_interval:'Считать значение с оригинальной диаграммы точной редакции, в указанной единице и диапазоне. График пока не заменён выдуманной кривой.',
 fb:'Базовое значение Fb с применимой оригинальной диаграммы SNR.',
 f10:'Значение F10 для конкретной смазки по испытаниям или подтверждённой кривой.',
 gpf:'GPF именно заводской смазки из каталога, не из NLGI.',
 l10:'Подтверждённый L10 смазки согласно источнику, не усталостный ресурс подшипника.',
 housing_temp:'Измерить температуру корпуса в рабочем установившемся режиме.',
 peak_vibration:'Измерить пиковую виброскорость в требуемых единицах; RMS не подставлять.',
 mass_rate:'Средняя массовая подача из подтверждённой дозы и интервала.',
 share:'Доля времени первого режима, из журнала наработки.',
 t1:'Обоснованный интервал для первого режима.',t2:'Обоснованный интервал для второго режима.',
 tolerance:'Допустимое отклонение массы по процедуре предприятия.',
 reading_ref:'Указать точный документ, редакцию, страницу, строку или график.',
};
function origin(f:GuideField,m:Method){
 if(f.key==='c')return f.label.includes('грузоподъём')?'Динамическая грузоподъёмность C из каталога точного исполнения.':'Коэффициент c с диаграммы дозы этой редакции SNR.';
 if(f.key==='volume'){
  const zone=m.id==='Q-SEAL-FILL'?'уплотнения':m.id==='Q-KOYO-INSERT-FACTORY'?'вставки':'подшипника';
  return 'Свободный объём '+zone+'; подтверждённые размеры/измерение, не габаритная оболочка и не количество смазки.';
 }
 if(meanings[f.key])return meanings[f.key];
 if(/^a[1-4]$/.test(f.key))return 'Доля времени соответствующего режима; сумма долей по условиям метода.';
 if(/^t[1-4]$/.test(f.key))return 'Обоснованный интервал для этого режима.';
 if(f.type==='choice')return 'Выбрать точную категорию по условиям и таблице источника; не интерполировать дискретные варианты.';
 if(f.type==='number'&&f.min===f.max)return 'Фиксированное значение карточки из указанной методики.';
 if(/коэфф|поправ|по таблиц|с график|диаграм|множител/i.test(f.label)||/^(f[1-6]|f_|c[1-8]|k|kn|kb|k[fptrus]|a|bf|te|ta|tt|x|y)/.test(f.key))return 'Значение именно из таблицы, графика или условия указанной редакции; не переносить из другой методики.';
 return 'Проверить определение поля и допустимые условия в указанном первоисточнике. Отдельная расшифровка пока не проверена.';
}
function valueLabel(f:GuideField,v:Param,s:GuideSpec){
 if(v==null)return 'Не задано';
 if(typeof v==='number')return fmt(v)+(unit(f.unit)?' '+unit(f.unit):'');
 if(s.nke_rows[v])return nkeLabel(v);
 return f.option_labels?.[v]??v;
}
export function MethodGuide({method:m,spec:s,selectedNke,onSelectNke,disabled=false,activeFillParams}:{method:Method;spec?:GuideSpec;selectedNke?:string;onSelectNke?:(v:string)=>void;disabled?:boolean;activeFillParams?:Record<string,Param>}){
 // Full source / teaching example remains independent from the current form.
 const fields=s?.enabled?[...s.shared,...s.local]:[];
 const activeFill=s?.enabled&&generalFill(m.id)&&activeFillParams!==undefined;
 const fillParams=activeFillParams??{};
 const tableFields=activeFill&&s?[...s.shared,...shownFillFields(m.id,s.local,fillParams)]:fields;
 const mode=generalFill(m.id)?activeFill?(zoneMode(m.id,fillParams)?'zones':'aggregate'):'all':undefined;
 const requirement=(f:GuideField)=>{
  if(generalFill(m.id)){
   if(f.key==='fill_mode')return ' (выбор режима, по умолчанию суммарно)';
   if(fillModeRequired(m.id,f.key,{fill_mode:'aggregate'}))return activeFill?'':' (требуется в суммарном режиме)';
   if(fillModeRequired(m.id,f.key,{fill_mode:'zones'}))return activeFill?'':' (требуется в режиме по зонам)';
  }
  return f.optional?' (необязательно)':'';
 };
 const e=s?.example,flat=useContext(QuickFlatContext);
 return <div className="method-guide" data-testid="method-guide">
  {flat&&<SourceChartGuide methodId={m.id}/>}
  {s?.scope_info&&<p><b>Объект:</b> {s.scope_info.label}. {s.scope_info.description}</p>}
  <p><b>Что означает результат:</b> {m.notes}</p><p><b>Статус источника:</b> {reviewLabels[m.review]??m.review}. {m.source_location||'Нет закреплённого оригинала; требуется источник точного узла.'}</p>
  {m.source_evidence&&<QuickSection title={<>Что проверено в оригинале</>}><p>{m.source_evidence.edition} · {m.source_evidence.locator}</p><p>{m.source_evidence.finding}</p><p><b>Осталось проверить:</b> {m.source_evidence.remaining}</p></QuickSection>}
  {!s?<p className="muted">Расчётная карточка ещё не получена от ядра.</p>:!s.enabled?<p className="notice">Расчёт заблокирован по источнику. Учебный численный результат и график не формируются.</p>:<>
  <h4>Какие значения нужны и откуда их брать</h4>
  {activeFill&&<p data-testid="dev99-guide-mode"><b>Текущий режим:</b> {mode==='zones'?'Раздельные зоны':'Суммарные полости'}. Показаны поля этого режима; значения из другого режима не требуются.</p>}
  {mode==='all'&&<p>Поля суммарного и раздельного режимов взаимоисключающие. Заполняются поля выбранного режима.</p>}
  {tableFields.length?<div className="tablewrap quick-evidence-wrap"><table className="quick-evidence-table" data-testid="guide-fields" data-fill-mode={mode} role="table" aria-label="Необходимые величины и источники"><thead role="rowgroup"><tr role="row"><th scope="col" role="columnheader">Величина</th><th scope="col" role="columnheader">Ед. / область применения</th><th scope="col" role="columnheader">Источник данных</th></tr></thead><tbody role="rowgroup">{tableFields.map(f=><tr role="row" key={f.key} data-field={f.key} data-required={activeFill?String(!f.optional||fillModeRequired(m.id,f.key,fillParams)):undefined}><td role="rowheader">{f.label}{requirement(f)}{f.when==='hot'?' (только при T > 70 °C)':''}</td><td role="cell"><small className="quick-evidence-label" aria-hidden="true">Ед. / область применения</small>{unit(f.unit)||'—'}<small style={{display:'block'}}>{engineeringRange(m.id,f)}</small></td><td role="cell"><small className="quick-evidence-label" aria-hidden="true">Источник данных</small>{origin(f,m)}</td></tr>)}</tbody></table></div>:<p>В этой карточке нет вводимых чисел.</p>}
  {['Q-SNR','T-SNR','PLAN-SNR-PAIR'].includes(m.id)&&<div className="notice" data-testid="snr-source-range"><b>SNR: оригинальные области графиков</b><p>Базовый интервал: 100–100 000 ч; отношение рабочих к предельным оборотам 0,05–1. График дозы: 10–10 000 ч и c = 0,001–0,005 г/мм². Коэффициент считывается с кривой для конкретного интервала, а не выбирается по диаметру.</p><p>Контрольный пример 22212 EA: D = 110 мм, B = 28 мм, Fc = 276 ч, c = 0,0028; G = 8,624 г (около 9 г в каталоге). Не переносить на текущий узел. В тексте примера есть опечатка 0,028; подстановка использует 0,0028.</p><p>Industry General Catalogue, стр. 129–130: <a href={SNR_REFERENCE} target="_blank" rel="noreferrer">открыть источник</a>. Текст и описание графика сверены; снимок страницы недоступен. Кривая не оцифрована.</p></div>}
  {s.conditions.length>0&&<><h4>Обязательные условия реального применения</h4><ul>{s.conditions.map(c=><li key={c}>{c}</li>)}</ul></>}
  {Object.keys(s.nke_rows).length>0&&<QuickSection title={<>Таблица коэффициентов NKE (табл. 9.5)</>}><div className="tablewrap"><table><thead><tr><th>Тип и серия</th><th>a</th><th>b</th>{onSelectNke&&<th>Выбор</th>}</tr></thead><tbody>{Object.entries(s.nke_rows).map(([k,[a,b]])=><tr key={k} className={selectedNke===k?'selected-nke':''} data-testid="quick-nke-row" data-row={k} data-selected={String(selectedNke===k)}><td>{nkeLabel(k)}</td><td>{fmt(a)}</td><td>{fmt(b)}</td>{onSelectNke&&<td><button type="button" disabled={disabled} onClick={()=>onSelectNke(k)}>{selectedNke===k?'Выбрана':'Выбрать строку'}</button></td>}</tr>)}</tbody></table></div><p className="muted">Строки существующего ядра; визуальная сверка оригинальной страницы ещё требуется. Не интерполировать.</p></QuickSection>}
  {e&&e.scope==='synthetic_teaching_only'&&e.production_approved===false&&<QuickSection data-testid="guide-example" title={<>Учебный пример с расчётом</>}><p className="muted">Учебный пример, отдельный от выбранного узла. {generalFill(m.id)&&(zoneMode(m.id,e.params)?'Пример раздельных зон. ':'Пример суммарных полостей. ')}Числа из проверочного набора, включая ручные значения с графиков, не являются новой нормой OEM и не переносятся в рабочий расчёт. Изменяемые размеры в учебном графике условны, не каталожный ряд.</p><div className="reference-facts">{fields.filter(f=>Object.hasOwn(e.shared,f.key)||Object.hasOwn(e.params,f.key)).map(f=><div key={f.key}><small>{f.label}</small><b>{valueLabel(f,Object.hasOwn(e.shared,f.key)?e.shared[f.key]:e.params[f.key],s)}</b></div>)}</div><p className="simple-formula">{m.formula}</p><strong className="guide-example-result">{fmt(e.value)} {unit(e.unit)}</strong><Sensitivity teaching base={{id:m.id,shared:e.shared,params:e.params,value:e.value,unit:e.unit,basis:e.basis,kind:e.kind}} spec={s}/></QuickSection>}
  </>}
 </div>
}
export function LibraryMethodGuide({method}:{method:Method}){
 const [spec,setSpec]=useState<GuideSpec>(),[error,setError]=useState('');
 useEffect(()=>{let live=true;void rpc<GuideSpec[]>('method.quick.specs').then(xs=>{if(live)setSpec(xs.find(x=>x.id===method.id))}).catch(e=>{if(live)setError(String(e))});return()=>{live=false}},[method.id]);
 return <section><h3>Практическое руководство по методу</h3>{error&&<p className="notice">{error}</p>}<MethodGuide method={method} spec={spec}/></section>
}
