import {QuickSection,QuickFlatContext} from './quick_sections';
import {useContext} from 'react';
import {needsSourceChart} from './source_chart_catalog';
import {useEffect,useRef,useState} from 'react';
import {LocaleNumber} from './focused_method';
import {rpc} from './api';
import {sensitivityAxes,defaultSweepRange,sweepRequests} from './sensitivity_model';
import type {SweepBase,SweepPoint,Axis} from './sensitivity_model';
import type {GuideSpec} from './method_guide';
import {engineeringUnit as u,decimal} from './engineering_fields';
const fmt=(n:number)=>decimal(n,4);
type Reply={method_id:string;scope:string;status:string;value:number|null;unit:string;basis:string;kind:string;notes:string[];production_approved:boolean;applicability_verified:boolean;report_compatible:boolean};
function Graph({points,axis,base}:{points:SweepPoint[];axis:Axis;base:SweepBase}){
 const valid=points.filter(p=>p.y!=null),ys=valid.map(p=>p.y!);if(!valid.length)return <p className="notice">В этом диапазоне нет допустимых численных точек.</p>;
 const x0=points[0].x,x1=points.at(-1)!.x;
 const min=Math.min(...ys),max=Math.max(...ys),padding=(max-min)*.08||Math.max(Math.abs(max)*.08,.000001),y0=Math.max(0,min-padding),y1=max+padding;
 const px=(v:number)=>67+(v-x0)/(x1-x0)*398,py=(v:number)=>164-(v-y0)/(y1-y0)*135;
 return <svg className="sensitivity-chart" viewBox="0 0 490 218" role="img" aria-label="Расчётные точки чувствительности">
 <title>Результат при изменении одного параметра</title>
 {Array.from({length:5},(_,i)=>{const v=y0+(y1-y0)*i/4;return <g key={i}><line x1="67" x2="465" y1={py(v)} y2={py(v)} stroke="#d3dfe5"/><text x="60" y={py(v)+4} textAnchor="end">{fmt(v)}</text></g>})}
 <path d="M67 24V164H465" fill="none" stroke="#718494"/>
 {points.map((p,i)=>{const prev=points[i-1];return prev?.y!=null&&p.y!=null?<line key={i} x1={px(prev.x)} y1={py(prev.y)} x2={px(p.x)} y2={py(p.y)} stroke="#167f83" strokeWidth="2" strokeDasharray="4 3"/>:null})}
 {points.map((p,i)=>p.y==null?<g key={i} stroke="#b6553d" strokeWidth="2"><path d={'M'+(px(p.x)-4)+' 171l8 8m-8 0l8 -8'}/><title>{fmt(p.x)}: {p.note||p.status}</title></g>:<circle key={i} cx={px(p.x)} cy={py(p.y)} r="3.8" fill="#167f83"><title>{fmt(p.x)} → {fmt(p.y)} {u(base.unit)}</title></circle>)}
 {[x0,(x0+x1)/2,x1].map((x,i)=><text key={i} x={px(x)} y="192" textAnchor={i===0?'start':i===2?'end':'middle'}>{fmt(x)}</text>)}
 <text x="67" y="13">Результат, {u(base.unit)||'—'}</text><text x="266" y="210" textAnchor="middle">{axis.label}{axis.unit?', '+u(axis.unit):''}</text>
 </svg>
}
function SweepControls({base,axes,teaching}:{base:SweepBase;axes:Axis[];teaching:boolean}){
 const [selected,setSelected]=useState(axes[0].section+':'+axes[0].key),[lo,setLo]=useState<number|null>(defaultSweepRange(axes[0])[0]),[hi,setHi]=useState<number|null>(defaultSweepRange(axes[0])[1]),[points,setPoints]=useState<SweepPoint[]>([]),[busy,setBusy]=useState(false),[error,setError]=useState('');
 const generation=useRef(0);useEffect(()=>()=>{generation.current++},[]);
 const axis=axes.find(a=>a.section+':'+a.key===selected)??axes[0];
 function reset(){generation.current++;setBusy(false);setPoints([]);setError('')}
 function choose(key:string){reset();const f=axes.find(a=>a.section+':'+a.key===key)!;setSelected(key);const [l,h]=defaultSweepRange(f);setLo(l);setHi(h)}
 async function run(){
  if(lo==null||hi==null||busy)return;reset();const token=generation.current;setBusy(true);
  try{
   const requests=sweepRequests(base,axis,lo,hi);const next:SweepPoint[]=[];
   for(const {x,request} of requests){
    if(token!==generation.current)return;
    const r=await rpc<Reply>('method.quick.calculate',request);
    if(token!==generation.current)return;
    if(r.method_id!==base.id||r.scope!=='formula_only'||r.production_approved!==false||r.applicability_verified!==false||r.report_compatible!==false||r.unit!==base.unit||r.basis!==base.basis||r.kind!==base.kind)throw Error('Несовместимый ответ ядра.');
    const y=r.status==='arithmetic'&&typeof r.value==='number'&&Number.isFinite(r.value)?r.value:null;
    next.push({x,y,status:r.status,note:y==null?r.notes.at(-1)??r.status:''});
   }
   if(token===generation.current)setPoints(next);
  }catch(e){if(token===generation.current)setError(String(e instanceof Error?e.message:e))}finally{if(token===generation.current)setBusy(false)}
 }
 return <div className="sensitivity-body"><p className="muted">{teaching?'Учебные исходные данные; изменяемые размеры условны и не являются каталожным рядом. ':'Рабочие исходные данные (копия); геометрия и свободные полости выбранного объекта не изменяются. '}Меняется один параметр, остальные, в том числе вручную считанные коэффициенты, остаются неизменными. Не оригинальная номограмма и не доказательство допустимости режима.</p>
 <label className="field"><span>Изменяемая величина</span><select aria-label="Параметр графика" value={selected} onChange={e=>choose(e.target.value)}>{axes.map(a=><option key={a.section+':'+a.key} value={a.section+':'+a.key}>{a.label}{a.unit?', '+u(a.unit):''}</option>)}</select></label>
 <div className="simple-fields"><LocaleNumber label="От" value={lo} min={axis.min} max={axis.max} onChange={v=>{reset();setLo(v)}}/><LocaleNumber label="До" value={hi} min={axis.min} max={axis.max} onChange={v=>{reset();setHi(v)}}/></div>
 <div className="actions"><button type="button" className="primary" disabled={busy||lo==null||hi==null||lo>=hi} onClick={()=>void run()}>{busy?'Расчёт точек…':'Построить график'}</button>{busy&&<button type="button" onClick={reset}>Отмена</button>}</div>
 {error&&<p className="notice" role="alert">{error}</p>}
 {points.length>0&&<div data-testid="sensitivity-result"><p className="muted">Допустимых точек: <b>{points.filter(p=>p.y!=null).length} / {points.length}</b>. Штриховая линия соединяет только соседние допустимые точки для ориентира; крестики — нет численного результата.</p><Graph points={points} axis={axis} base={base}/><QuickSection title={<>Таблица рассчитанных точек</>}><div className="tablewrap"><table><thead><tr><th>{axis.label}{axis.unit?', '+u(axis.unit):''}</th><th>Результат, {u(base.unit)}</th><th>Статус</th></tr></thead><tbody>{points.map((p,i)=><tr data-testid="sweep-point" data-status={p.status} key={i}><td>{fmt(p.x)}</td><td>{p.y==null?'—':fmt(p.y)}</td><td>{p.y==null?p.note||p.status:'По формуле'}</td></tr>)}</tbody></table></div></QuickSection></div>}
 </div>
}
export function Sensitivity({base,spec,teaching=false}:{base:SweepBase;spec:GuideSpec;teaching?:boolean}){
 const flat=useContext(QuickFlatContext);
 // The normal application must not substitute a synthetic sweep for any
 // source-dependent curve (including changes that invalidate a manual reading).
 if(flat&&teaching)return null;
 if(flat&&needsSourceChart(base.id))return <section className="reference-help dev72-sensitivity-note" data-testid="working-sensitivity"><p>Для этой методики график нужен из первоисточника. Оригинал — в разделе источника на этой же странице. Расчётный график не заменяет его.</p></section>;
 const axes=sensitivityAxes(spec,base,teaching);
 if(flat&&!axes.length)return <section className="reference-help dev72-sensitivity-note" data-testid="working-sensitivity"><p>График рабочего режима не предусмотрен. Размеры и полости фиксированы; для другого подшипника выберите его из каталога. Табличные коэффициенты не интерполируются.</p></section>;
 return <QuickSection className="reference-help sensitivity" data-testid={teaching?'teaching-sensitivity':'working-sensitivity'} title={<>{teaching?'Учебный график чувствительности (условные размеры)':'Расчётный анализ рабочего режима (не номограмма OEM)'}</>}>{axes.length?<SweepControls key={JSON.stringify(base)} base={base} axes={axes} teaching={teaching}/>:<p className="muted">{teaching?'Для этой карточки пока нет проверенной числовой оси.':'Для этой методики нет изменяемого рабочего параметра. Размеры и полости фиксированы; для другого подшипника выберите его из каталога. Условное изменение размеров доступно только в учебном примере.'} Ручные таблицы, дискретные категории и каталожные значения не интерполируются.</p>}</QuickSection>
}
