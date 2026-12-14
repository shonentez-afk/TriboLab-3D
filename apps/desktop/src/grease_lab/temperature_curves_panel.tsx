import {useState} from 'react';
import {optionalDecimal} from './practical_screen.mjs';
import {curveKeys,curveFields,curveMaxRows,temperatureCurveDemo as demo,temperatureCurves} from './temperature_curves.mjs';
import type {CurveKey,CurveFieldKey,CurveMetric,CurveSeries,CurveValue,CurveKind} from './temperature_curves.mjs';

type PointKey='T'|CurveKey;
type SettingsKey='Tq'|'T1'|'T2'|'L'|'A'|'mass';
type RawRow=Record<PointKey,string>;
const blankRow=():RawRow=>({T:'',k:'',cp:'',rho:''});
const blankSettings=():Record<SettingsKey,string>=>({Tq:'',T1:'',T2:'',L:'',A:'',mass:''});
const label:Record<CurveKey,string>={k:'Теплопроводность k',cp:'Удельная теплоёмкость cₚ',rho:'Плотность ρ'};
const unit:Record<CurveKey,string>={k:'Вт/(м·К)',cp:'Дж/(кг·К)',rho:'кг/м³'};
const status:Record<CurveKind,string>={point:'Введённая точка',interpolated:'Линейная оценка',unidentified:'Укажите образец и документ',missing:'Нет точек этого свойства',invalid:'Исправьте число или температуру в строке',duplicate:'Повтор температуры для этого свойства',temperature_missing:'Укажите допустимую температуру',outside:'Вне диапазона точек; экстраполяции нет',interpolation_disabled:'Нужно разрешить линейную интерполяцию',integrated:'Интеграл кусочно-линейной оценки',zero:'Равные температуры'};
const fmt=(n:number|null)=>n===null?'—':n!==0&&Math.abs(n)<1e-6?n.toExponential(3).replace('.',','):n.toLocaleString('ru-RU',{maximumFractionDigits:8});
const parse=(key:CurveFieldKey,raw:string)=>optionalDecimal(raw,curveFields[key].min,curveFields[key].max);
const number=(key:CurveFieldKey,raw:string)=>{const p=parse(key,raw);return p.issue?NaN:p.value};
const metricText:Record<CurveMetric,[string,string,string]>={capacity_volume:['Объёмная теплоёмкость','Дж/(м³·К)','ρ(T) · cₚ(T)'],diffusivity:['Температуропроводность','мм²/с','k(T)/(ρ(T)·cₚ(T))'],portion_volume:['Объём порции при выбранной T','см³','m/ρ(T)'],delta:['Разность температур T₁ − T₂','К','T₁ − T₂'],effective_k:['Средняя k по интервалу','Вт/(м·К)','∫k(T)dT / ΔT'],flux:['Плотность теплового потока 1 → 2','Вт/м²','∫k(T)dT / L'],power:['Тепловой поток через слой','Вт','q″ · A'],specific_energy:['Удельное изменение энтальпии','Дж/кг','∫cₚ(T)dT'],energy:['Энергия нагрева / охлаждения порции','Дж','m · ∫cₚ(T)dT']};

function CurvePlot({kind,series,query,T,interpolate}:{kind:CurveKey;series:CurveSeries;query:CurveValue;T:number|null;interpolate:boolean}){
 const p=series.points;
 if(!p.length)return <p className="muted">{series.state==='ready'?'Нет точек для графика':status[series.state]}</p>;
 const x0=p[0].T,x1=p.at(-1)!.T,min=Math.min(...p.map(v=>v.value)),max=Math.max(...p.map(v=>v.value));
 const x=(t:number)=>38+(x1===x0 ? .5 : (t-x0)/(x1-x0))*224;
 const y=(v:number)=>16+(max===min ? .5 : (max-v)/(max-min))*82;
 return <figure className="gl-conduction-figure" data-testid={'curve-plot-'+kind}>
 <svg viewBox="0 0 300 130" role="img" aria-label={'Введённые точки '+label[kind]}>
 <path d="M38 10 V102 H268" stroke="#718691" fill="none"/>
 {interpolate&&p.length>1&&<polyline points={p.map(v=>x(v.T)+','+y(v.value)).join(' ')} stroke="#087e87" strokeWidth="2" strokeDasharray="5 3" fill="none"/>}
 {p.map(v=><circle key={v.T} cx={x(v.T)} cy={y(v.value)} r="3.5" fill="#087e87"/>)}
 {query.value!==null&&T!==null&&<circle cx={x(T)} cy={y(query.value)} r="5.5" fill="none" stroke="#1b507e" strokeWidth="2"/>}
 <text x="38" y="118" fontSize="10" textAnchor="start" fill="#435760">{fmt(x0)} °C</text>
 {x0!==x1&&<text x="262" y="118" textAnchor="end" fontSize="10" fill="#435760">{fmt(x1)} °C</text>}
 </svg><figcaption>{fmt(min)} … {fmt(max)} {unit[kind]}. Точки — введённые данные; пунктир — условная интерполяция; кольцо — выбранная T.</figcaption></figure>
}
export function TemperatureCurvesPanel(){
 const [material,setMaterial]=useState(''),[source,setSource]=useState(''),[interpolate,setInterpolate]=useState(false);
 const [rows,setRows]=useState<RawRow[]>(()=>[blankRow(),blankRow(),blankRow()]);
 const [settings,setSettings]=useState(blankSettings);
 const identified=!!material.trim()&&!!source.trim();
 const parsedRows=rows.map(row=>({T:number('T',row.T),k:number('k',row.k),cp:number('cp',row.cp),rho:number('rho',row.rho)}));
 const inputs=Object.fromEntries(Object.entries(settings).map(([k,v])=>[k,number(k as SettingsKey,v)])) as Record<SettingsKey,number|null>;
 const r=temperatureCurves({material,source,interpolate,rows:parsedRows,...inputs});
 function resetData(){setRows([blankRow(),blankRow(),blankRow()]);setInterpolate(false)}
 function identity(k:'material'|'source',v:string){if(k==='material')setMaterial(v);else setSource(v);resetData()}
 function clear(){setMaterial('');setSource('');resetData();setSettings(blankSettings())}
 function example(){
  setMaterial(demo.material);setSource(demo.source);setInterpolate(true);
  setRows(demo.rows.map(row=>({T:String(row.T),k:String(row.k),cp:String(row.cp),rho:String(row.rho)})));
  setSettings({Tq:String(demo.Tq),T1:String(demo.T1),T2:String(demo.T2),L:String(demo.L),A:String(demo.A),mass:String(demo.mass)});
 }
 function field(k:SettingsKey,title?:string){
  const p=parse(k,settings[k]);
  return <label className="field" key={k}><span>{title??curveFields[k].label}</span><input inputMode="decimal" maxLength={60} data-testid={'curve-input-'+k} aria-invalid={!!p.issue} value={settings[k]} onChange={e=>setSettings(old=>({...old,[k]:e.target.value}))}/>{p.issue&&<small role="alert">{p.issue}</small>}</label>
 }
 function metric(k:CurveMetric){
  const [name,u,formula]=metricText[k],value=r.metrics[k];
  return <div key={k} className="gl-practical-value" data-testid={'curve-metric-'+k} data-state={value===null?'unavailable':'ready'}><small>{name}</small><b data-testid={'curve-value-'+k} data-value={value===null?'':String(value)}>{fmt(value)}{value===null?'':' '+u}</b><small>{formula}</small></div>
 }
 return <section className="panel gl-practical gl-conduction gl-temperature-curves" data-testid="gl-temperature-curves" data-scope={r.scope}>
 <small className="eyebrow">ИССЛЕДОВАТЕЛЬСКИЙ РЕЖИМ · СВОИ ДАННЫЕ</small><h2>Свойства смазки при разных температурах</h2>
 <p className="notice">Один образец, один набор сопоставимых испытаний. Линейная интерполяция — допущение, а не измерение. Нет экстраполяции, фазовых переходов, движения или прогноза нагрева подшипника. Данные не переносятся в каталог, A/B, L1/L2 или паспорт.</p>
 <div className="actions"><button type="button" data-testid="curve-demo" onClick={example}>Заполнить учебный пример</button><button type="button" data-testid="curve-clear" onClick={clear}>Очистить</button></div>
 {source===demo.source&&<p className="notice" data-testid="curve-demo-notice">Учебные точки, не свойства коммерческой смазки и не результаты испытаний.</p>}
 <div className="gl-practical-task"><h3>1. Один образец и источник</h3><div className="fields"><label className="field"><span>Материал / образец / партия</span><input data-testid="curve-material" maxLength={200} value={material} onChange={e=>identity('material',e.target.value)}/></label><label className="field"><span>Документ, редакция, условия испытаний</span><textarea rows={2} maxLength={1000} data-testid="curve-source" value={source} onChange={e=>identity('source',e.target.value)}/></label></div><p>Укажите источник для всех введённых свойств, включая метод испытаний и состояние образца. Не смешивайте плотность базового масла и смазки. Смена образца или документа очищает точки.</p></div>
 <div className="gl-practical-task"><h3>2. Температурные точки</h3><p>Введите значения из протокола или документа. Если одно свойство неизвестно, оставьте его пустым. Для каждой кривой нужны разные температуры; промежутки допускают только явно выбранную линейную оценку.</p>
 {rows.map((row,i)=><div className="gl-curve-point" key={i} data-testid={'curve-row-'+i}><div className="sectionhead"><b>Точка {i+1}</b><button type="button" disabled={!identified||rows.length===1} aria-label={'Удалить точку '+(i+1)} data-testid={'curve-remove-'+i} onClick={()=>setRows(old=>old.filter((_,j)=>j!==i))}>Удалить</button></div><div className="fields">{(['T',...curveKeys] as PointKey[]).map(k=>{const p=parse(k,row[k]);return <label className="field" key={k}><span>{k==='T'?'Температура, °C':curveFields[k].label}</span><input inputMode="decimal" maxLength={60} disabled={!identified} aria-invalid={!!p.issue} data-testid={'curve-point-'+i+'-'+k} value={row[k]} onChange={e=>setRows(old=>old.map((v,j)=>j===i?{...v,[k]:e.target.value}:v))}/>{p.issue&&<small role="alert">{p.issue}</small>}</label>})}</div></div>)}
 <div className="actions"><button type="button" data-testid="curve-add" disabled={!identified||rows.length>=curveMaxRows} onClick={()=>setRows(old=>[...old,blankRow()])}>Добавить точку ({rows.length}/{curveMaxRows})</button></div>
 <label className="confirm"><input type="checkbox" data-testid="curve-interpolate" disabled={!identified} checked={interpolate} onChange={e=>setInterpolate(e.target.checked)}/> Для этих точек принимаю непрерывную кусочно-линейную зависимость в пределах их диапазона, без переходов состояния.</label></div>
 <div className="gl-practical-task"><h3>3. Свойства при заданной температуре</h3><div className="fields">{field('Tq','Температура оценки, °C')}{field('mass')}</div>
 <div className="gl-curve-results">{curveKeys.map(k=><article className="gl-sample" key={k}><h3>{label[k]}</h3><div className="gl-practical-value" data-testid={'curve-query-'+k} data-state={r.query[k].kind}><b data-testid={'curve-query-value-'+k} data-value={r.query[k].value===null?'':String(r.query[k].value)}>{fmt(r.query[k].value)}{r.query[k].value===null?'':' '+unit[k]}</b><small>{status[r.query[k].kind]}</small></div><CurvePlot kind={k} series={r.series[k]} query={r.query[k]} T={inputs.Tq} interpolate={interpolate}/></article>)}</div>
 <div className="gl-practical-kpis">{metric('capacity_volume')}{metric('diffusivity')}{metric('portion_volume')}</div><small>Производные свойства рассчитываются только при общей заданной температуре и наличии всех необходимых независимых данных.</small></div>
 <div className="gl-practical-task"><h3>4. Теплопередача слоя и энергия порции</h3><div className="fields">{field('T1','T₁ · поверхность 1 / конечная T порции, °C')}{field('T2','T₂ · поверхность 2 / начальная T порции, °C')}{field('L')}{field('A')}</div>
 <div className="gl-source" data-testid="curve-k-range">k: {status[r.kIntegral.kind]}. Обе температуры должны находиться в диапазоне k; при градиенте нужна явная интерполяция.</div>
 <div className="gl-practical-kpis">{metric('delta')}{metric('effective_k')}{metric('flux')}{metric('power')}</div><p>Положительный поток направлен от 1 к 2, отрицательный — обратно. Слой неподвижный, однородный, одномерный, без внутреннего тепловыделения и контактных сопротивлений.</p>
 <div className="gl-source" data-testid="curve-cp-range">cₚ: {status[r.cpIntegral.kind]}. Для энергии порции обе температуры проверяются независимо по диапазону cₚ.</div>
 <div className="gl-practical-kpis">{metric('specific_energy')}{metric('energy')}</div><p>Энергия условного равновесного нагрева или охлаждения фиксированной массы без фазовых изменений; это не скорость нагрева, не время и не температура узла. Отсутствие cp не блокирует поток по k.</p></div>
 </section>
}
