import {useEffect,useState} from 'react';
import {decimal,preparePenetration,penetrationAt} from './penetrometer.mjs';
import type {PenStudy,Reading,SampleInput} from './penetrometer.mjs';
import type {StudyContext} from './bridge';
type Material=StudyContext['material'];
const f=(n:number,d=3)=>n.toLocaleString('ru-RU',{maximumFractionDigits:d});
const empty={lot:'',source:'',csv:''};
const initial={method:'',cone:'',mass_g:'',cup_mm:'',depth_mm:'',T_C:'',strokes:'',instrument:''};
const fields:[keyof typeof initial,string][]=[['method','Метод / редакция протокола'],['cone','Конус: масштаб, тип и чертёж'],['mass_g','Масса подвижной сборки, г'],['cup_mm','Внутренний диаметр чашки, мм'],['depth_mm','Высота образца, мм'],['T_C','Температура образца, °C'],['strokes','Двойные ходы обработки'],['instrument','Прибор / запись калибровки']];
const states=[['unworked','Без обработки'],['worked60','60 двойных ходов'],['prolonged','Длительная обработка'],['research','Исследовательский режим']];
function Readout({s,r,study}:{s:PenStudy['samples'][number];r:Reading;study:PenStudy}){
 const last=s.rows.at(-1)!.t,depth=study.protocol.depth_mm,dy=66*r.mean_mm/depth;
 const line=(j:number)=>s.rows.map(row=>(24+296*row.t/last)+','+(105-90*row.h[j]/depth)).join(' ');
 return <article className="gl-sample"><h3>{s.material}</h3><div className="gl-pair">
 <svg viewBox="0 0 170 150" role="img" aria-label="Схема хода измеренного конуса" style={{width:'100%',maxHeight:180}}>
 <path d="M22 72 V138 H148 V72" fill="#f3d9a1" stroke="#718096" strokeWidth="2"/><path d="M22 72H148" stroke="#9a7842" strokeDasharray="4 3"/>
 <g transform={'translate(0 '+dy+')'}><path d="M85 5V35" stroke="#536878" strokeWidth="6"/><path d="M55 35H115L85 72Z" fill="#b5c6d4" stroke="#536878" strokeWidth="2"/></g>
 </svg>
 <div><small>Пенетрация, 0,1 мм</small><h2>{f(r.penetration_01mm,2)}</h2><p>{f(r.mean_mm)} мм · {r.exact?'Измеренный отсчёт':'Линейная интерполяция'}</p><small>Повторности: {r.h.map(v=>f(v)).join(' / ')} мм</small><p>Разброс {f(r.min_mm)}–{f(r.max_mm)} мм; s = {f(r.sd_mm)} мм</p></div></div>
 <svg viewBox="0 0 330 130" role="img" aria-label="Три измеренные кривые глубины" style={{width:'100%',maxHeight:200}}>
 <path d="M24 12V105H320" fill="none" stroke="#718096"/>
 {['#16777a','#54739a','#b67a29'].map((col,j)=><polyline key={j} points={line(j)} fill="none" stroke={col} strokeWidth="1.8"/>)}
 <path d={'M'+(24+296*r.t/last)+' 12V105'} stroke="#213f51" strokeDasharray="3 3"/>
 <text x="0" y="12" fontSize="10">{f(depth)} мм</text><text x="24" y="123" fontSize="10">0</text><text x="275" y="123" fontSize="10">{f(last)} с</text>
 </svg><small>Три исходных ряда. Схема конуса не в масштабе, движение воспроизводит глубину, не моделирует течение. s — выборочное стандартное отклонение трёх повторностей, не полная неопределённость.</small></article>
}
export function PenetrometerPanel({a,b,active,download}:{a:Material;b:Material|null;active:boolean;download:(name:string,data:string,mime:string)=>void}){
 const [p,setP]=useState(initial),[state,setState]=useState(''),[da,setDa]=useState(empty),[db,setDb]=useState(empty),[saved,setSaved]=useState<{signature:string;study:PenStudy}|null>(null),[error,setError]=useState(''),[t,setT]=useState(0),[play,setPlay]=useState(false);
 const keyA=JSON.stringify(a),keyB=JSON.stringify(b),signature=JSON.stringify({p,state,a,b,da,db}),study=saved?.signature===signature?saved.study:null,max=study?.maxTime??0;
 useEffect(()=>{setDa(empty);setSaved(null)},[keyA]);
 useEffect(()=>{setDb(empty);setSaved(null)},[keyB]);
 useEffect(()=>{setPlay(false)},[signature,active]);
 useEffect(()=>{if(!active||!play||!study)return;const id=window.setInterval(()=>setT(v=>Math.min(max,v+.05)),50);return()=>window.clearInterval(id)},[active,play,study,max]);
 useEffect(()=>{if(play&&t>=max)setPlay(false)},[play,t,max]);
 function prepare(){setError('');setSaved(null);setPlay(false);try{
 const sample=(m:Material,d:typeof empty):SampleInput=>({material:m.name,material_reference:m.reference,...d});
 const result=preparePenetration({...p,mass_g:decimal(p.mass_g),cup_mm:decimal(p.cup_mm),depth_mm:decimal(p.depth_mm),T_C:decimal(p.T_C),strokes:decimal(p.strokes),state},sample(a,da),b?sample(b,db):null);
 setSaved({signature,study:result});setT(0)
 }catch(e){setError(e instanceof Error?e.message:String(e))}}
 function sampleForm(side:string,m:Material,d:typeof empty,set:(v:typeof empty)=>void){return <article className="gl-sample"><h3>{side} · {m.name||'Смазка не выбрана'}</h3>
 <label className="field"><span>Партия / образец {side}</span><input maxLength={500} value={d.lot} onChange={e=>set({...d,lot:e.target.value})}/></label>
 <label className="field"><span>Источник измерений {side}</span><input maxLength={500} value={d.source} onChange={e=>set({...d,source:e.target.value})}/></label>
 <label className="field"><span>Измеренные ряды {side} · CSV</span><textarea rows={5} maxLength={100000} value={d.csv} onChange={e=>set({...d,csv:e.target.value})} placeholder="t; h1; h2; h3"/></label>
 </article>}
 const r=study?penetrationAt(study,t):[];
 return <section className="panel" data-testid="gl-penetrometer"><h2>Виртуальный пенетрометр · воспроизведение измерений</h2>
 <p className="notice">Без экспериментальных рядов результат недоступен. Паспортная пенетрация, NLGI и HB не используются для расчёта движения конуса. Метод не заменяет испытание.</p>
 <p>ISO 2137:2020 и ASTM D217 — эмпирическое определение консистенции. Для стандартного рабочего измерения ориентир: 25 °C, 60 двойных ходов, отсчёт в 5 с, три определения. Введите фактические условия, не предполагаемые значения. <a href="https://www.iso.org/standard/76989.html" target="_blank" rel="noreferrer">ISO 2137</a> · <a href="https://store.astm.org/d0217-21.html" target="_blank" rel="noreferrer">ASTM D217</a>.</p>
 <div className="actions">{states.map(([k,label])=><button type="button" key={k} aria-pressed={state===k} onClick={()=>setState(k)}>{label}</button>)}</div>
 <div className="fields">{fields.map(([k,label])=><label className="field" key={k}><span>{label}</span><input maxLength={500} value={p[k]} onChange={e=>setP({...p,[k]:e.target.value})}/></label>)}</div>
 <p>Одна и та же установка, геометрия, температура и подготовка для A/B. Только свободный конус без дополнительного усилия. CSV без заголовка: время в секундах и три независимых глубины в мм на общей временной сетке каждой смазки; разделитель «;». Начните с 0;0;0;0. Для 5 с желательно иметь фактическую строку на 5 с.</p>
 <div className="gl-pair">{sampleForm('A',a,da,setDa)}{b?sampleForm('B',b,db,setDb):<article className="gl-sample"><h3>Смазка B</h3><p>Для сравнения выберите вторую смазку в общем каталоге.</p></article>}</div>
 <button type="button" className="primary" data-testid="gl-pen-prepare" onClick={prepare}>Проверить и воспроизвести</button>
 {error&&<p role="alert" className="notice" data-testid="gl-pen-error">{error}</p>}
 {!study&&<p data-testid="gl-pen-blocked">{saved?'Входные данные изменены. Проверьте заново.':'Нет проверенных рядов: заполните условия, источник и три измерения.'}</p>}
 {study&&<div data-testid="gl-pen-result"><div className="actions"><button type="button" onClick={()=>{if(t>=max)setT(0);setPlay(v=>!v)}}>{play?'Пауза':'Воспроизвести'}</button><button type="button" onClick={()=>{setPlay(false);setT(0)}}>В начало</button><button type="button" disabled={max<5} onClick={()=>{setPlay(false);setT(5)}}>Отсчёт 5 с</button><button type="button" onClick={()=>download('tribolab-penetration-replay.json',JSON.stringify({study,time_s:t,readings:r},null,2),'application/json')}>Экспорт исходных рядов JSON</button></div>
 <label className="field"><span>Время, с · {f(t,2)} / {f(max)} (общий диапазон)</span><input type="range" min={0} max={max} step="any" value={t} aria-label="Время воспроизведения" onChange={e=>{setPlay(false);setT(Number(e.target.value))}}/></label>
 <p data-testid="gl-pen-time">{f(t,2)} с</p><div className="gl-pair">{r.map((v,i)=><Readout key={i} s={study.samples[i]} r={v} study={study}/>)}</div><p>Интерполяция выполняется только между измеренными точками. Экспорт — отдельный исследовательский файл, не утверждённый паспорт или архив L1.</p></div>}</section>
}
