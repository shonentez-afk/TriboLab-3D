// Pass 3: orchestration of existing models, in-memory only. No RPC, catalog or archive.
import * as E from './engineering.mjs';
import {decimal,preparePenetration,penetrationAt} from './penetrometer.mjs';
import {inspectMeasurementCsv} from './measurement_csv.mjs';
import {runCycle,MODEL_SOURCES} from './cycle.mjs';
import study from './study_core.mjs';
export const DEMO_MARK='УЧЕБНЫЕ ДАННЫЕ — не производственный расчёт, не утверждено';
export const DEMO_FILES=['HB_A_T20.csv','HB_A_T80.csv','HB_B_T20.csv','HB_B_T80.csv','PEN_A.csv','PEN_B.csv'];
export const DEMO_SOURCE='TriboLab 3D: лаборатория без догадок, спецификация 08.12.2026; синтетические исходные CSV';
export const DEFAULT_STEPS=4;
export const MAX_STEPS=20;
const sides=['A','B'];
export function createTeachingDraft(fixtures){
 const d={
  node_d:'100',node_D:'180',node_B:'46',rpm:'900',T:'70',
  A_nu40:'220',A_nu100:'19',B_nu40:'100',B_nu100:'11',
  curveT:'25',curveTau:'100',curveMu:'10',curveMin:'1',curveMax:'100',
  penMass:'150',penCup:'70',penDepth:'65',penT:'25',penStrokes:'60',penTime:'5',
  densityT:'60',stabilityBefore:'280',stabilityAfter:'295',
  pipeR:'1',pipeL:'1',pipeDp:'1',
  T0:'40',C:'400',oilMass:'10',oilFraction:'80',oilReservoir:'1',oilContact:'0.1',
  U:'1e-10',G:'1000',W:'1e-5',k:'1',Rx:'10',rq1:'0.1',rq2:'0.2',
  R:'50',B:'25',h:'2',tilt:'0',traction:'0.25',swirl:'0.25',feed:'0',drain:'0',feedAngle:'0'
 };
 for(const side of sides)Object.assign(d,{[side+'_rho20']:'900',[side+'_beta']:'0.0006',[side+'_tRec']:'60',[side+'_kBreak']:'0.002',[side+'_residual']:'0.5'});
 const phases=[
  ['600','900','25','0.3','0','1','1.0','2.0','0.8'],
  ['300','0','25','0','0','1','0.2','0.5','0'],
  ['600','-1200','30','0.3','0','1','1.2','2.5','1.0']
 ];
 for(let i=0;i<phases.length;i++)for(const [j,key] of ['seconds','rpm','Ta','M','other','H','bleed','supply','loss'].entries())if(i!==0||key!=='rpm')d['p'+(i+1)+'_'+key]=phases[i][j];
 for(const f of DEMO_FILES){
  if(typeof fixtures[f]!=='string'||!fixtures[f])throw Error('Нет встроенного учебного файла '+f);
  d[f]=fixtures[f];
 }
 return d;
}
function value(d,key,label,min=-Infinity,max=Infinity,integer=false){
 let v;try{v=decimal(d[key])}catch(e){throw Error(label+': '+e.message)}
 if(v<min||v>max)throw Error(label+': допустимый диапазон '+min+' … '+max);
 if(integer&&!Number.isInteger(v))throw Error(label+': требуется целое число');
 return v
}
const markSource=label=>DEMO_MARK+' · '+label;
function inputSnapshot(d,original){
 const files=DEMO_FILES.map(file=>({file,origin:d[file]===original[file]?'original_synthetic_fixture':'edited_synthetic_fixture',raw:d[file]}));
 return files;
}
function sampleMetrics(r){return {time_s:r.results[0].time_s,mass_g:r.results.map(s=>s.mass_kg*1000),mean_mm:r.results.map(s=>s.mean_thickness_mm),structure:r.results.map(s=>s.structure),balance_kg:r.results.map(s=>s.balance_error_kg)}}
export function runTeachingDemo(draft,original,steps=DEFAULT_STEPS){
 // Clone both snapshots. Edits are never applied to a live working form.
 const d={...draft};const v=(key,label,min,max,integer)=>value(d,key,label,min,max,integer);
 if(!Number.isInteger(steps)||steps<0||steps>MAX_STEPS)throw Error('Учебный L2: допустимо 0–'+MAX_STEPS+' шагов по 0,025 с');
 const rpm=v('rpm','Обороты общего режима, об/мин',-10000,10000),T=v('T','Общая температура, °C',40,80);
 if(Math.abs(rpm)<1)throw Error('Для общего примера A/B с κ нужны ненулевые обороты; остановка показана в рабочем цикле.');
 const node={designation:'Учебный узел DEMO-01',housing:'Учебный корпус DEMO-H1',d_mm:v('node_d','d, мм',.001,10000),D_mm:v('node_D','D, мм',.001,10000),B_mm:v('node_B','B, мм',.001,10000),source:markSource('условные габариты, не каталог OEM')};
 if(node.D_mm<=node.d_mm)throw Error('D должно быть больше d');
 const material=sides.map(side=>({side,name:'DEMO-'+side,reference:markSource('вымышленный TDS '+side),nu40:v(side+'_nu40',side+' · ν40, мм²/с'),nu100:v(side+'_nu100',side+' · ν100, мм²/с'),rho20:v(side+'_rho20',side+' · ρ при 20 °C, кг/м³'),beta:v(side+'_beta',side+' · β, 1/К'),tRec:v(side+'_tRec',side+' · tRec, с'),kBreak:v(side+'_kBreak',side+' · kBreak'),residual:v(side+'_residual',side+' · остаточная доля')}));
 const viscosity=material.map(m=>E.viscosityAssessment({d:node.d_mm,D:node.D_mm,rpm,T,nu40:m.nu40,nu100:m.nu100}));
 const files=inputSnapshot(d,original);
 const fits=material.flatMap(m=>[20,80].map(temp=>{
  const file='HB_'+m.side+'_T'+temp+'.csv';let p;
  try{p=inspectMeasurementCsv(d[file],'hb')}catch(e){throw Error(file+' · '+e.message)}
  const fit=E.fitHB(p.rows);
  const curve=p.rows.map(([gamma,measured])=>({gamma_s_1:gamma,synthetic_stress_Pa:measured,...E.flowCurve({model:'HB',tau:fit.tau,K:fit.K,n:fit.n},gamma)}));
  return {side:m.side,material:m.name,temperature_C:temp,file,source:markSource(file+(d[file]===original[file]?' · исходный синтетический ряд':' · изменённый синтетический ряд')),points:p.rows,fit,curve}
 }));
 const fitAt=(side,temp)=>fits.find(f=>f.side===side&&f.temperature_C===temp);
 const curveInput={model:'Bingham',temperature_C:v('curveT','Бингам: T, °C',-100,300),tau:v('curveTau','Бингам: τy, Па',0),K:v('curveMu','Бингам: μ, Па·с',Number.MIN_VALUE),n:1,gamma_min:v('curveMin','Бингам: γ min, с⁻¹',Number.MIN_VALUE),gamma_max:v('curveMax','Бингам: γ max, с⁻¹',Number.MIN_VALUE)};
 if(curveInput.gamma_max<=curveInput.gamma_min)throw Error('Бингам: γ max должна быть больше γ min');
 const curve=Array.from({length:41},(_,i)=>{const gamma=curveInput.gamma_min*Math.pow(curveInput.gamma_max/curveInput.gamma_min,i/40);return {gamma_s_1:gamma,...E.flowCurve(curveInput,gamma)}});
 const protocol={method:'DEMO-PEN-01 (синтетический, не стандарт)',cone:'DEMO-K1 (условный конус)',mass_g:v('penMass','Масса сборки, г'),cup_mm:v('penCup','Диаметр чашки, мм'),depth_mm:v('penDepth','Высота слоя, мм'),T_C:v('penT','T образца Pen, °C'),state:'worked60',strokes:v('penStrokes','Двойные ходы',0,10000000,true),instrument:'DEMO-P1 · условная калибровка'};
 const penInputs=material.map(m=>{
  const file='PEN_'+m.side+'.csv';
  try{inspectMeasurementCsv(d[file],'pen',{depth_mm:protocol.depth_mm})}catch(e){throw Error(file+' · '+e.message)}
  return {material:m.name,material_reference:m.reference,lot:m.name,source:markSource(file+(d[file]===original[file]?' · исходный синтетический ряд':' · изменённый синтетический ряд')),csv:d[file].replace(/\r\n|\r/g,'\n')}
 });
 const penStudy=preparePenetration(protocol,...penInputs);
 const penTime=v('penTime','Время отсчёта Pen, с',0,penStudy.maxTime);
 const pen={study:penStudy,time_s:penTime,readings:penetrationAt(penStudy,penTime)};
 const density=material.map(m=>{const inputs={rho:m.rho20,Tref:20,beta:m.beta,T:v('densityT','T расчёта плотности, °C',20,80),Tmin:20,Tmax:80,source:markSource('учебный коэффициент расширения')};return {side:m.side,inputs,result:{density_kg_m3:E.densityAt(inputs)}}});
 const stabilityInput={before:v('stabilityBefore','Пенетрация до, 0,1 мм'),after:v('stabilityAfter','Пенетрация после, 0,1 мм'),source:markSource('отдельный учебный тест A, не ряд PEN_A')};
 const stability={side:'A',inputs:stabilityInput,result:E.penetrationChange(stabilityInput)};
 const pipe=material.map(m=>{const f=fitAt(m.side,20);const inputs={radius_m:v('pipeR','Внутренний радиус линии, мм')/1000,length_m:v('pipeL','Длина линии, м'),delta_p_Pa:v('pipeDp','Перепад, бар')*1e5,tau:f.fit.tau,K:f.fit.K,n:f.fit.n};const result=E.pipeHB(inputs);return {side:m.side,temperature_C:20,source:f.source,inputs,result:{...result,flow_ml_min:result.flow_m3_s*6e7}}});
 const phases=['Работа','Остановка','Реверс'].map((name,i)=>{
  const p='p'+(i+1)+'_',n=(key,label)=>v(p+key,'Этап '+(i+1)+' · '+label);
  return {name,seconds:n('seconds','Длительность, с'),rpm:i===0?rpm:n('rpm','Обороты, об/мин'),Ta:n('Ta','T среды, °C'),torque_Nm:n('M','Момент, Н·м'),other_W:n('other','Прочий нагрев, Вт'),H_W_K:n('H','Теплоотдача, Вт/К'),oilRates:[n('bleed','Связанное → резервуар, 1/ч')/3600,n('supply','Резервуар → контакт, 1/ч')/3600,n('loss','Контакт → потери, 1/ч')/3600],rateSource:markSource('учебные скорости переноса; не выведены из HB/NLGI')}
 });
 const C=v('C','Теплоёмкость, Дж/К'),T0=v('T0','Начальная температура цикла, °C');
 const heatInput={T0,Ta:phases[0].Ta,rpm,torque_Nm:phases[0].torque_Nm,other_W:phases[0].other_W,H_W_K:phases[0].H_W_K,C_J_K:C,seconds:phases[0].seconds};
 const heat={inputs:heatInput,result:E.thermalBalance(heatInput),scope:'Первый этап цикла; общие условные M/H/C, не сравнительное измерение трения.'};
 const ehlInput={U:v('U','U'),G:v('G','G'),W:v('W','W'),k:v('k','k'),Rx_m:v('Rx','Rx, мм')/1000,rq1_m:v('rq1','Rq1, мкм')/1e6,rq2_m:v('rq2','Rq2, мкм')/1e6};
 const ehl={inputs:ehlInput,result:E.ehlReference(ehlInput),scope:'Отдельный эталонный контакт; не результат геометрии выбранного узла и не расчёт голодания.'};
 const oil={grease_kg:v('oilMass','Масса образца, г')/1000,oil_fraction:v('oilFraction','Массовая доля масла, %')/100,reservoir_kg:v('oilReservoir','Исходное масло резервуара, г')/1000,contact_kg:v('oilContact','Исходное масло контакта, г')/1000,source:markSource('учебный баланс масла')};
 const cycles=material.map(m=>runCycle({source:markSource('общий условный цикл '+m.side+'; одинаковые тепловые и масляные параметры заданы, не измерены'),evidence:'demonstration',T0,C_J_K:C,phases,oil,viscosity:{nu40:m.nu40,nu100:m.nu100,d:node.d_mm,D:node.D_mm,source:m.reference}}));
 const spec=study.settings({geometry:{R:v('R','R слоя, мм')/1000,B:v('B','B слоя, мм')/1000,h:v('h','h слоя, мм')/1000,nt:24,nz:6,pattern:'patch'},conditions:{T,rpm,tilt:v('tilt','Наклон, °')*Math.PI/180,traction:v('traction','Тяга, Па/(об/мин)'),swirl:v('swirl','Доля вращения'),feed:v('feed','Подача, г/с')/1000,drain:v('drain','Отвод, г/с')/1000,feedAngle:v('feedAngle','Азимут, °')*Math.PI/180},materials:material.map(m=>{
  const a=fitAt(m.side,20),b=fitAt(m.side,80);
  const params=f=>({T:f.temperature_C,tau:f.fit.tau,K:f.fit.K,n:f.fit.n});
  return {name:m.name,source:a.source+' | '+b.source+' · остальные параметры учебные',evidence:'demonstration',a:params(a),b:params(b),rho20:m.rho20,beta:m.beta,tRec:m.tRec,kBreak:m.kBreak,residual:m.residual}
 })});
 const pair=study.createPair(spec),history=[sampleMetrics(study.result(pair))];
 for(let i=0;i<steps;i++){study.advancePair(pair,.025,80);history.push(sampleMetrics(study.result(pair)))}
 const l2={geometry_source:markSource('Учебный цилиндр, не модель выбранного подшипника'),steps,result:study.result(pair),history};
 const limitations=[
 'Все образцы, режимы, протоколы и числа синтетические. Марки и каталожные записи не используются.',
 'Совместимость и пригодность смазок не определены. Класс NLGI не выводится из Pen или HB.',
 'Плотность при 60 °C, труба при 20 °C, тест стабильности и EHL — отдельные учебные условия; не расчёты одной физической точки.',
 'Тепловой/масляный цикл и L2 используют общие исходные допущения, но не связаны физически: температура L2 задана, масло контакта не является толщиной плёнки.',
 'L2 — прикреплённый тонкий слой в условном цилиндре, не расчёт реальной полости. CFD/L3 не выполняется.',
 'Не является рабочим L1/Pen/v6 и не предназначен для загрузки в рабочий архив.'
 ];
 return {schema:'tribolab.teaching-study',version:1,marker:DEMO_MARK,evidence:'demonstration',approved:false,source:DEMO_SOURCE,node,operating:{rpm,T_C:T},material,compatibility:'not_confirmed',viscosity,files,draft:d,fits,bingham:{inputs:curveInput,curve},pen,physical:{density,stability,pipe,heat,ehl},cycles,l2,methods:{analytical:E.sources,cycle:MODEL_SOURCES,engineering_revision:E.revision,pen:penStudy.model,l2:study.MODEL},limitations}
}
export const teachingNumber=n=>n==null?'Не задано':typeof n==='number'?(Math.abs(n)>0&&Math.abs(n)<.00001?n.toExponential(6):n.toLocaleString('ru-RU',{maximumFractionDigits:8})):String(n);
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
export function teachingSections(r){
 const f=teachingNumber;
 const rows=(obj,units={})=>Object.entries(obj).filter(([k])=>k!=='approved').map(([k,v])=>[k,f(v)+(units[k]?' '+units[k]:'')]);
 const sections=[
 {title:'Узел и общий режим',rows:[['Узел',r.node.designation],['Корпус',r.node.housing],['d × D × B',r.node.d_mm+' × '+r.node.D_mm+' × '+r.node.B_mm+' мм'],['Обороты',f(r.operating.rpm)+' об/мин'],['Температура',f(r.operating.T_C)+' °C'],['Источник',r.node.source],['Совместимость','Не подтверждена']]},
 ...r.material.map((m,i)=>({title:'Учебный образец '+m.side,rows:[['Материал',m.name],['Источник',m.reference],['ν40',f(m.nu40)+' мм²/с'],['ν100',f(m.nu100)+' мм²/с'],['ρ20',f(m.rho20)+' кг/м³'],['β',f(m.beta)+' 1/К'],['tRec',f(m.tRec)+' с'],['kBreak',f(m.kBreak)],['Остаточная доля',f(m.residual)],...rows(r.viscosity[i],{dm_mm:'мм',nu_mm2_s:'мм²/с',nu1_mm2_s:'мм²/с'})]})),
 ...r.fits.map(x=>({title:'HB · '+x.side+' · '+x.temperature_C+' °C',rows:[['Файл',x.file],['Источник',x.source],['τy',f(x.fit.tau)+' Па'],['K',f(x.fit.K)+' Па·сⁿ'],['n',f(x.fit.n)],['RMSE',f(x.fit.rmse_Pa)+' Па'],['Диапазон γ',f(x.fit.gamma_min)+' – '+f(x.fit.gamma_max)+' с⁻¹'],['Точек',String(x.points.length)]]})),
 {title:'Кривая Бингама (отдельный пример)',rows:rows(r.bingham.inputs,{temperature_C:'°C',tau:'Па',K:'Па·с',gamma_min:'с⁻¹',gamma_max:'с⁻¹'})},
 {title:'Пенетрометр',rows:[...rows(r.pen.study.protocol,{mass_g:'г',cup_mm:'мм',depth_mm:'мм',T_C:'°C'}),['Время',f(r.pen.time_s)+' с'],...r.pen.readings.flatMap(x=>[[x.material+' · пенетрация',f(x.penetration_01mm)+' (0,1 мм)'],['Повторности',x.h.map(f).join(' / ')+' мм'],['SD',f(x.sd_mm)+' мм'],['Отсчёт',x.exact?'Точная строка исходного синтетического ряда':'Линейная интерполяция']])]},
 ...r.physical.density.map(x=>({title:'Плотность · '+x.side,rows:[...rows(x.inputs,{rho:'кг/м³',Tref:'°C',beta:'1/К',T:'°C',Tmin:'°C',Tmax:'°C'}),...rows(x.result,{density_kg_m3:'кг/м³'})]})),
 {title:'Механическая стабильность · отдельный тест A',rows:[...rows(r.physical.stability.inputs,{before:'0,1 мм',after:'0,1 мм'}),...rows(r.physical.stability.result,{delta_01mm:'0,1 мм'})]},
 ...r.physical.pipe.map(x=>({title:'Прокачиваемость · '+x.side+' · 20 °C',rows:[['Источник HB',x.source],...rows(x.inputs,{radius_m:'м',length_m:'м',delta_p_Pa:'Па',tau:'Па',K:'Па·сⁿ'}),...rows(x.result,{flow_m3_s:'м³/с',flow_ml_min:'мл/мин',wall_Pa:'Па',start_Pa:'Па'})]})),
 {title:'Нагрев · этап 1',rows:[...rows(r.physical.heat.inputs,{T0:'°C',Ta:'°C',rpm:'об/мин',torque_Nm:'Н·м',other_W:'Вт',H_W_K:'Вт/К',C_J_K:'Дж/К',seconds:'с'}),...rows(r.physical.heat.result,{temperature_C:'°C',power_W:'Вт',input_J:'Дж',stored_J:'Дж',loss_J:'Дж',balance_J:'Дж'})]},
 {title:'EHL · эталонный контакт',rows:[...rows(r.physical.ehl.inputs,{Rx_m:'м',rq1_m:'м',rq2_m:'м'}),...rows(r.physical.ehl.result,{h_min_m:'м'})]},
 ...r.cycles.map((c,i)=>({title:'Рабочий цикл · '+r.material[i].side,rows:[['Модель',c.model],['Источник',c.spec.source],['Длительность',f(c.final.time_s)+' с'],['Конечная T',f(c.final.T_C)+' °C'],['Пиковая T',f(c.peak_C)+' °C'],['Невязка энергии',f(c.final.energy_balance_J)+' Дж'],['Невязка масла',f(c.final.oil_balance_kg)+' кг'],...c.segments.map(x=>[x.name,f(x.end_s-x.start_s)+' с; '+f(x.start_C)+' → '+f(x.end_C)+' °C'])]})),
 {title:'L2 · учебный цилиндр, не модель выбранного подшипника',rows:[['Источник',r.l2.geometry_source],['Модель',r.l2.result.model],['Время',f(r.l2.result.results[0].time_s)+' с'],...rows(r.l2.result.spec.geometry,{R:'м',B:'м',h:'м'}),...rows(r.l2.result.spec.conditions,{T:'°C',rpm:'об/мин',tilt:'рад',traction:'Па/(об/мин)',feed:'кг/с',drain:'кг/с',feedAngle:'рад'}),...r.l2.result.results.flatMap(x=>[[x.name+' · масса',f(x.mass_kg)+' кг'],['Средняя толщина',f(x.mean_thickness_mm)+' мм'],['Структура',f(x.structure)],['Невязка массы',f(x.balance_error_kg)+' кг']])]}
 ];
 return sections;
}
export function teachingHtml(r){
 const tables=teachingSections(r).map(s=>'<section><h2>'+esc(s.title)+'</h2><table>'+s.rows.map(([k,v])=>'<tr><th>'+esc(k)+'</th><td>'+esc(v)+'</td></tr>').join('')+'</table></section>').join('');
 const sources=Object.entries(r.methods.analytical).map(([k,s])=>'<li>'+esc(k)+' — '+esc(s.formula)+'; '+esc(s.source)+'; '+esc(s.validation)+' '+esc(s.url)+'</li>').join('');
 const fileRows=r.files.map(x=>'<h3>'+esc(x.file)+' · '+esc(x.origin)+'</h3><pre>'+esc(x.raw)+'</pre>').join('');
 return '<!doctype html><html lang="ru"><meta charset="utf-8"><title>УЧЕБНЫЙ отчёт TriboLab 3D</title><style>body{font:14px/1.45 system-ui,sans-serif;max-width:980px;margin:24px auto;padding:16px;color:#162b38}h1{font-size:25px}h2{font-size:19px}section{margin:24px 0;break-inside:avoid}table{border-collapse:collapse;width:100%}td,th{border:1px solid #b8c5cc;padding:5px;text-align:left;overflow-wrap:anywhere}th{width:38%;background:#eef3f6}.mark{background:#fff4d5;border:2px solid #ad7300;padding:14px;font-weight:bold}pre{white-space:pre-wrap;overflow-wrap:anywhere}@media print{body{margin:0}}</style><body><p class="mark">'+esc(r.marker)+'</p><h1>Связанное учебное исследование A/B</h1><p>'+esc(r.source)+'</p><p>Полный расчётный ряд, все входы, карты L2 и исходные CSV находятся в отдельном учебном JSON. Этот HTML — печатное представление, не рабочий L1.</p>'+tables+'<h2>Исходные учебные CSV</h2>'+fileRows+'<h2>Методы и ограничения</h2><ul>'+sources+Object.values(r.methods.cycle).map(s=>'<li>'+esc(s)+'</li>').join('')+r.limitations.map(s=>'<li>'+esc(s)+'</li>').join('')+'</ul><p class="mark">'+esc(r.marker)+'</p></body></html>'
}
