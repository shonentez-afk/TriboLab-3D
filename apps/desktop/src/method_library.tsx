import {useEffect,useRef,useState} from 'react';
import type {RefObject} from 'react';
import type {Method,Selection} from './types';
import {operations} from './workspace_ux';
import {emptyLibraryFilter,evidenceLabels,evidenceLevel,familyName,filterLibrary,methodFamilies,methodOperations,reviewLabels,sourceFamilies} from './method_library_facets';
import type {LibraryFilter} from './method_library_facets';
import {LibraryMethodGuide} from './method_guide';

type Props={methods:Method[];selections:Selection[];kinds:Record<string,string>;needs:Record<string,string>;snapshotView:boolean;hasResult:boolean;onToggle:(m:Method)=>void;onOpenCalc:()=>void};
function SourceURL({url,label}:{url:string;label:string}){
  const ref=useRef<HTMLInputElement>(null),[message,setMessage]=useState('');
  async function copy(){
    try{
      if(!navigator.clipboard?.writeText)throw Error('clipboard unavailable');
      await navigator.clipboard.writeText(url);
      setMessage('Ссылка скопирована.');
    }catch{
      ref.current?.focus();ref.current?.select();
      setMessage('Ссылка выделена. Нажмите Ctrl+C.');
    }
  }
  return <div className="library-url"><label className="field"><span>{label}</span><input ref={ref} aria-label={label} value={url} readOnly onFocus={e=>e.currentTarget.select()}/></label><button type="button" onClick={()=>void copy()}>Копировать ссылку</button>{message&&<span className="muted" role="status">{message}</span>}</div>;
}
function Evidence({m}:{m:Method}){
  const e=m.source_evidence;
  return <section className="library-evidence" data-testid="library-evidence">
    <h3>Дополнительная сверка оригинала</h3>
    <p className="muted">Уровень отдельной проверки: <b data-testid="library-evidence-level">{evidenceLabels[evidenceLevel(m)]??evidenceLevel(m)}</b>. Не меняет статус карточки и исторические паспорта.</p>
    {e?<><dl className="library-dl"><dt>Редакция / издание</dt><dd>{e.edition}</dd><dt>Страница / раздел</dt><dd>{e.locator}</dd><dt>Дата сверки</dt><dd>{e.checked}</dd><dt>Что подтверждено</dt><dd>{e.finding}</dd><dt>Что осталось</dt><dd>{e.remaining}</dd></dl>{e.url&&<SourceURL key={e.url} url={e.url} label="Ссылка дополнительной сверки"/>}</>:<p className="muted">В реестре нет отдельной записи о дополнительной сверке. Используйте основной статус и ограничения карточки; не считать это подтверждением или опровержением её применимости.</p>}
  </section>;
}
function MethodDetail({m,selected,limitReached,props,onClose,refElement,outside}:{m:Method;selected:boolean;limitReached:boolean;props:Props;onClose:()=>void;refElement:RefObject<HTMLElement|null>;outside:boolean}){
  const blocked=m.review==='blocked_source';
  const unavailable=props.snapshotView||(!selected&&(blocked||limitReached));
  const purposes=methodOperations(m);
  return <section ref={refElement} className="panel library-detail" data-testid="library-detail" data-method-id={m.id} tabIndex={-1}>
    <div className="sectionhead"><div><p className="muted">{m.id} · {methodFamilies(m).map(familyName).join(' / ')}</p><h2>{m.name}</h2></div><button type="button" onClick={onClose}>Закрыть карточку</button></div>
    {outside&&<p className="notice" data-testid="library-outside-filter">Карточка открыта вне текущего фильтра. Выбор в рабочем черновике не изменён.</p>}
    <div className="actions library-detail-actions">
      <button type="button" data-testid="library-toggle-method" className={selected?'':'primary'} disabled={unavailable} onClick={()=>props.onToggle(m)}>{selected?'Убрать из выбора':'Добавить в расчёт'}</button>
      <button type="button" onClick={props.onOpenCalc}>Открыть расчёт</button>
      <span className="tag">{selected?'В рабочем выборе':'Не выбран'}</span>
    </div>
    {props.snapshotView?<p className="notice">Открыт исторический паспорт. Изменять выбор можно только после явного создания черновика в расчёте.</p>:props.hasResult&&<p className="muted">Изменение выбора сбросит открытый результат расчёта. Сохранённые паспорта и сценарии A/B останутся без изменений.</p>}
    {blocked&&<p className="notice" data-testid="library-blocked">Карточка заблокирована по источнику. Новое добавление в расчёт недоступно; статус и ограничения сохранены.</p>}
    <div className="library-detail-grid">
      <section><h3>Формула и область применения</h3><p className="library-formula" data-testid="library-formula">{m.formula}</p><p>{m.notes}</p><dl className="library-dl"><dt>Статус карточки</dt><dd data-testid="library-card-review">{reviewLabels[m.review]??m.review}</dd><dt>Вид результата</dt><dd>{props.kinds[m.kind]??m.kind}</dd><dt>Единица</dt><dd>{m.unit||'Не определена'}</dd><dt>Основание сравнения</dt><dd>{m.basis||'Не задано'}</dd><dt>Ревизия карточки</dt><dd>{m.revision}</dd><dt>Операции</dt><dd>{purposes.length?purposes.map(p=>operations[p].name).join(' · '):'Справочно / вне шести операций'}</dd><dt>Разделы методички</dt><dd>{m.handbook_sections?.length?m.handbook_sections.map(n=>'§ '+n).join(', '):'Не привязаны'}</dd></dl><p className="muted">Группировка по операции и источнику служит только поиску. Сопоставимость и применимость определяет расчётное ядро и инженерная проверка.</p></section>
      <section><h3>Первоисточник карточки</h3><p data-testid="library-source-locator">{m.source_location||'Редакция/место источника не указаны'}</p>{m.source_url?<SourceURL key={m.source_url} url={m.source_url} label="Ссылка первоисточника"/>:<p className="muted">Нет закреплённой ссылки. Для ручной методики требуется точный оригинал оборудования/исполнения.</p>}<p className="muted">Ссылки сохранены как в реестре. Открывайте их вручную во внешнем браузере. Встроенное приложение не загружает сайты и не получает новых полномочий shell.</p><Evidence m={m}/></section>
    </div>
    <LibraryMethodGuide method={m}/>
    <section><h3>Условия, проверяемые ядром</h3>{m.needs.length?<ul>{m.needs.map(k=><li key={k}>{props.needs[k]??k}</li>)}</ul>:<p className="muted">Нет отдельного перечня needs. Это не означает отсутствия ограничений.</p>}<p className="muted">Перечень needs не полный контракт применимости. Проверяются также общие исходные данные, параметры, источник и специальные ограничения.</p></section>
    <section><h3>Дополнительные поля метода · {m.fields.length}</h3>{m.fields.length?<div className="tablewrap"><table data-testid="library-fields"><thead><tr><th>Поле</th><th>Единица / тип</th><th>Диапазон / варианты</th><th>Начальное значение</th></tr></thead><tbody>{m.fields.map(f=><tr key={f.key}><td>{f.label}<small className="muted library-key">{f.key}</small></td><td>{f.unit||f.type}</td><td>{f.type==='choice'?(f.options??[]).join(' / '):f.min!=null||f.max!=null?(f.min??'—')+' … '+(f.max??'—'):'Не указан'}</td><td>{f.default==null?'Не задано':String(f.default)}</td></tr>)}</tbody></table></div>:<p className="muted">Дополнительных полей нет. Используются исходные данные узла либо карточка заблокирована.</p>}<p className="muted">Начальные значения реестра не являются утверждёнными производственными нормами. Редактирование параметров — только в расчёте.</p></section>
  </section>;
}
export function MethodLibrary(props:Props){
  const {methods,selections}=props;
  const [filters,setFilters]=useState<LibraryFilter>(emptyLibraryFilter),[page,setPage]=useState(0),[detailId,setDetailId]=useState('');
  const detailRef=useRef<HTMLElement|null>(null);
  const rows=filterLibrary(methods,filters),pageSize=10,pageCount=Math.max(1,Math.ceil(rows.length/pageSize)),pageIndex=Math.min(page,pageCount-1);
  const detail=methods.find(m=>m.id===detailId),selected=new Set(selections.map(s=>s.id));
  const reviewCounts=new Map<string,number>(),evidenceCounts=new Map<string,number>();
  methods.forEach(m=>{reviewCounts.set(m.review,(reviewCounts.get(m.review)??0)+1);const e=evidenceLevel(m);evidenceCounts.set(e,(evidenceCounts.get(e)??0)+1)});
  const sections=[...new Set(methods.flatMap(m=>m.handbook_sections??[]))].sort((a,b)=>a-b);
  const familyOptions=[...sourceFamilies.map(f=>[f.id,f.label] as const),['other','Не классифицировано'] as const].filter(([id])=>methods.some(m=>methodFamilies(m).includes(id)));
  const kinds=Object.keys(props.kinds).filter(k=>methods.some(m=>m.kind===k));
  const change=(key:keyof LibraryFilter,value:string)=>{setFilters(prev=>({...prev,[key]:value}));setPage(0)};
  const filterSelect=(key:keyof LibraryFilter,label:string,options:readonly (readonly [string,string])[])=><label className="field"><span>{label}</span><select aria-label={label} value={filters[key]} onChange={e=>change(key,e.target.value)}><option value="">Все</option>{options.map(([id,name])=><option key={id} value={id}>{name}</option>)}</select></label>;
  useEffect(()=>{if(detailId)detailRef.current?.scrollIntoView({block:'start'});},[detailId]);
  return <div data-testid="method-library">
    <section className="panel"><div className="sectionhead"><h2>Библиотека расчётных методик</h2><button type="button" onClick={props.onOpenCalc}>Открыть расчёт</button></div>
      <p className="notice">Вычислительная реализация не равна научной валидации. Методики с блокировкой по источнику остаются в библиотеке, но не доступны для нового выбора.</p>
      <div className="library-kpis"><div><small>Всего карточек</small><b data-testid="library-total">{methods.length}</b></div><div><small>Условно вычислимые</small><b data-testid="library-active">{methods.length-(reviewCounts.get('blocked_source')??0)}</b></div><div><small>Заблокированы по источнику</small><b data-testid="library-blocked-count">{reviewCounts.get('blocked_source')??0}</b></div><div><small>В рабочем выборе</small><b data-testid="library-selected-count">{selections.length}</b></div></div>
      <div className="library-status-summary" data-testid="library-review-summary">{[...reviewCounts].map(([id,count])=><span className={'tag '+(id==='blocked_source'?'warn':'')} key={id} data-review={id}>{reviewLabels[id]??id}: {count}</span>)}</div>
      <details className="library-evidence-summary"><summary>Дополнительные проверки оригиналов (отдельно от статуса)</summary><div className="library-status-summary">{[...evidenceCounts].map(([id,count])=><span className="tag" key={id} data-evidence={id}>{evidenceLabels[id]??id}: {count}</span>)}</div></details>
      <div className="library-filters"><label className="field library-search"><span>Поиск по библиотеке</span><input aria-label="Поиск по библиотеке" value={filters.query} onChange={e=>change('query',e.target.value)} placeholder="ID, название, источник, формула, раздел…"/></label>
        {filterSelect('family','Семейство источника',familyOptions)}
        {filterSelect('operation','Операция в библиотеке',Object.entries(operations).map(([id,o])=>[id,o.name] as const))}
        {filterSelect('review','Статус карточки',[...reviewCounts.keys()].map(id=>[id,reviewLabels[id]??id] as const))}
        {filterSelect('evidence','Дополнительная сверка',[...evidenceCounts.keys()].map(id=>[id,evidenceLabels[id]??id] as const))}
        {filterSelect('kind','Вид результата в библиотеке',kinds.map(k=>[k,props.kinds[k]] as const))}
        {filterSelect('section','Раздел методички',sections.map(n=>[String(n),'§ '+n] as const))}
      </div>
      <div className="sectionhead"><p data-testid="library-count">Найдено: {rows.length} из {methods.length}</p><button type="button" onClick={()=>{setFilters({...emptyLibraryFilter});setPage(0)}}>Сбросить фильтры</button></div>
      <p className="muted">Фильтры совместны (И); семейство — поисковая привязка, не подтверждение авторства или применения. Один метод может относиться к нескольким источникам. Выбранные методы не удаляются при фильтрации.</p>
    </section>
    {detail&&<MethodDetail key={detail.id} m={detail} selected={selected.has(detail.id)} limitReached={selections.length>=64} props={props} onClose={()=>setDetailId('')} refElement={detailRef} outside={!rows.some(m=>m.id===detail.id)}/>}
    <section className="panel" data-testid="library-list"><h2>Карточки методов</h2>{!rows.length?<p className="notice">Нет совпадений. Измените фильтры; рабочий выбор сохранён.</p>:<div className="tablewrap"><table className="library-table"><thead><tr><th>Метод / источник</th><th>Результат</th><th>Статус карточки</th><th>Доп. сверка</th><th>Выбор</th></tr></thead><tbody>{rows.slice(pageIndex*pageSize,(pageIndex+1)*pageSize).map(m=><tr key={m.id} data-testid="library-row" data-method-id={m.id} data-review={m.review} data-evidence={evidenceLevel(m)} className={selected.has(m.id)?'library-selected':''}><td><button type="button" className="library-open" aria-label={'Открыть карточку '+m.id} onClick={()=>{setDetailId(m.id);if(detailId===m.id)detailRef.current?.scrollIntoView({block:'start'})}}><b>{m.id}</b><span>{m.name}</span></button><p className="muted">{methodFamilies(m).map(familyName).join(' · ')}</p></td><td>{props.kinds[m.kind]??m.kind}<p className="muted">{m.unit||'—'}</p></td><td><span className={'tag '+(m.review==='blocked_source'?'warn':'')}>{reviewLabels[m.review]??m.review}</span></td><td>{evidenceLabels[evidenceLevel(m)]??evidenceLevel(m)}</td><td>{selected.has(m.id)?'Выбран':m.review==='blocked_source'?'Заблокирован':'—'}</td></tr>)}</tbody></table></div>}
      {pageCount>1&&<div className="actions calc-paging"><button type="button" disabled={pageIndex===0} onClick={()=>setPage(pageIndex-1)}>Предыдущая страница библиотеки</button><span data-testid="library-page">Страница {pageIndex+1} из {pageCount}</span><button type="button" disabled={pageIndex===pageCount-1} onClick={()=>setPage(pageIndex+1)}>Следующая страница библиотеки</button></div>}
    </section>
  </div>;
}
