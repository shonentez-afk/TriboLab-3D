import {useState} from 'react';
import type {OEMHousing} from './types';
const labels:Record<string,string>={seat_diameter:'Диаметр посадки',seat_width:'Ширина посадки',center_height:'Высота оси',overall_length:'Длина',overall_width:'Ширина',overall_height:'Высота',bolt_centres:'Межосевое расстояние болтов',foot_height:'Высота основания',base_width:'Ширина основания',slot_width:'Ширина паза',slot_length:'Длина паза'};

export function OEMHousingReferences({rows,onDraft,readOnly=false}:{rows:OEMHousing[];onDraft:(r:OEMHousing)=>void;readOnly?:boolean}){
 const [query,setQuery]=useState('');
 const norm=(s:string)=>s.toLowerCase().replace(/\s+/g,'').replace(/[–—]/g,'-');
 const needle=norm(query);
 const visible=rows.filter(r=>norm(r.manufacturer+r.designation).includes(needle));
 return <section className="panel" data-testid="oem-housing-references"><div className="sectionhead"><h2>Справочник точных исполнений OEM · {rows.length}</h2><span className="tag">Не расчётная норма</span></div>
 <p className="notice">Данные производителя относятся к конкретному обозначению и источнику. Старые редакции показаны отдельно. Нельзя переносить массы между вариантами, определять свободный объём по габаритам или считать отверстие действующим маршрутом.</p>
 <label className="field"><span>Поиск точного исполнения</span><input aria-label="Поиск точного исполнения OEM" value={query} onChange={e=>setQuery(e.target.value)} placeholder="Например, SNL 532"/></label>
 <p className="muted">Найдено {visible.length} из {rows.length}</p>
 {!visible.length&&<p>Точное исполнение не найдено. Не подставляйте похожую модель без проверки производителя.</p>}
 {visible.map(r=><details key={r.manufacturer+' '+r.designation} className="note" data-testid={'oem-'+r.designation}><summary><b>{r.manufacturer} {r.designation}</b> · {r.fill?'первоначальная заправка 20% / 40%: '+r.fill.housing_fraction_20+' / '+r.fill.housing_fraction_40+' г':'только габариты; норма смазки не подтверждена'}</summary>
 <p>{r.source_locator} · проверка {r.checked} · {r.review==='manufacturer_pdf_page_reviewed'?'Страницы каталога сверены':'Текст карточки производителя'}</p>
 <div className="tablewrap"><table><thead><tr><th>Каталожный размер</th><th>мм</th></tr></thead><tbody>{Object.entries(r.dimensions_mm).map(([k,v])=><tr key={k}><td>{labels[k]||k}</td><td>{v}</td></tr>)}</tbody></table></div>
 <p>Резьба отверстий: {r.relube_thread??'неизвестна'}. В комплекте по каталогу: {r.included_fitting??'не подтверждено'}.</p>
 <p>{r.catalog_escape_hole?'Каталожное отверстие отвода: '+r.catalog_escape_hole.thread+', J_V='+r.catalog_escape_hole.J_V_mm+' мм, H_V='+r.catalog_escape_hole.H_V_mm+' мм. Состояние неизвестно.':'Данные об отверстии отвода в карточке не получены. Неизвестно, а не отсутствует.'}</p>
 {r.historical&&<p><b>Историческая справка (не эквивалентное исполнение):</b> {r.historical.designation} · {r.historical.housing_fraction_20} / {r.historical.housing_fraction_40} г · {r.historical.edition}, {r.historical.locator}.</p>}
 {!r.fill&&<p className="notice" data-testid="oem-fill-unknown">Норма первоначальной заправки неизвестна. Не ноль; требуется отдельный источник. Свободный объём и путь подачи не определены.</p>}
 <p>{r.applicability}</p><p className="muted" style={{overflowWrap:'anywhere'}}>Источник: {r.source_url}</p>{r.historical&&<p className="muted" style={{overflowWrap:'anywhere'}}>Исторический источник: {r.historical.source_url}</p>}{r.context&&<p className="muted" style={{overflowWrap:'anywhere'}}>Контекст: {r.context.edition}, {r.context.locator}; {r.context.description} {r.context.source_url}</p>}
 <button disabled={readOnly} onClick={()=>onDraft(r)}>Создать черновик узла {r.designation}</button>{readOnly&&<p className="muted">Сначала вернитесь к рабочему черновику или явно скопируйте открытый паспорт.</p>}<p className="muted">Будут перенесены только обозначение, тип корпуса и источник. Связь с подшипником, объёмы, смазка, маршруты и условия не подтверждаются автоматически.</p></details>)}</section>
}
