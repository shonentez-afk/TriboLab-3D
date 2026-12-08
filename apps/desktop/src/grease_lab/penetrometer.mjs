// Measured curve replay only; no HB/NLGI conversion or simulated material law.
function number(v,label,min,max){if(typeof v!=='number'||!Number.isFinite(v)||v<min||v>max)throw Error(label);return v}

function required(v,label){if(typeof v!=='string'||!v.trim()||v.trim().length>500)throw Error(label);return v.trim()}

export function decimal(s){if(typeof s!=='string'||!/^[-+]?(?:\d+(?:[.,]\d*)?|[.,]\d+)(?:[eE][-+]?\d+)?$/.test(s.trim()))throw Error('Нужны числовые значения без пропусков');const v=Number(s.trim().replace(',','.'));if(!Number.isFinite(v))throw Error('Число вне диапазона');return v}

function parseCurve(raw,depth){if(typeof raw!=='string'||raw.length>100000)throw Error('CSV превышает 100 КБ');const rows=raw.trim().split(/\r?\n/);if(rows.length<2||rows.length>1001)throw Error('Нужно 2–1001 строк измерений');return rows.map((row,i)=>{const a=row.split(';').map(decimal);if(a.length!==4)throw Error('Строка '+(i+1)+': t; h1; h2; h3');const t=number(a[0],'Время 0–600 с',0,600),h=a.slice(1).map(v=>number(v,'Глубина вне объёма образца',0,depth));if(h.some(v=>v>=depth))throw Error('Конус достиг дна образца');if(i===0&&(t!==0||h.some(v=>v!==0)))throw Error('Первая строка должна содержать нулевой отсчёт 0;0;0;0');return {t,h}}).map((row,i,rows)=>{if(i&&row.t<=rows[i-1].t)throw Error('Время должно строго возрастать');return row})}

export function preparePenetration(p,A,B=null){
 const protocol={method:required(p.method,'Укажите метод и редакцию протокола'),cone:required(p.cone,'Нужен тип/масштаб и чертёж конуса'),mass_g:number(p.mass_g,'Масса подвижной сборки > 0 г',.001,10000),cup_mm:number(p.cup_mm,'Диаметр чашки > 0 мм',.01,1000),depth_mm:number(p.depth_mm,'Глубина образца > 0 мм',.01,1000),T_C:number(p.T_C,'Температура от −100 до 300 °C',-100,300),state:p.state,strokes:number(p.strokes,'Число двойных ходов',0,10000000),instrument:required(p.instrument,'Укажите прибор и калибровку'),scope:'free cone, no applied external force; common measured conditions'};
 if(!Number.isInteger(protocol.strokes)||!['unworked','worked60','prolonged','research'].includes(protocol.state)|| (protocol.state==='unworked'&&protocol.strokes!==0)||(protocol.state==='worked60'&&protocol.strokes!==60)||(protocol.state==='prolonged'&&protocol.strokes<=60))throw Error('Число двойных ходов не соответствует подготовке образца');
 const sample=(x)=>({material:required(x.material,'Выберите смазку'),material_reference:typeof x.material_reference==='string'?x.material_reference:'',lot:required(x.lot,'Нужны партия/образец'),source:required(x.source,'Нужен источник измеренного ряда'),rows:parseCurve(x.csv,protocol.depth_mm)});
 const samples=[sample(A),...(B?[sample(B)]:[])];
 const maxTime=Math.min(...samples.map(s=>s.rows.at(-1).t));
 return {schema:'tribolab.penetration-replay/1',model:'measured-linear-replay/1',approved:false,protocol,samples,maxTime,units:{t:'s',h:'mm',penetration:'0.1 mm'},limitations:'User-declared measurements; no constitutive law, no extrapolation, no standard compliance or NLGI inferred.'}
}

export function penetrationAt(study,t){number(t,'Время вне общего измеренного диапазона',0,study.maxTime);return study.samples.map(s=>{
 const i=s.rows.findIndex(r=>r.t>=t);if(i<0)throw Error('Время вне измерений');const b=s.rows[i],exact=b.t===t;
 const h=exact?b.h.slice():s.rows[i-1].h.map((v,j)=>v+(b.h[j]-v)*(t-s.rows[i-1].t)/(b.t-s.rows[i-1].t));
 const mean=h.reduce((a,v)=>a+v,0)/3,sd=Math.sqrt(h.reduce((a,v)=>a+(v-mean)**2,0)/2);
 return {material:s.material,t,h,mean_mm:mean,penetration_01mm:mean*10,sd_mm:sd,min_mm:Math.min(...h),max_mm:Math.max(...h),exact}
 })}
