import {QuickSection} from './quick_sections';
import {useState} from 'react';
import {LocaleNumber} from './focused_method';
type Segment={diameter:number|null;shaft:number|null;length:number|null;other:number|null};
export type HousingEstimateSegment=Segment;
// A cylindrical annular segment outside the bearing envelope. Not a generic
// model of a cast housing; never use external catalogue dimensions here.
export function housingSegmentVolume(s:Segment):number|null{
 const {diameter:D,shaft:d,length:L,other:v}=s;
 if(D==null||d==null||L==null||v==null||![D,d,L,v].every(Number.isFinite)||D<=d||d<0||L<=0||v<0||D>6000||L>10000)return null;
 const result=Math.PI*L*(D*D-d*d)/4000-v;
 return Number.isFinite(result)&&result>=0?result:null;
}
const blank=():Segment=>({diameter:null,shaft:null,length:null,other:null});
const fmt=(n:number)=>n.toLocaleString('ru-RU',{maximumFractionDigits:3});
export function HousingVolumeAssistant({onApply,onInvalidate}:{onApply:(v:number,source:string)=>void;onInvalidate:()=>void}){
 const [segments,setSegments]=useState<Segment[]>([blank()]),[confirmed,setConfirmed]=useState(false),[applied,setApplied]=useState(false);
 const vols=segments.map(housingSegmentVolume),valid=vols.every(v=>v!=null);
 const total=valid?vols.reduce<number>((sum,v)=>sum+(v??0),0):null;
 function edited(next:Segment[]){setSegments(next);setConfirmed(false);if(applied){onInvalidate();setApplied(false)}}
 function change(i:number,k:keyof Segment,v:number|null){edited(segments.map((s,j)=>j===i?{...s,[k]:v}:s))}
 return <QuickSection className="reference-help" data-testid="housing-volume-assistant" title={<>Оценить свободную полость корпуса по внутренним размерам</>}>
 <p className="muted">Только непересекающиеся цилиндрические участки вне подшипника. Измерьте внутренний диаметр и длину полости. Вычтите вал, втулки, кольца и другие занимающие пространство детали, не учтённые ранее. Для сложной отливки это приближение, не OEM-объём.</p>
 <p className="simple-formula">V = Σ [π L (Dвн² − dвала²) / 4000 − Vдеталей], см³</p>
 {segments.map((s,i)=><div className="housing-segment" key={i}><div className="sectionhead"><b>Участок {i+1}</b>{segments.length>1&&<button type="button" onClick={()=>edited(segments.filter((_,j)=>j!==i))}>Удалить</button>}</div><fieldset className="simple-fields">
 <LocaleNumber label={'Участок '+(i+1)+': внутренний диаметр, мм'} value={s.diameter} min={.000001} onChange={v=>change(i,'diameter',v)}/>
 <LocaleNumber label={'Участок '+(i+1)+': диаметр вала, мм'} value={s.shaft} min={0} onChange={v=>change(i,'shaft',v)}/>
 <LocaleNumber label={'Участок '+(i+1)+': длина полости, мм'} value={s.length} min={.000001} onChange={v=>change(i,'length',v)}/>
 <LocaleNumber label={'Участок '+(i+1)+': прочие детали, см³ (0 если нет)'} value={s.other} min={0} onChange={v=>change(i,'other',v)}/>
 </fieldset><p>Свободное пространство: {vols[i]==null?'уточните размеры':fmt(vols[i]!)+' см³'}</p></div>)}
 <button type="button" disabled={segments.length>=8} onClick={()=>edited([...segments,blank()])}>Добавить участок</button>
 <label className="confirm"><input type="checkbox" checked={confirmed} onChange={e=>{setConfirmed(e.target.checked);if(!e.target.checked&&applied){onInvalidate();setApplied(false)}}}/>Введены внутренние размеры непересекающихся полостей вне подшипника; все детали вычтены</label>
 <p><b>Суммарная оценка:</b> {total==null?'—':fmt(total)+' см³'}</p>
 <button type="button" disabled={!confirmed||total==null||total<=0} onClick={()=>{if(total==null||!confirmed||total<=0)return;onApply(total,'Оценка цилиндрических внутренних участков вне подшипника: '+segments.map((s,i)=>'№'+(i+1)+' Dвн='+s.diameter+' мм; dвала='+s.shaft+' мм; L='+s.length+' мм; детали='+s.other+' см³').join(' | ')+'; условная геометрическая оценка, не измеренный объём.');setApplied(true)}}>Рассчитать и подставить объём корпуса</button>
 </QuickSection>
}
