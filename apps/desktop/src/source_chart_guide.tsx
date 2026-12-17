import {useEffect,useState} from 'react';
import {rpc} from './api';
import {sourceChartsFor} from './source_chart_catalog';
import type {SourceChart} from './source_chart_catalog';
type Page={id:string;available:boolean;can_fetch:boolean;source_url:string|null;page:number|null;image?:string;name?:string;origin?:'catalog_download'|'user_page'|'local_catalog';bundled?:boolean;pdf_url?:string;pdf_page?:number;pdf_pages?:number;pdf_sha256?:string;warning?:string};
const SOURCE_CHANGE='tribolab-source-chart-updated';
const notify=()=>window.dispatchEvent(new Event(SOURCE_CHANGE));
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
 useEffect(()=>{let live=true;const refresh=()=>void rpc<Page>('source.chart.get',{id:chart.id}).then(p=>{if(live)setPage(p)}).catch(e=>{if(live)setError(String(e))});refresh();window.addEventListener(SOURCE_CHANGE,refresh);return()=>{live=false;window.removeEventListener(SOURCE_CHANGE,refresh)}},[chart.id]);
 async function action(method:string,extra:object={}){
  if(busy)return;setBusy(true);setError('');
  try{const p=await rpc<Page>(method,{id:chart.id,...extra});setPage(p);setZoom(0);notify()}catch(e){setError(String(e instanceof Error?e.message:e))}finally{setBusy(false)}
 }
 async function upload(f:File){
  if(busy)return;setBusy(true);setError('');
  try{setPage(await rpc<Page>('source.chart.save',{id:chart.id,name:f.name,image:await toJpeg(f)}));setZoom(0);notify()}catch(e){setError(String(e instanceof Error?e.message:e))}finally{setBusy(false)}
 }
 const src=page?.available&&page.image?'data:image/jpeg;base64,'+page.image:'';
 return <article className="source-chart-card" data-testid="source-chart-card" data-chart-id={chart.id} data-source-review={chart.review} data-page-available={String(!!src)}>
  <h4>{chart.title}</h4><p><b>{chart.edition}</b> · {chart.locator}</p>
  <p className="source-chart-status">{reviewLabels[chart.review]}</p><p>{chart.reading}</p>
  {src&&<figure data-testid="local-source-chart"><figcaption>{page?.bundled?'Оригинал из локальной сборки · '+page.name:page?.origin==='catalog_download'?'Страница, полученная из каталога · PDF № '+page.pdf_page+' из '+page.pdf_pages:'Локальный файл пользователя: '+page?.name}. Хранится на этом компьютере, доступна без интернета. Сверьте номер рисунка, редакцию и применимость; автоматического считывания нет.</figcaption><button type="button" className="source-chart-image-button" aria-label="Увеличить диаграмму" onClick={()=>setZoom(1)}><img src={src} alt={'Страница источника: '+chart.title} onError={()=>setError('Не удалось отобразить сохранённую страницу.')}/></button><div className="actions"><button type="button" onClick={()=>setZoom(1)}>Увеличить</button>{!page?.bundled&&<button type="button" disabled={busy} onClick={()=>void action('source.chart.remove')}>Удалить локальную страницу</button>}</div>{page?.pdf_sha256&&<small className="reference-source">SHA-256 PDF: {page.pdf_sha256}</small>}</figure>}
  {zoom>0&&src&&<div className="source-chart-modal" role="dialog" aria-modal="true" aria-label="Оригинальная диаграмма"><div className="source-chart-modal-toolbar"><b>{chart.title}</b><button type="button" onClick={()=>setZoom(v=>Math.max(1,v-.5))}>−</button><button type="button" onClick={()=>setZoom(v=>Math.min(4,v+.5))}>+</button><button type="button" onClick={()=>setZoom(0)}>Закрыть</button></div><div className="source-chart-modal-scroll"><img src={src} alt={chart.title} style={{width:zoom*100+'%'}}/></div></div>}
  {!src&&<p className="source-chart-missing" data-testid="source-chart-missing">Оригинальная страница ещё не загружена на этот компьютер.</p>}
  {page?.warning&&<p className="notice">{page.warning}</p>}
  <div className="actions">{page?.can_fetch&&<button type="button" className="primary" data-testid="source-chart-download" disabled={busy} onClick={()=>void action('source.chart.fetch')}>{busy?'Получение страницы…':src?'Обновить из каталога':'Загрузить оригинальную диаграмму'}</button>}{chart.url&&<a data-testid="source-chart-link" href={chart.url} target="_blank" rel="noopener noreferrer">Открыть каталог ↗</a>}</div>
  {page?.can_fetch&&<small className="reference-source">Загрузка только по вашему нажатию: {page.source_url} · PDF стр. {page.page}. После загрузки страница будет встроена в эту карточку и сохранена локально.</small>}
  {page&&!page.can_fetch&&<p className="muted">Нужен оригинал точного изделия или материала. Можно добавить страницу из имеющегося у вас каталога.</p>}
  <label className="field source-chart-upload"><span>Добавить свою оригинальную страницу (PNG/JPEG/WebP, до 20 МБ)</span><input type="file" accept="image/png,image/jpeg,image/webp" disabled={busy} aria-label={'Страница источника: '+chart.title} onChange={e=>{const f=e.currentTarget.files?.[0];e.currentTarget.value='';if(f)void upload(f)}}/></label>
  {error&&<p role="alert" className="notice">{error} Если загрузка недоступна, откройте каталог и добавьте изображение нужной оригинальной страницы через поле ниже.</p>}
 </article>
}
export function SourceChartGuide({methodId}:{methodId:string}){
 const charts=sourceChartsFor(methodId);if(!charts.length)return null;
 return <section className="source-chart-guide" data-testid="source-chart-guide"><h3>Оригинальные графики и номограммы</h3><p>Оригинальные страницы отображаются здесь и сохраняются для автономной работы. Страницы локальной сборки доступны сразу; остальные можно подготовить вместе через библиотеку или добавить из каталога точного исполнения. Загрузка из сети только по явной команде. Никаких искусственных OEM-кривых и автоматической подстановки непроверенных коэффициентов.</p>{charts.map(c=><OriginalPage key={c.id} chart={c}/>)}</section>
}

const groupNames:Record<string,string>={'ntn-11-2':'NTN · интервал','ntn-9-factors':'NTN · поправки скорости','jtekt-12-2':'JTEKT','nachi-8-37':'NACHI','snr-fb':'SNR · интервал','snr-c':'SNR · доза','skf-b4-2':'SKF · интервал','skf-b4-table1':'SKF · b_f','skf-b4-table2':'SKF · поправки','kluber-f10':'Klüber · ресурс','skf-gpf':'SKF · GPF','skf-precision':'SKF · прецизионная заправка','skf-precision-interval':'SKF · прецизионный интервал','stle-7-8':'STLE · поправки','nsk-11-2':'NSK','schaeffler-tpi176':'Schaeffler'};
export function SourceLibrary(){
 const [pages,setPages]=useState<Page[]>([]),[busy,setBusy]=useState(false),[current,setCurrent]=useState(''),[errors,setErrors]=useState<string[]>([]),[error,setError]=useState('');
 useEffect(()=>{let live=true;const refresh=()=>void rpc<Page[]>('source.chart.status').then(p=>{if(live){setPages(p);setError('')}}).catch(e=>{if(live)setError(String(e))});refresh();window.addEventListener(SOURCE_CHANGE,refresh);return()=>{live=false;window.removeEventListener(SOURCE_CHANGE,refresh)}},[]);
 const downloadable=pages.filter(p=>p.can_fetch),ready=downloadable.filter(p=>p.available).length,missing=downloadable.filter(p=>!p.available),manual=pages.filter(p=>!p.can_fetch);
 async function prepare(){
  if(busy||!missing.length)return;
  setBusy(true);setError('');setErrors([]);
  const failures:string[]=[];
  try{
   for(const p of missing){
    setCurrent(groupNames[p.id]??p.id);
    try{await rpc<Page>('source.chart.fetch',{id:p.id});setPages(old=>old.map(x=>x.id===p.id?{...x,available:true}:x));notify()}
    catch(e){failures.push((groupNames[p.id]??p.id)+': '+String(e instanceof Error?e.message:e));setErrors([...failures])}
   }
   setPages(await rpc<Page[]>('source.chart.status'));notify();
  }catch(e){setError(String(e))}finally{setCurrent('');setBusy(false)}
 }
 return <section className="source-library" data-testid="source-library"><h3>Библиотека оригинальных диаграмм</h3><p data-testid="source-library-count">{error?'Не удалось получить состояние библиотеки.':pages.length>0?<>Доступно без сети: <b>{ready} / {downloadable.length}</b> страниц каталогов.</>:'Загрузка состояния библиотеки…'}</p>
 {downloadable.length>0&&<div className="source-library-pages">{downloadable.map(p=><span key={p.id} data-ready={String(p.available)}>{p.available?'✓':'○'} {groupNames[p.id]??p.id}</span>)}</div>}
 {manual.length>0&&<div className="source-library-manual" data-testid="source-library-manual"><b>Нужен оригинал точного изделия или методики: {manual.filter(p=>p.available).length} / {manual.length} сохранено</b><div className="source-library-pages">{manual.map(p=><span key={p.id} data-ready={String(p.available)}>{p.available?'✓':'○'} {groupNames[p.id]??p.id}</span>)}</div><small>Добавьте страницу в карточке соответствующей методики. Пакетная загрузка этих страниц не подменяет исходный каталог.</small></div>}
 <p>Одна подготовка для всех методик. Уже сохранённые и встроенные страницы не скачиваются повторно. Используйте материалы в пределах разрешений правообладателей.</p>
 <button type="button" className="primary" data-testid="source-library-prepare" disabled={busy||!pages.length||!!error||!missing.length} onClick={()=>void prepare()}>{busy?'Получение: '+current:missing.length?'Подготовить все доступные диаграммы':pages.length&&!error?'Все доступные страницы сохранены':'Подготовить диаграммы'}</button>
 {busy&&<p role="status">Каждый оригинал сохраняется локально сразу после получения.</p>}
 {errors.length>0&&<div role="alert" className="notice"><b>Не удалось получить {errors.length} страниц:</b>{errors.map(x=><p key={x}>{x}</p>)}<p>Для этих методик добавьте точный оригинал отдельно; замены вымышленными графиками нет.</p></div>}
 {error&&<div role="alert" className="notice"><p>{error}</p><button type="button" disabled={busy} onClick={notify}>Повторить проверку библиотеки</button></div>}
 </section>
}
