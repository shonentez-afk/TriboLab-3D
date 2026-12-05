import {useEffect,useState} from 'react';
import {sourceChartsFor} from './source_chart_catalog';
import type {SourceChart} from './source_chart_catalog';

const reviewLabels={page_reviewed:'Оригинальная страница проверена визуально',text_only:'Текст и обозначения источника сверены; изображение страницы не подтверждено',pending:'Оригинальная страница требует сверки'};
function OriginalPage({chart}:{chart:SourceChart}){
 const [preview,setPreview]=useState<{url:string;name:string}|null>(null),[error,setError]=useState('');
 useEffect(()=>()=>{if(preview)URL.revokeObjectURL(preview.url)},[preview]);
 return <article className="source-chart-card" data-testid="source-chart-card" data-chart-id={chart.id} data-source-review={chart.review}>
  <h4>{chart.title}</h4><p><b>{chart.edition}</b> · {chart.locator}</p>
  <p className="source-chart-status">{reviewLabels[chart.review]}</p><p>{chart.reading}</p>
  {chart.url&&<p><a data-testid="source-chart-link" href={chart.url} target="_blank" rel="noopener noreferrer">Открыть страницу источника ↗</a></p>}
  {!chart.url&&<p className="muted">Запросить оригинал указанной редакции у производителя. Не использовать непроверенную копию в качестве подтверждения.</p>}
  <label className="field source-chart-upload"><span>Просмотр оригинальной страницы с компьютера (PNG/JPEG/WebP, до 20 МБ)</span><input type="file" accept="image/png,image/jpeg,image/webp" aria-label={'Страница источника: '+chart.title} onChange={e=>{
   const f=e.currentTarget.files?.[0];e.currentTarget.value='';if(!f)return;
   if(!['image/png','image/jpeg','image/webp'].includes(f.type)||f.size>20*1024*1024){setError('Выберите PNG, JPEG или WebP до 20 МБ.');return}
   setError('');setPreview({url:URL.createObjectURL(f),name:f.name});
  }}/></label>
  {error&&<p role="alert" className="notice">{error}</p>}
  {preview&&<figure data-testid="local-source-chart"><figcaption>Локальный файл: {preview.name}. Редакцию, страницу и подлинность подтвердите самостоятельно; автоматического считывания нет.</figcaption><img src={preview.url} alt={'Страница источника: '+chart.title} onError={()=>{setPreview(null);setError('Не удалось открыть изображение.')}}/><button type="button" onClick={()=>setPreview(null)}>Убрать изображение</button></figure>}
 </article>
}
export function SourceChartGuide({methodId}:{methodId:string}){
 const charts=sourceChartsFor(methodId);if(!charts.length)return null;
 return <section className="source-chart-guide" data-testid="source-chart-guide"><h3>Оригинальные графики и номограммы</h3><p>Значения считываются вручную из указанного источника. Программа не рисует замену оригинальной кривой, не подбирает коэффициенты по вымышленным точкам и не загружает сеть автоматически. Для автономного просмотра можно открыть локальное изображение страницы; оно не сохраняется в расчёт или каталог.</p>{charts.map(c=><OriginalPage key={methodId+':'+c.id} chart={c}/>)}</section>
}
