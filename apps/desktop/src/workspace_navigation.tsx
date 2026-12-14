import {useEffect,useLayoutEffect,useRef,useState} from 'react';
export const pageTitles:Record<string,string>={quick:'Калькулятор смазки','grease-lab':'Физическая лаборатория',home:'Рабочее место',node:'Карточка подшипникового узла',grease:'Смазка и режим работы',calc:'Инженерный мультикалькулятор',compare:'Сравнение результатов',stand:'Инженерный 3D-стенд',scenarios:'Независимые инженерные сценарии A/B',catalog:'Каталоги и свойства',archive:'Воспроизводимые расчёты',project:'Импорт и копии',backup:'Резервное копирование архива',sources:'Реестр расчётных методов',roadmap:'План развития'};
const groups=[
 {label:'Рабочая среда',items:[['quick','Калькулятор'],['home','Проекты'],['grease-lab','Физическая лаборатория']]},
 {label:'Справочники',items:[['sources','Реестр методов'],['catalog','Каталоги']]},
 {label:'Данные и история',items:[['archive','Архив расчётов'],['project','Пакет проекта'],['backup','Резервная копия']]},
 {label:'О продукте',items:[['roadmap','План развития']]},
];
export function WorkspaceNavigation({page,busy,native,onNavigate,showGreaseLab=false}:{page:string;busy:boolean;native:boolean;showGreaseLab?:boolean;onNavigate:(id:string)=>void}){
 const [menuOpen,setMenuOpen]=useState(false);
 const mobileToggle=useRef<HTMLButtonElement>(null);
 const current=groups.flatMap(g=>g.items).find(([id])=>id===page)?.[1]??pageTitles[page]??'Рабочее место';
 useEffect(()=>{setMenuOpen(false)},[page]);
 return <aside><div className="brand"><div className="logo" aria-hidden="true">TL</div><div><b>TriboLab 3D</b><small>ENGINEERING LAB</small></div></div>
 <button type="button" className="mobile-nav-toggle" ref={mobileToggle} aria-label="Меню разделов" aria-controls="workspace-navigation" aria-expanded={menuOpen} disabled={busy} onClick={()=>setMenuOpen(v=>!v)}><span>{current}</span><span aria-hidden="true">{menuOpen?'Свернуть':'Разделы'}</span></button>
 <nav id="workspace-navigation" aria-label="Разделы TriboLab" className={'workspace-navigation '+(menuOpen?'expanded':'')}>{groups.map(g=><div className="navgroup" key={g.label}><p className="navlabel">{g.label}</p>{g.items.filter(([id])=>id!=='grease-lab'||showGreaseLab).map(([id,label])=><button type="button" data-page={id} className={'nav '+(page===id?'active':'')} aria-current={page===id?'page':undefined} key={id} disabled={busy} onClick={()=>{setMenuOpen(false);if(window.innerWidth<=520)mobileToggle.current?.focus({preventScroll:true});onNavigate(id)}}>{label}</button>)}</div>)}</nav>
 <div className="sidefoot"><span className="pill">P2 · инженерная версия</span><small>{native?'Tauri · WebView2':'Диагностический браузер'}</small><small>{showGreaseLab?'L1 / L2 · исследовательский контур':'G1 / L1 · без CFD'}</small></div></aside>
}
export const workTabs=[['node','Узел'],['grease','Смазка и режим'],['calc','Методики'],['compare','Сравнение']] as const;
export function WorkspaceTabs({page,count,busy,onNavigate}:{page:string;count:number;busy:boolean;onNavigate:(id:string)=>void}){
 const active=page==='stand'||page==='scenarios'?'compare':page;
 const tabsRef=useRef<HTMLElement>(null);
 // Measure the real sticky obstruction, including wrapping, zoom and font changes.
 useLayoutEffect(()=>{
   const tabs=tabsRef.current;if(!tabs)return;
   const root=document.documentElement;
   const measure=()=>root.style.setProperty('--work-tabs-height',Math.ceil(tabs.getBoundingClientRect().height)+'px');
   measure();
   const observer=new ResizeObserver(measure);observer.observe(tabs);
   return ()=>{observer.disconnect();root.style.removeProperty('--work-tabs-height')};
 },[]);
 return <nav ref={tabsRef} className="work-tabs" aria-label="Рабочие вкладки расчёта" data-testid="work-tabs">{workTabs.map(([id,label])=><button type="button" key={id} data-work-tab={id} aria-current={active===id?'page':undefined} disabled={busy} onClick={()=>onNavigate(id)}>{label}{id==='compare'?' ('+count+')':''}</button>)}</nav>
}
const transferItems=[
 {page:'home',name:'Рабочие черновики',detail:'Незавершённые исходные данные, параметры и контрольные копии. Отдельный JSON; расчётные результаты не входят.',action:'К черновикам'},
 {page:'archive',name:'Паспорта и снимки стенда',detail:'Проверяемый исторический JSON, собственная расчётная ревизия и SHA-256. Открытие без изменения архива.',action:'К архиву'},
 {page:'calc',name:'Экспорт открытого паспорта',detail:'JSON, HTML, CSV, XLSX и PDF. Экспортируется именно открытый проверенный результат.',action:'К расчёту и экспорту'},
 {page:'scenarios',name:'Независимые A/B',detail:'Два неизменяемых снимка и проверяемый обмен парой. Не учебный стенд подачи.',action:'К сценариям A/B'},
 {page:'catalog',name:'Пользовательские каталоги',detail:'До 500 ревизий / 256 КиБ. Проверка строк, добавление без перезаписи прежних записей.',action:'К каталогам'},
 {page:'backup',name:'Резервная копия архива',detail:'Логическая копия архивов, сохранённых наблюдений L2, рабочих циклов и отчётов L1, предварительная проверка и объединение. Черновики экспортируются отдельно.',action:'К резервной копии'},
];
export function TransferHub({onNavigate}:{onNavigate:(id:string)=>void}){
 return <section className="panel" data-testid="transfer-hub"><h2>Выберите, какие данные перенести</h2><p className="muted">У каждого формата своё назначение. Импорт и экспорт выполняются существующими проверенными операциями; предварительная проверка и подтверждение замены сохраняются.</p><div className="transfer-grid">{transferItems.map(item=><div key={item.page} className="transfer-item"><b>{item.name}</b><p>{item.detail}</p><button type="button" onClick={()=>onNavigate(item.page)}>{item.action}</button></div>)}</div></section>
}
const phases=[
 {id:'P3',name:'Развитие точной CAD-геометрии',body:'Полноценный конструктор, расширение STEP/IGES и подтверждение геометрии реального узла G2/G3. Существующий просмотр и проверка STEP уже доступны в P2.',gate:'После обязательной приёмки P2; подтверждённая геометрия и независимые проверки размеров.'},
 {id:'P4',name:'Развитие физических моделей',body:'Дальнейшая проверка и развитие моделей материала, контакта, температуры, кинематики и баланса смазки. Существующие лабораторные расчёты и L2 остаются исследовательскими.',gate:'Проверенные исходные данные и границы применимости каждой модели.'},
 {id:'P5',name:'Воспроизводимый CFD-стенд',body:'Отдельные расчётные задания, сетки, реологические модели и контроль сходимости/баланса массы. Не анимация G1.',gate:'Сверка научного эталона и воспроизводимость до заявлений о прогнозе.'},
 {id:'P6',name:'Измерения и валидация',body:'Экспериментальные данные, сопоставление моделей с измерениями, оценка точности и подтверждение области применения.',gate:'Доказательства на независимых измерениях и документированный протокол.'},
];
export function DevelopmentRoadmap({onNavigate}:{onNavigate:(id:string)=>void}){
 return <section className="panel" data-testid="development-roadmap"><h2>Действующий контур и следующие этапы</h2><p className="notice">Здесь разделены действующие функции P2 и дальнейшие этапы. P2 остаётся открытым до завершения обязательных проверок. P3 не начат как отдельный этап; существующие CAD-функции входят в P2. CFD не запущен.</p>
 <div className="roadmap-current"><span className="tag">P2 · внутренняя инженерная версия</span><h3>Инженерное рабочее место</h3><div data-testid="roadmap-available"><p><b>Доступно сейчас:</b> быстрый калькулятор, мультикалькулятор, сравнение, каталоги, локальные черновики и паспорта; 3D узлов, просмотр STEP и проверка полостей по подтверждённой геометрии; физическая лаборатория с пенетрацией, реологией, теплофизикой и сравнением A/B.</p><p>G1 — условная визуализация, L1 — инженерные оценки, L2 — исследовательская модель. Формулы условны; производственные нормы не утверждаются автоматически. Полноценная CFD-симуляция не реализована.</p></div><p><b>Открытые проверки:</b> оригиналы источников и ограничения методик, точные OEM данные, физические испытания чистой Windows без сети, Radeon 780M и Excel, права распространения и подпись установщика.</p><button type="button" onClick={()=>onNavigate('home')}>Вернуться к рабочему месту</button></div>
 <div className="roadmap-phases">{phases.map(p=><article key={p.id} data-testid="future-phase" data-phase={p.id}><div className="sectionhead"><b>{p.id} · {p.name}</b><span className="tag">Запланировано</span></div><p>{p.body}</p><p className="muted"><b>Условие перехода:</b> {p.gate}</p></article>)}</div>
 <p className="muted">Основание: документация проекта ROADMAP_RU.md, P2_UX_V2_RU.md и научный план CFD_RESEARCH_RU.md. Точная модель, измерения и расчётные паспорта версионируются отдельно.</p></section>
}
