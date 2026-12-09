// UI preflight: original text stays in the draft; no model or unit conversion.
export const CSV_LIMIT=100000;
export const CSV_FORMATS=Object.freeze({
 hb:{columns:['gamma_s-1','tau_Pa'],units:['с⁻¹','Па'],min:4,max:5000,template:'0.1;261.273531725\n1;290\n5;346.937874666\n20;457.790883163\n'},
 pen:{columns:['t_s','h1_mm','h2_mm','h3_mm'],units:['с','мм','мм','мм'],min:2,max:1001,template:'0;0;0;0\n2;10;12;14\n5;25;27;29\n'}
});
const decimalPattern=/^[-+]?(?:\d+(?:[.,]\d*)?|[.,]\d+)(?:[eE][-+]?\d+)?$/;
function rowError(line,detail){throw Error('Строка '+line+': '+detail)}
function numeric(cell,line,column,unit){
 const s=cell.trim();
 if(!decimalPattern.test(s))rowError(line,column+' ('+unit+'): ожидается число без пропусков и обозначения единицы');
 const n=Number(s.replace(',','.'));
 if(!Number.isFinite(n))rowError(line,column+' ('+unit+'): число вне диапазона');
 return n;
}
export function inspectMeasurementCsv(raw,kind,options={}){
 const format=CSV_FORMATS[kind];
 if(!format)throw Error('Неизвестный формат измерений');
 if(typeof raw!=='string'||new TextEncoder().encode(raw).length>CSV_LIMIT)throw Error('CSV превышает 100 КБ');
 const lines=raw.replace(/^\uFEFF/,'').split(/\r\n|\n|\r/);
 if(lines.at(-1)==='')lines.pop();
 if(lines.length<format.min||lines.length>format.max)throw Error('Нужно '+format.min+'–'+format.max+' строк данных без заголовка');
 const depth=options.depth_mm;
 if(kind==='pen'&&depth!=null&&(!Number.isFinite(depth)||depth<.01||depth>1000))throw Error('Глубина образца должна быть 0,01–1000 мм');
 const rows=[];
 for(let i=0;i<lines.length;i++){
  const line=i+1,s=lines[i],parts=s.includes(';')||kind==='pen'?s.split(';'):s.includes('\t')?s.split('\t'):s.trim().split(/ +/);
  if(!s.trim())rowError(line,'пустая строка');
  if(parts.length!==format.columns.length)rowError(line,'ожидается '+format.columns.length+' колонки: '+format.columns.join(';'));
  const r=parts.map((p,j)=>numeric(p,line,format.columns[j],format.units[j]));
  if(kind==='hb'){
   if(r[0]<1e-6||r[0]>1e6)rowError(line,'скорость сдвига должна быть от 1e-6 до 1e6 с⁻¹');
   if(r[1]<1e-9||r[1]>1e8)rowError(line,'напряжение должно быть от 1e-9 до 1e8 Па');
  }else{
   if(r[0]<0||r[0]>600)rowError(line,'время должно быть от 0 до 600 с');
   if(r.slice(1).some(v=>v<0))rowError(line,'глубина не может быть отрицательной (мм)');
   if(depth!=null&&r.slice(1).some(v=>v>=depth))rowError(line,'конус достиг дна образца или вышел за предел глубины (мм)');
   if(i===0&&r.some(v=>v!==0))rowError(line,'ожидается нулевой отсчёт 0;0;0;0');
   if(i>0&&r[0]<=rows[i-1][0])rowError(line,'время не больше предыдущего');
  }
  rows.push(r);
 }
 if(kind==='hb'){
  const g=rows.map(r=>r[0]);
  if(new Set(g).size<4||Math.max(...g)/Math.min(...g)<2)throw Error('Нужно не менее 4 разных скоростей сдвига и минимум двукратный диапазон');
 }
 const ranges=format.columns.map((column,j)=>({column,unit:format.units[j],min:Math.min(...rows.map(r=>r[j])),max:Math.max(...rows.map(r=>r[j]))}));
 return {kind,raw,rows,columns:[...format.columns],units:[...format.units],count:rows.length,ranges,firstRows:rows.slice(0,5),warnings:kind==='pen'&&depth==null?['Высота образца не задана: проверка достижения дна обязательна перед воспроизведением.']:[]};
}
