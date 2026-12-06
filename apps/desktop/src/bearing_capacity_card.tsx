import {useEffect,useState} from 'react';
import {rpc} from './api';
import {bearingCapacityEvidence,bearingCapacityForInput} from './bearing_capacity_evidence';
import type {CapacityGeometry,CapacityFit} from './bearing_capacity_evidence';
import type {ReferenceRow} from './types';
import {decimal} from './engineering_fields';
type Reply={method_id:string;scope:string;status:string;unit:string;value:number|null;production_approved:boolean;notes:string[]};
export function BearingCapacityCard({selected,references,geometry,fit,disabled,onApply}:{selected:ReferenceRow|null;references:readonly ReferenceRow[];geometry:CapacityGeometry;fit?:CapacityFit;disabled:boolean;onApply?:(v:number,source:string)=>void}){
 const row=bearingCapacityEvidence(selected,references,geometry,fit);
 const [answer,setAnswer]=useState<{key:string;value:number|null;error?:string}|null>(null);
 const key=row?JSON.stringify([row.id,row.mass_kg,geometry.bore_mm,geometry.outer_mm,geometry.width_mm,row.source_url]):'';
 useEffect(()=>{
  let alive=true;
  if(!row||disabled)return;
  void rpc<Reply>('method.quick.calculate',{id:'Q-SKF-VOL',shared:{bore_mm:geometry.bore_mm,outer_mm:geometry.outer_mm,width_mm:geometry.width_mm},params:{mass_kg:row.mass_kg}}).then(r=>{
   if(r.method_id!=='Q-SKF-VOL'||r.scope!=='formula_only'||r.status!=='arithmetic'||r.unit!=='cm3'||r.production_approved!==false||r.value==null||!Number.isFinite(r.value)||r.value<=0)throw Error(r.notes?.join('; ')||'Оценка неприменима');
   if(alive)setAnswer({key,value:r.value});
  }).catch(e=>{if(alive)setAnswer({key,value:null,error:String(e instanceof Error?e.message:e)})});
  return()=>{alive=false};
 },[key,disabled]);
 const current=key&&answer?.key===key?answer:null;
 const value=current?.value??null;
 return <section className="bearing-capacity-card" data-testid="bearing-capacity-card" data-capacity-cm3={value??''}><h4>Свободное пространство подшипника</h4>
 {row?<><div className="bearing-capacity-metric"><strong>{value==null?'—':decimal(value,2)+' см³'}</strong><span>Оценка SKF · не измеренный объём</span></div><p>{row.manufacturer} {row.designation} · масса {decimal(row.mass_kg!,3)} кг · {geometry.bore_mm} × {geometry.outer_mm} × {geometry.width_mm} мм</p><p>Размеры, масса и металлический сепаратор подтверждены для одного исполнения. Использован номинальный d; фаски, конусность и различия внутренней конструкции отдельно не моделируются.</p><p><a href={row.source_url} target="_blank" rel="noopener noreferrer">Карточка производителя ↗</a>{row.capacity_evidence_url&&<> · <a href={row.capacity_evidence_url} target="_blank" rel="noopener noreferrer">Спецификация сепаратора ↗</a></>}</p><small>{row.source_locator}</small>{current?.error&&<p className="notice">{current.error}</p>}{onApply&&value!=null&&<button type="button" disabled={disabled} onClick={()=>onApply(bearingCapacityForInput(value),'Оценка SKF (металлический сепаратор); '+row.manufacturer+' '+row.designation+'; d/D/B='+geometry.bore_mm+'/'+geometry.outer_mm+'/'+geometry.width_mm+' мм; M='+row.mass_kg+' кг; '+row.source_url+(row.capacity_evidence_url?'; '+row.capacity_evidence_url:'')+'. Приближённый объём по номинальному d; подставлено '+decimal(bearingCapacityForInput(value),2)+' см³.')}>Подставить оценку в методику</button>}</>:<p>{fit&&(fit.construction!=='open'||fit.metalCage==='no')?'Указанное исполнение не подтверждает применимость оценки для открытого подшипника с металлическим сепаратором. ':''}Для автоматической оценки нужна точная карточка открытого подшипника с каталожной массой и металлическим сепаратором. Одних d/D/B недостаточно. Для других исполнений используйте подтверждённый объём.</p>}
 <small>Это вместимость, не фактическое количество смазки и не норма заполнения.</small></section>
}
