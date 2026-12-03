import {useId,useState} from 'react';
import type {CalcInput} from './types';
type Feed='none'|'ring'|'side';
export function SnlFeed({assembly,adapter}:{assembly:CalcInput['assembly'];adapter:string|null}){
 const [mode,setMode]=useState<Feed>('none'), marker=useId();
 const ar=assembly?.preferred_route;
 const configured=ar==='ring'?'через наружное кольцо':ar==='side_left'?'боковая слева':ar==='side_right'?'боковая справа':'не задана';
 const ring='#1681a6',side='#b56622',ink='#29424f';
 const source='https://cdn.skfmediahub.skf.com/api/public/0901d196803969af/pdf_preview_medium/13186_1_EN_SKF_bearing_housings_and_roller_bearing_units_pdf_preview_medium.pdf#page=84';
 return <section data-testid="snl-feed" data-route={mode}>
  <h3>Откуда подаётся смазка</h3>
  <div className="actions">{([['none','Обе точки'],['ring','Через наружное кольцо'],['side','Сбоку']] as [Feed,string][]).map(([id,label])=><button type="button" key={id} aria-pressed={mode===id} onClick={()=>setMode(id)}>{label}</button>)}</div>
  <p>В карточке узла: <strong>{configured}</strong>. Переключение схемы не меняет карточку и расчёт.</p>
  <svg viewBox="0 0 640 286" style={{width:'100%',height:'auto',display:'block'}} role="img" aria-label="Осевой разрез SNL: центральная точка над наружным кольцом, смещённая точка рядом с торцом">
   <defs>
    <marker id={marker+'-c'} viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5 0 10z" fill={ring}/></marker>
    <marker id={marker+'-s'} viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5 0 10z" fill={side}/></marker>
   </defs>
   <rect x="1" y="1" width="638" height="284" rx="14" fill="#f3f7fa" stroke="#cfdae2"/>
   <path d="M105 151V106q0-12 15-12h24l21-18h37l7-9h49l7-7h53l7 7h66l7 9h43l22 18h23q16 0 16 13v44h-25v-27h-66v-18H222v18h-92v27z" fill="#8ca1ae" stroke={ink} strokeWidth="2"/>
   <path d="M105 178v37h76v14h248v-14h74v-37h-26v17h-68v14H221v-14h-91v-17z" fill="#a9b8c2" stroke={ink} strokeWidth="2"/>
   <path d="M220 107h188v14H220zm0 86h188v14H220z" fill="#5e7181" stroke={ink} strokeWidth="2"/>
   <path d="M234 146h161v10H234zm0 17h161v10H234z" fill="#aebbc4" stroke={ink} strokeWidth="2"/>
   <path d="M250 129q15-8 22 4l3 5q-12 11-27 4zM351 133q7-12 22-4l2 13q-15 7-27-4z" fill="#d0aa75" stroke="#664b2a" strokeWidth="2"/>
   <rect x="73" y="155" width="490" height="17" rx="4" fill="#758e9e" stroke={ink} strokeWidth="2"/>
   {adapter&&<path d="M156 138h30v17h-30zm0 34h30v16h-30z" fill="#bd9762" stroke="#664b2a" strokeWidth="2"/>}
   <path d="M66 163H571" fill="none" stroke="#e9f1f5" strokeDasharray="9 6" strokeWidth="1.7"/>
   <circle cx="289" cy="61" r="11" fill={ring} stroke="#fff" strokeWidth="2"/>
   <circle cx="431" cy="76" r="11" fill={side} stroke="#fff" strokeWidth="2"/>
   <text x="284" y="66" fill="white" fontSize="15" fontWeight="bold">1</text>
   <text x="427" y="81" fill="white" fontSize="15" fontWeight="bold">2</text>
   {mode==='ring'&&<path data-testid="snl-feed-ring" d="M289 85V113q0 12-6 15l-9 5" fill="none" stroke={ring} strokeWidth="4" strokeDasharray="6 4" markerEnd={'url(#'+marker+'-c)'}/>}
   {mode==='side'&&<path data-testid="snl-feed-side" d="M431 94v32q0 13-21 13h-17" fill="none" stroke={side} strokeWidth="4" strokeDasharray="6 4" markerEnd={'url(#'+marker+'-s)'}/>}
   <text x="35" y="37" fill={ring} fontSize="19" fontWeight="bold">1  Центральная</text><text x="386" y="37" fill={side} fontSize="19" fontWeight="bold">2  Смещённая</text>
   {adapter&&<text x="43" y="253" fill={ink} fontSize="17">Гайка втулки</text>}
   <text x="233" y="260" fill={ink} fontSize="17">Осевой разрез · не в масштабе</text>
  </svg>
  {mode==='ring'&&<p>Центральный вход → канавка и отверстия наружного кольца. Только если они есть на подшипнике и канавка совпадает с центральным входом.</p>}
  {mode==='side'&&<p>Смещённый вход → торец подшипника. {adapter?'Для показанного монтажа на втулке: со стороны, противоположной гайке. ':''}Способ выхода отработанной смазки зависит от исполнения корпуса и уплотнений.</p>}
  {mode==='none'&&<p>Цветом показаны два места на крышке: синее в центре, оранжевое со смещением вдоль вала. Выбери вариант, чтобы увидеть условное направление.</p>}
  <p className="muted">Это схема по каталогу, не подтверждение подключения на конкретном узле и не геометрия сверления. <a href={source} target="_blank" rel="noreferrer">SKF, рис. 11–14</a></p>
 </section>;
}
