import {useEffect,useState} from 'react';
import type {CalcInput,Method,Selection,Result} from './types';
import {rpc} from './api';

export type PreviewCheck={state:'known'|'missing'|'incompatible'|'blocked';reason:string;target:'node'|'grease'|'method'|null;field:string|null};
export type NKErow={key:string;family:string;series:string;a:number;b:number};
export type MethodGuide={checks:Record<string,PreviewCheck>;nke_rows:NKErow[];nke_expected:string|null;scope:'common_only';approved:false};
export const previewLabels:Record<PreviewCheck['state'],string>={known:'Известные условия пройдены',missing:'Нужно уточнить',incompatible:'Не подходит по проверенному условию',blocked:'Источник не подтверждён'};
export const previewOrder:Record<PreviewCheck['state'],number>={known:0,missing:1,incompatible:2,blocked:3};
export function useMethodGuide(input:CalcInput,enabled:boolean){
 const key=JSON.stringify(input);
 const [data,setData]=useState<{key:string;value:MethodGuide}|null>(null),[error,setError]=useState<{key:string;message:string}|null>(null);
 useEffect(()=>{
   if(!enabled)return;
   let current=true;
   const timer=window.setTimeout(()=>{void rpc<MethodGuide>('method.preview',input).then(value=>{if(current){setData({key,value});setError(null)}}).catch(e=>{if(current)setError({key,message:String(e instanceof Error?e.message:e)})})},140);
   return ()=>{current=false;window.clearTimeout(timer)};
 },[key,enabled]);
 return {guide:enabled&&data?.key===key?data.value:null,error:enabled&&error?.key===key?error.message:''};
}
const families:Record<string,string>={ball:'Радиальный шариковый',angular:'Радиально-упорный шариковый',self_aligning:'Самоустанавливающийся шариковый',cylindrical:'Цилиндрический роликовый',spherical:'Сферический роликовый',tapered:'Конический роликовый'};
export function nkeLabel(key:string){const [family,...series]=key.split(':');return (families[family]??family)+' · серия '+series.join(':').replaceAll('/',' / ')}
export function NKEChooser({options,value,guide,onChange,disabled}:{options:string[];value:string;guide:MethodGuide|null;onChange:(value:string)=>void;disabled:boolean}){
 const rows=guide?.nke_rows??[],expected=guide?.nke_expected;
 const [all,setAll]=useState(false);
 const family=(expected??value).split(':')[0];
 const shown=all||!family?rows:rows.filter(r=>r.family===family||r.key===value);
 return <div data-testid="nke-table"><label className="field"><span>Серия по таблице NKE 9.5</span><select aria-label="Серия по таблице NKE 9.5" value={value} onChange={e=>onChange(e.target.value)} disabled={disabled}><option value="">Выберите строку…</option>{options.map(key=><option key={key} value={key}>{nkeLabel(key)}</option>)}</select></label>
 {guide&&<><p className="muted">{expected?'По основному обозначению распознана строка: '+nkeLabel(expected)+'. Выбор выполняется явно.':'Точная серия не распознана; требуется подтверждение исполнения.'}</p>{value&&expected&&value!==expected&&<p className="notice" data-testid="nke-row-conflict">Выбранная строка не соответствует распознанному обозначению. Ядро не разрешит штатный результат.</p>}
 <div className="tablewrap"><table className="nke-rows"><thead><tr><th>Тип и серия</th><th>a</th><th>b</th><th>Строка</th></tr></thead><tbody>{shown.map(row=><tr key={row.key} className={row.key===value?'selected-nke':''} data-testid="nke-coefficient-row" data-row={row.key} data-selected={String(row.key===value)}><td>{nkeLabel(row.key)}{row.key===expected&&<small> · распознана</small>}</td><td>{row.a}</td><td>{row.b}</td><td><button type="button" disabled={disabled} onClick={()=>onChange(row.key)}>{row.key===value?'Выбрана':'Выбрать'}</button></td></tr>)}</tbody></table></div>
 {family&&<button type="button" onClick={()=>setAll(v=>!v)}>{all?'Только распознанный / выбранный тип':'Все строки таблицы 9.5'}</button>}
 <p className="muted">Коэффициенты a и b получены из текущей реализации таблицы 9.5, не из таблицы 9.4. Интерполяции нет. d в мм, n в об/мин, t в ч; статус первоисточника не изменён.</p></>}
 </div>
}
function parseDecimal(s:string){
 const t=s.trim();
 if(!/^[+-]?(?:\d+(?:[.,]\d*)?|[.,]\d+)(?:[eE][+-]?\d+)?$/.test(t))return null;
 const n=Number(t.replace(',','.'));return Number.isFinite(n)?n:null;
}
export function LocaleNumber({label,value,min,max,onChange,hint,displayLabel,unitSuffix}:{label:string;value:number|null;min?:number;max?:number;onChange:(v:number|null)=>void;hint?:string;displayLabel?:string;unitSuffix?:string}){
 const [text,setText]=useState(value==null?'':String(value));
 const parsed=parseDecimal(text);
 useEffect(()=>{if(parseDecimal(text)!==value)setText(value==null?'':String(value))},[value]);
 const invalid=(!!text.trim()&&parsed==null)||(parsed!=null&&((min!=null&&parsed<min)||(max!=null&&parsed>max)));
 const control=<input aria-label={label} type="text" inputMode="decimal" value={text} aria-invalid={invalid} onChange={e=>{setText(e.target.value);onChange(parseDecimal(e.target.value))}}/>;
 return <label className="field"><span>{displayLabel??label}</span>{unitSuffix?<span className="dev110-unit-field">{control}<small aria-hidden="true">{unitSuffix}</small></span>:control}{hint&&<small className="muted">{hint}</small>}{invalid&&<small className="field-error">{parsed==null?'Введите число (допустимы точка или запятая).':`${label}: ${min!=null?'не менее '+min:''}${min!=null&&max!=null?' и ':''}${max!=null?'не более '+max:''}.`}</small>}</label>
}
type SymbolRow={symbol:string;value:number|null;unit:string;meaning:string;origin:string};
export function FormulaExplanation({method:m,input,selection,result,guide,snapshot}:{method:Method;input:CalcInput;selection:Selection;result?:Result;guide:MethodGuide|null;snapshot:boolean}){
 const b=input.bearing,g=input.grease,p=selection.params;
 const num=(v:unknown)=>typeof v==='number'&&Number.isFinite(v)?v:null;
 const display=(v:number|null)=>v==null?'Не задано':v.toLocaleString('ru-RU',{maximumFractionDigits:8});
 const trace=Object.assign({},...(result?.trace??[]));
 let rows:SymbolRow[]=[],expression='',direct=true;
 if(!snapshot&&['Q-SKF-SIDE','Q-SKF-RING','Q-SKF-SEALED-SRB'].includes(m.id)){
   const match=m.formula.match(/^G=(\d+(?:\.\d+)?)\s*D\s*B$/);
   const k=num(trace.k)??(match?Number(match[1]):null);
   rows=[{symbol:'D',value:b.outer_mm,unit:'мм',meaning:'Наружный диаметр подшипника',origin:'Карточка узла · '+b.reference},{symbol:'B',value:b.width_mm,unit:'мм ('+b.width_kind+')',meaning:'Ширина подшипника по карточке',origin:'Карточка узла · '+b.reference},{symbol:'k',value:k,unit:'г/мм²',meaning:'Постоянный коэффициент именно этого исполнения и пути',origin:'Формула карточки '+m.id+' · '+m.source_location}];
   expression='G = '+display(k)+' × '+display(b.outer_mm)+' × '+display(b.width_mm);
 }else if(!snapshot&&['Q-FILL','Q-RENEW'].includes(m.id)){
   const fraction=num(p.fraction),capacity=num(p.capacity);
   rows=[{symbol:'ρ',value:g.density,unit:'г/см³',meaning:'Плотность фактической смазки',origin:'Карточка материала · '+g.reference},{symbol:'V',value:capacity,unit:'см³',meaning:'Обоснованный свободный объём',origin:'Параметр метода, ручной ввод; не внешние габариты'},{symbol:'φ',value:fraction==null?null:fraction/100,unit:'1',meaning:'Доля заполнения: введённые проценты / 100',origin:'Параметр fraction; выбранная пользователем доля'}];
   expression='G = '+display(g.density)+' × '+display(capacity)+' × ('+display(fraction)+' / 100)';
 }else if(!snapshot&&m.id.startsWith('T-NKE-')){
   const row=guide?.nke_rows.find(r=>r.key===p.series);
   rows=[{symbol:'a',value:row?.a??num(trace.a),unit:'эмпир.',meaning:'Первый коэффициент строки 9.5',origin:'Строка '+(typeof p.series==='string'&&p.series?nkeLabel(p.series):'не выбрана')},{symbol:'b',value:row?.b??num(trace.b),unit:'эмпир.',meaning:'Второй коэффициент строки 9.5',origin:'Та же строка 9.5; без интерполяции'},{symbol:'d',value:b.bore_mm,unit:'мм',meaning:'Диаметр отверстия подшипника, не диаметр вала',origin:'Карточка узла · '+b.reference},{symbol:'n',value:input.rpm,unit:'об/мин',meaning:'Рабочая скорость',origin:'Смазка и режим'}];
   expression='tₙ = '+display(row?.a??num(trace.a))+' × 10⁶ / ('+display(input.rpm)+' × √'+display(b.bore_mm)+') − '+display(row?.b??num(trace.b))+' × '+display(b.bore_mm);
   if(m.id==='T-NKE-INITIAL'){
     direct=false;
     rows.push({symbol:'Начальная доля',value:num(p.initial_fraction),unit:'1',meaning:'Доля базового ресурса',origin:'Ручной выбор в разрешённом диапазоне'},{symbol:'F_env',value:num(p.environment_factor),unit:'1',meaning:'Дополнительная поправка',origin:'Введённое основание: '+String(p.reading_ref??'не задано')},{symbol:'T',value:input.temperature_c,unit:'°C',meaning:'Рабочая температура',origin:'Смазка и режим'},{symbol:'F_T',value:num(trace.F_T),unit:'1',meaning:'Температурная поправка',origin:'Фактический шаг ядра после расчёта'},{symbol:'tₙ',value:num(trace.base_hours),unit:'ч',meaning:'Базовая оценка ресурса',origin:'Фактический промежуточный результат ядра'});
   }
 }
 return <details className="formula-explanation" data-testid="formula-explanation"><summary>Подстановка, единицы и происхождение коэффициентов</summary>
 {snapshot?<p className="muted">Исторический паспорт: отображаются исходная формула и фактические сохранённые шаги. Современная карточка не меняет историческую ревизию.</p>:rows.length?<><p className="formula" data-testid="formula-substitution">{expression}{direct&&result?.value!=null?' → '+display(result.value)+' '+result.unit:''}</p>{m.id==='T-NKE-INITIAL'&&<p className="formula">t = tₙ × начальная доля × F_T × F_env{result?.value!=null?' → '+display(result.value)+' '+result.unit:''}</p>}<div className="tablewrap"><table><thead><tr><th>Символ</th><th>Значение / единица</th><th>Смысл</th><th>Происхождение</th></tr></thead><tbody>{rows.map(row=><tr key={row.symbol}><td>{row.symbol}</td><td>{display(row.value)} {row.unit}</td><td>{row.meaning}</td><td>{row.origin||'Источник требуется'}</td></tr>)}</tbody></table></div></>:<p className="muted">Для этой карточки пока нет проверенной расшифровки каждого символа. Ниже — поля реестра и точные шаги ядра; неизвестные единицы и происхождение не додумываются.</p>}
 {result&&<div data-testid="actual-method-trace"><h4>Фактические шаги из паспорта</h4>{result.trace.length?result.trace.map((step,i)=><div className="tablewrap" key={i}><table><thead><tr><th>Параметр шага {i+1}</th><th>Значение</th></tr></thead><tbody>{Object.entries(step).map(([k,v])=><tr key={k}><td>{k}</td><td>{typeof v==='number'?display(v):typeof v==='string'?v:JSON.stringify(v)}</td></tr>)}</tbody></table></div>):<p>Численный шаг не получен.</p>}</div>}
 </details>
}
