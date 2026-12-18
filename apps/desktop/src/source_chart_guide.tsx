import {useEffect,useRef,useState} from 'react';
import {rpc} from './api';
import {sourceChartsFor} from './source_chart_catalog';
import type {SourceChart} from './source_chart_catalog';
type Page={id:string;available:boolean;can_fetch:boolean;source_url:string|null;page:number|null;image?:string;name?:string;origin?:'catalog_download'|'user_page'|'local_catalog';bundled?:boolean;pdf_url?:string;pdf_page?:number;pdf_pages?:number;pdf_sha256?:string;warning?:string};
const SOURCE_CHANGE='tribolab-source-chart-updated';
const notify=(page:Page)=>window.dispatchEvent(new CustomEvent<Page>(SOURCE_CHANGE,{detail:page}));
const changedPage=(event:Event)=>(event as CustomEvent<Page>).detail;
const errorText=(e:unknown)=>String(e instanceof Error?e.message:e);
const reviewLabels={page_reviewed:'Оригинальная страница проверена визуально',text_only:'Текст и обозначения источника сверены; изображение страницы не подтверждено',pending:'Оригинальная страница требует сверки'};
async function toJpeg(f:File):Promise<string>{
 if(!['image/png','image/jpeg','image/webp'].includes(f.type)||f.size>20*1024*1024)throw Error('Выберите PNG, JPEG или WebP до 20 МБ.');
 const url=await new Promise<string>((resolve,reject)=>{const reader=new FileReader();reader.onload=()=>resolve(String(reader.result));reader.onerror=()=>reject(Error('Не удалось прочитать файл.'));reader.readAsDataURL(f)});
 const img=await new Promise<HTMLImageElement>((resolve,reject)=>{const i=new Image();i.onload=()=>resolve(i);i.onerror=()=>reject(Error('Не удалось открыть изображение.'));i.src=url});
 if(img.naturalWidth*img.naturalHeight>16000000)throw Error('Изображение слишком большое (до 16 Мп).');
 const scale=Math.min(1,2600/Math.max(img.naturalWidth,img.naturalHeight)),canvas=document.createElement('canvas');
 canvas.width=Math.max(2,Math.round(img.naturalWidth*scale));canvas.height=Math.max(2,Math.round(img.naturalHeight*scale));
 const ctx=canvas.getContext('2d');if(!ctx)throw Error('Не удалось подготовить изображение.');
 ctx.fillStyle='#fff';ctx.fillRect(0,0,canvas.width,canvas.height);ctx.drawImage(img,0,0,canvas.width,canvas.height);
 for(const q of [.94,.87,.79,.69,.55]){const data=canvas.toDataURL('image/jpeg',q).split(',')[1];if(data&&data.length<=819200)return data}
 throw Error('Изображение слишком большое. Уменьшите его размер.');
}
function OriginalPage({chart}:{chart:SourceChart}){
 const [page,setPage]=useState<Page|null>(null),[busy,setBusy]=useState(false),[error,setError]=useState(''),[zoom,setZoom]=useState(0);
 useEffect(()=>{let live=true,changed=false;const update=(event:Event)=>{const p=changedPage(event);if(p?.id===chart.id){changed=true;setPage(p);setError('')}};window.addEventListener(SOURCE_CHANGE,update);void rpc<Page>('source.chart.get',{id:chart.id}).then(p=>{if(live&&!changed)setPage(p)}).catch(e=>{if(live&&!changed)setError(errorText(e))});return()=>{live=false;window.removeEventListener(SOURCE_CHANGE,update)}},[chart.id]);
 async function action(method:string,extra:object={}){
  if(busy)return;setBusy(true);setError('');
  try{const p=await rpc<Page>(method,{id:chart.id,...extra});setPage(p);setZoom(0);notify(p)}catch(e){setError(String(e instanceof Error?e.message:e))}finally{setBusy(false)}
 }
 async function upload(f:File){
  if(busy)return;setBusy(true);setError('');
  try{const p=await rpc<Page>('source.chart.save',{id:chart.id,name:f.name,image:await toJpeg(f)});setPage(p);setZoom(0);notify(p)}catch(e){setError(String(e instanceof Error?e.message:e))}finally{setBusy(false)}
 }
 const fileRef=useRef<HTMLInputElement>(null);
 const src=page?.available&&page.image?'data:image/jpeg;base64,'+page.image:'';
 return <article className="source-chart-card" data-testid="source-chart-card" data-chart-id={chart.id} data-source-review={chart.review} data-page-available={String(!!src)}>
  <h4>{chart.title}</h4><p><b>{chart.edition}</b> · {chart.locator}</p>
  <p className="source-chart-status">{reviewLabels[chart.review]}</p><p>{chart.reading}</p>
  {src&&<figure data-testid="local-source-chart"><figcaption>{page?.bundled?'Оригинал из локальной сборки · '+page.name:page?.origin==='catalog_download'?'Страница, полученная из каталога · PDF № '+page.pdf_page+' из '+page.pdf_pages:'Локальный файл пользователя: '+page?.name}. Доступна без сети. Сверьте рисунок, редакцию и применимость; автоматического считывания нет.</figcaption><button type="button" className="source-chart-image-button" aria-label="Увеличить диаграмму" onClick={()=>setZoom(1)}><img src={src} alt={'Страница источника: '+chart.title} onError={()=>setError('Не удалось отобразить сохранённую страницу.')}/></button><div className="actions"><button type="button" onClick={()=>setZoom(1)}>Увеличить</button>{!page?.bundled&&<button type="button" disabled={busy} onClick={()=>void action('source.chart.remove')}>Удалить локальную страницу</button>}</div></figure>}
  {zoom>0&&src&&<div className="source-chart-modal" role="dialog" aria-modal="true" aria-label="Оригинальная диаграмма"><div className="source-chart-modal-toolbar"><b>{chart.title}</b><button type="button" onClick={()=>setZoom(v=>Math.max(1,v-.5))}>−</button><button type="button" onClick={()=>setZoom(v=>Math.min(4,v+.5))}>+</button><button type="button" onClick={()=>setZoom(0)}>Закрыть</button></div><div className="source-chart-modal-scroll"><img src={src} alt={chart.title} style={{width:zoom*100+'%'}}/></div></div>}
  {!page&&!error&&<p className="source-chart-status">Проверяем локальную страницу…</p>}
  {page&&!src&&<p className="source-chart-missing" data-testid="source-chart-missing">Оригинальная страница ещё не загружена на этот компьютер.</p>}
  {page?.warning&&<p className="notice">{page.warning}</p>}
  <div className="actions source-chart-actions">{page?.can_fetch&&<button type="button" className="primary" data-testid="source-chart-download" disabled={busy} onClick={()=>void action('source.chart.fetch')}>{busy?'Получение страницы…':src?'Обновить из каталога':'Загрузить оригинальную диаграмму'}</button>}{chart.url&&<a data-testid="source-chart-link" href={chart.url} target="_blank" rel="noopener noreferrer">Открыть каталог ↗</a>}<button type="button" data-testid="source-chart-import" disabled={busy} onClick={()=>fileRef.current?.click()}>Добавить свою страницу</button><input ref={fileRef} hidden type="file" accept="image/png,image/jpeg,image/webp" disabled={busy} aria-label={'Страница источника: '+chart.title} onChange={e=>{const f=e.currentTarget.files?.[0];e.currentTarget.value='';if(f)void upload(f)}}/></div>
  {page?.can_fetch&&<small className="reference-source">PDF стр. {page.page} · загрузка по нажатию, хранение на этом компьютере.</small>}
  {page&&!page.can_fetch&&<p className="muted">Нужен оригинал точного изделия или материала.</p>}
  <small className="reference-source">Своя страница: PNG/JPEG/WebP, до 20 МБ.</small>
  {(chart.url||page?.source_url||page?.pdf_sha256)&&<details className="source-chart-provenance" data-testid="source-chart-provenance"><summary>Реквизиты источника</summary>{page?.source_url&&<p>PDF: {page.source_url} · стр. {page.page}</p>}{chart.url&&chart.url!==page?.source_url&&<p>Ссылка каталога: {chart.url}</p>}{page?.pdf_url&&page.pdf_url!==page.source_url&&<p>Фактический URL PDF: {page.pdf_url}</p>}{page?.pdf_sha256&&<p>SHA-256 PDF: {page.pdf_sha256}</p>}</details>}
  {error&&<p role="alert" className="notice">{error} Если загрузка недоступна, откройте каталог и добавьте изображение нужной оригинальной страницы кнопкой «Добавить свою страницу».</p>}
 </article>
}
export function SourceChartGuide({methodId}:{methodId:string}){
 const charts=sourceChartsFor(methodId);if(!charts.length)return null;
 return <section className="source-chart-guide" data-testid="source-chart-guide"><h3>Оригинальные графики и номограммы</h3><p>Значения берутся вручную из оригинала, а не из построенной приложением кривой.</p>{charts.map(c=><OriginalPage key={c.id} chart={c}/>)}</section>
}

const groupNames:Record<string,string>={'ntn-11-2':'NTN · интервал','ntn-9-factors':'NTN · поправки скорости','jtekt-12-2':'JTEKT','nachi-8-37':'NACHI','snr-fb':'SNR · интервал','snr-c':'SNR · доза','skf-b4-2':'SKF · интервал','skf-b4-table1':'SKF · b_f','skf-b4-table2':'SKF · поправки','kluber-f10':'Klüber · ресурс','skf-gpf':'SKF · GPF','skf-precision':'SKF · прецизионная заправка','skf-precision-interval':'SKF · прецизионный интервал','stle-7-8':'STLE · поправки','nsk-11-2':'NSK','schaeffler-tpi176':'Schaeffler'};
export function SourceLibrary({active}:{active:boolean}){
 const [pages,setPages]=useState<Page[]>([]),[busy,setBusy]=useState(false),[loading,setLoading]=useState(false),[current,setCurrent]=useState(''),[errors,setErrors]=useState<string[]>([]),[error,setError]=useState('');
 const [expanded,setExpanded]=useState(false),[stopping,setStopping]=useState(false),[progress,setProgress]=useState<{done:number;total:number;stopped:boolean}|null>(null);
 const running=useRef(false),stop=useRef(false),mounted=useRef(false),revision=useRef(0);
 const changes=useRef(new Map<string,boolean>());
 useEffect(()=>{mounted.current=true;const update=(event:Event)=>{const p=changedPage(event);if(!p)return;changes.current.set(p.id,p.available);setPages(old=>old.map(x=>x.id===p.id?{...x,available:p.available}:x))};window.addEventListener(SOURCE_CHANGE,update);return()=>{mounted.current=false;stop.current=true;window.removeEventListener(SOURCE_CHANGE,update)}},[]);
 async function refresh(){
  const request=++revision.current;changes.current.clear();setLoading(true);setError('');
  try{const rows=await rpc<Page[]>('source.chart.status');if(mounted.current&&request===revision.current)setPages(rows.map(p=>{const updated=changes.current.get(p.id);return updated===undefined?p:{...p,available:updated}}))}
  catch(e){if(mounted.current&&request===revision.current)setError(errorText(e))}
  finally{if(mounted.current&&request===revision.current){setLoading(false);changes.current.clear()}}
 }
 useEffect(()=>{if(active&&!running.current)void refresh()},[active]);
 const downloadable=pages.filter(p=>p.can_fetch),ready=downloadable.filter(p=>p.available).length,missing=downloadable.filter(p=>!p.available),manual=pages.filter(p=>!p.can_fetch);
 async function prepare(){
  if(running.current||loading||error||!missing.length)return;
  running.current=true;stop.current=false;setBusy(true);setStopping(false);setError('');setErrors([]);setProgress({done:0,total:missing.length,stopped:false});
  let done=0;const failures:string[]=[];
  try{
   for(const p of missing){
    if(stop.current||!mounted.current)break;
    // A manually saved page may arrive between two requests. Do not fetch it again.
    if(changes.current.get(p.id)===true){done++;setProgress({done,total:missing.length,stopped:false});continue}
    setCurrent(groupNames[p.id]??p.id);
    try{const row=await rpc<Page>('source.chart.fetch',{id:p.id});if(!row.available||row.id!==p.id)throw Error('Страница не сохранена.');notify(row)}
    catch(e){failures.push((groupNames[p.id]??p.id)+': '+errorText(e));if(mounted.current)setErrors([...failures])}
    done++;if(mounted.current)setProgress({done,total:missing.length,stopped:false});
   }
   if(mounted.current){setCurrent('');await refresh();setProgress({done,total:missing.length,stopped:stop.current&&done<missing.length})}
  }finally{running.current=false;if(mounted.current){setCurrent('');setBusy(false);setStopping(false)}}
 }
 return <section className="source-library" data-testid="source-library" aria-label="Библиотека оригинальных диаграмм"><h3>Оригиналы для работы без сети</h3>
 <div className="source-library-summary"><p data-testid="source-library-count">{error?'Не удалось получить состояние библиотеки.':pages.length>0?<>Доступно без сети: <b>{ready} / {downloadable.length}</b> страниц каталогов.</>:'Загрузка состояния библиотеки…'}</p>{pages.length>0&&<p data-testid="source-library-manual-count">Точные оригиналы вручную: <b>{manual.filter(p=>p.available).length} / {manual.length}</b></p>}</div>
 <div className="actions source-library-controls"><button type="button" className="primary" data-testid="source-library-prepare" disabled={busy||loading||!pages.length||!!error||!missing.length} onClick={()=>void prepare()}>{busy?'Подготовка…':missing.length?'Загрузить отсутствующие ('+missing.length+')':pages.length&&!error?'Все доступные страницы сохранены':'Подготовить диаграммы'}</button>
 {busy&&<button type="button" data-testid="source-library-stop" disabled={stopping||!current} onClick={()=>{stop.current=true;setStopping(true)}}>{stopping?'Остановка после текущей…':'Остановить после текущей'}</button>}
 {pages.length>0&&<button type="button" className="quick-text-link" data-testid="source-library-inventory-toggle" aria-expanded={expanded} aria-controls="source-library-inventory" onClick={()=>setExpanded(v=>!v)}>{expanded?'Скрыть перечень':'Показать перечень'}</button>}</div>
 {progress&&<div className="source-library-progress" role="status" data-testid="source-library-progress" data-state={busy?(stopping?'stopping':'running'):(progress.stopped?'stopped':'finished')}><progress aria-label="Обработано страниц" max={progress.total} value={progress.done}/><p>{progress.done} / {progress.total} обработано{busy&&current?' · '+current:''}. {busy?(stopping?'Текущая страница завершится; остальные не начнут загружаться.':'Можно продолжать расчёты; оригиналы сохраняются по мере получения.'):progress.stopped?'Остановлено. Полученные страницы сохранены.':'Обработка завершена.'}</p></div>}
 <div id="source-library-inventory" data-testid="source-library-inventory" hidden={!expanded}>
 {downloadable.length>0&&<div className="source-library-pages">{downloadable.map(p=><span key={p.id} data-ready={String(p.available)}>{p.available?'✓':'○'} {groupNames[p.id]??p.id}</span>)}</div>}
 {manual.length>0&&<div className="source-library-manual" data-testid="source-library-manual"><b>Точный оригинал изделия или методики: {manual.filter(p=>p.available).length} / {manual.length} сохранено</b><div className="source-library-pages">{manual.map(p=><span key={p.id} data-ready={String(p.available)}>{p.available?'✓':'○'} {groupNames[p.id]??p.id}</span>)}</div><small>Добавляйте в карточке нужной методики. Пакетная загрузка не заменяет эти страницы.</small></div>}
 <small>Загружаются только отсутствующие страницы. Соблюдайте разрешения правообладателей.</small></div>
 {errors.length>0&&<div role="alert" className="notice"><b>Не удалось получить {errors.length} страниц:</b>{errors.map(x=><p key={x}>{x}</p>)}<p>Добавьте точный оригинал отдельно; вымышленных графиков нет.</p></div>}
 {error&&<div role="alert" className="notice"><p>{error}</p><button type="button" disabled={busy||loading} onClick={()=>void refresh()}>Повторить проверку библиотеки</button></div>}
 </section>
}
