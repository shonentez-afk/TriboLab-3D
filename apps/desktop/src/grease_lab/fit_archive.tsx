import {useEffect,useRef,useState} from 'react';
import {rpc} from '../api';
import type {StudyContext} from './bridge';
import {sameMaterial} from './fit_evidence';
import type {FitBank,FitEvidence,FitSelection,FitSide,FitSlot} from './fit_evidence';
type Material=StudyContext['material'];
type Row={id:string;name:string;created:string;digest:string;material_digest:string;temperature_C:number;source:string;points:number;rmse_Pa:number};
type Loaded={evidence:FitEvidence;digest:string};
type Props={context:StudyContext;second:Material|null;bank:FitBank;onFit:(side:FitSide,slot:FitSlot,e:FitSelection)=>void};
function ArchiveRows({material,side,bank,onFit}:{material:Material;side:FitSide;bank:FitBank;onFit:Props['onFit']}){
 const [rows,setRows]=useState<Row[]>([]),[busy,setBusy]=useState(false),[error,setError]=useState(''),[message,setMessage]=useState('');
 const alive=useRef(false),lock=useRef(false),currentBank=useRef(bank);
 currentBank.current=bank;
 useEffect(()=>{alive.current=true;return()=>{alive.current=false}},[]);
 async function act(fn:()=>Promise<void>){if(lock.current)return;lock.current=true;setBusy(true);setError('');setMessage('');try{await fn()}catch(e){if(alive.current)setError(e instanceof Error?e.message:String(e))}finally{lock.current=false;if(alive.current)setBusy(false)}}
 async function refresh(){const v=await rpc<Row[]>('grease.fit.find',{material});if(alive.current)setRows(v)}
 useEffect(()=>{void act(refresh)},[]);
 function save(slot:FitSlot){void act(async()=>{const v=bank[side][slot];if(!v||!sameMaterial(v.material,material))throw Error('Набор относится к другой карточке.');
  const {archive_digest:_,...evidence}=v;const row=await rpc<Row>('grease.fit.save',{evidence});
  if(!alive.current)return;if(currentBank.current[side][slot]===v)onFit(side,slot,{...evidence,archive_digest:row.digest});
  setMessage('Набор сохранён · SHA-256 '+row.digest);await refresh();
 })}
 function apply(row:Row,slot:FitSlot){void act(async()=>{const previous=currentBank.current[side][slot];const v=await rpc<Loaded>('grease.fit.load',{id:row.id,material});
  if(!alive.current)return;if(!sameMaterial(v.evidence.material,material)||row.digest!==v.digest)throw Error('Снимок набора не совпадает');
  if(currentBank.current[side][slot]!==previous)throw Error('Пока шла загрузка, набор в выбранной ячейке изменён. Повторите выбор.');
  onFit(side,slot,{...v.evidence,archive_digest:v.digest});setMessage('Набор загружен в '+side+' · '+(slot==='a'?'T₁':'T₂')+'; паспорт не изменён');
 })}
 return <div data-testid="gl-fit-archive-rows">
 <p>Материал {side}: <b>{material.name}</b>. Связь по точному содержимому карточки (включая источник), не только по названию. Изменённый паспорт требует нового набора или явной инженерной проверки.</p>
 <div className="actions">{(['a','b'] as const).map(slot=><button type="button" key={slot} data-testid={'gl-fit-save-'+slot} disabled={busy||!bank[side][slot]||!sameMaterial(bank[side][slot]!.material,material)} onClick={()=>save(slot)}>Сохранить {slot==='a'?'T₁':'T₂'}</button>)}<button type="button" disabled={busy} onClick={()=>void act(refresh)}>Обновить</button></div>
 {error&&<p role="alert" className="notice">{error}</p>}{message&&<p data-testid="gl-fit-archive-message">{message}</p>}
 {!rows.length&&!busy&&<p>Для этого снимка материала нет сохранённых наборов.</p>}
 <div className="gl-archive">{rows.map(row=><article className="archive" key={row.id} data-testid="gl-fit-row" data-temperature={row.temperature_C}>
 <div><b>{row.temperature_C} °C · {row.points} точек</b><small>{row.source} · RMSE {row.rmse_Pa.toPrecision(4)} Па</small><small>{row.created} · SHA-256 {row.digest.slice(0,12)}</small></div>
 <div className="actions">{(['a','b'] as const).map(slot=><button type="button" key={slot} data-testid={'gl-fit-load-'+slot} disabled={busy} onClick={()=>apply(row,slot)}>В {side} · {slot==='a'?'T₁':'T₂'}</button>)}</div></article>)}</div>
 </div>
}
export function FitArchive({context,second,bank,onFit}:Props){
 const [side,setSide]=useState<FitSide>('A');
 const material=side==='A'?context.material:second;
 return <section className="gl-source" data-testid="gl-fit-archive"><h4>Архив экспериментальной реологии</h4>
 <p>Сохраняются исходные точки, температура, источник, коэффициенты и невязка. Контроль RMSE и SHA-256 не является подтверждением измерений. Сохранённые наборы входят в общую резервную копию.</p>
 <div className="actions">{(['A','B'] as const).map(s=><button type="button" key={s} aria-pressed={side===s} onClick={()=>setSide(s)}>Архив {s}</button>)}</div>
 {material?.name.trim()?<ArchiveRows key={side+JSON.stringify(material)} material={material} side={side} bank={bank} onFit={onFit}/>:<p>Выберите конкретную смазку для этого образца.</p>}</section>
}
