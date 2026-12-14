// 4F.2: observation arithmetic for one rotational-load, constant-temperature 3ITT.
// No fit, no automatic inference of L2 structural state, no archive or catalog export.
export const max3ittPoints=128;
export const max3ittChars=32000;
export const trialFields=Object.freeze({
 T:{label:'Температура испытания, °C',min:-100,max:300},
 frequency:{label:'Частота слабой осцилляции, Гц',min:0.000001,max:10000},
 strain:{label:'Амплитуда слабой деформации, %',min:0.000001,max:100},
 shear:{label:'Скорость сдвига при нагрузке, с⁻¹',min:0.000001,max:1e7},
 duration:{label:'Длительность сдвига, мин',min:0.000001,max:1e6},
 g0:{label:'G′₀ · средний модуль до сдвига, Па',min:0.000001,max:1e12},
 g1:{label:'G′₁ · первый допустимый модуль после сдвига, Па',min:0,max:1e12}
});
const valid=(v,min,max)=>typeof v==='number'&&Number.isFinite(v)&&v>=min&&v<=max;
const known=(x,k)=>valid(x[k],trialFields[k].min,trialFields[k].max);
const nonempty=(s,max)=>typeof s==='string'&&s.trim().length>0&&s.length<=max;
function parseNumber(s,min,max){
 const t=s.trim();
 if(!/^[+-]?(?:\d+(?:[.,]\d*)?|[.,]\d+)(?:[eE][+-]?\d+)?$/.test(t))return null;
 const n=Number(t.replace(',','.'));
 return valid(n,min,max)?n:null;
}
export function parse3itt(text){
 const fail=(error,line=null)=>({status:'invalid',rows:[],error,line});
 if(typeof text!=='string'||text.length>max3ittChars)return fail('Слишком большой или недопустимый текст');
 if(!text.trim())return {status:'empty',rows:[],error:null,line:null};
 const lines=text.replace(/^\uFEFF/,'').split(/\r?\n/).map((text,i)=>({text,line:i+1})).filter(x=>x.text.trim());
 const separator=lines[0].text.includes(';')?';':'\t';
 let rows=[];
 for(const item of lines){
  const cells=item.text.split(separator).map(s=>s.trim());
  if(!rows.length&&item===lines[0]&&(cells.join(';')==='t_min;G_storage_Pa;G_loss_Pa'||cells.join(';')==='t_min;G_storage_Pa'))continue;
  if(cells.length!==2&&cells.length!==3)return fail('Ожидаются 2 или 3 колонки через табуляцию или ;',item.line);
  const t=parseNumber(cells[0],0,1e6),g=parseNumber(cells[1],0,1e12);
  const rawLoss=cells[2]??'',loss=rawLoss===''?null:parseNumber(rawLoss,0,1e12);
  if(t===null||g===null||(rawLoss!==''&&loss===null))return fail('Недопустимое число времени или модуля',item.line);
  if(rows.length&&t<=rows.at(-1).minutes)return fail('Время должно строго возрастать; повтор или перестановка',item.line);
  if(rows.length>=max3ittPoints)return fail('Более '+max3ittPoints+' точек; не обрезаем автоматически',item.line);
  rows.push({minutes:t,storage:g,loss});
 }
 return rows.length?{status:'ready',rows,error:null,line:null}:{status:'empty',rows:[],error:null,line:null};
}
export const own3ittDemo=Object.freeze({
 material:'Учебный образец (не марка)',source:'Синтетический ряд; не данные прибора и не данные публикации',
 T:40,frequency:1,strain:.08,shear:100,duration:60,g0:10000,g1:2000,confirmed:true,
 text:'t_min;G_storage_Pa;G_loss_Pa\n0;2000;1000\n5;4000;1600\n20;6000;1800\n60;11000;2200'
});
export function analyse3itt(input={}){
 const x=input&&typeof input==='object'?input:{};
 const parsed=parse3itt(x.text??'');
 const identified=nonempty(x.material,200)&&nonempty(x.source,2000);
 const conditions=identified&&['T','frequency','strain','shear','duration'].every(k=>known(x,k));
 const comparable=conditions&&x.confirmed===true;
 const g0=known(x,'g0'),g1=known(x,'g1');
 let deficit_state='metadata_missing';
 if(comparable){
  if(!g0||!g1)deficit_state='baseline_missing';
  else if(x.g0<=x.g1)deficit_state='no_deficit';
  else if(parsed.rows[0]?.minutes===0&&parsed.rows[0].storage!==x.g1)deficit_state='zero_mismatch';
  else deficit_state='ready';
 }
 const rows=parsed.rows.map(p=>({...p,
  recovered_pct:deficit_state==='ready'?100*(p.storage-x.g1)/(x.g0-x.g1):null,
  initial_pct:comparable&&g0?100*p.storage/x.g0:null,
  tan_delta:comparable&&p.loss!==null&&p.storage>0?p.loss/p.storage:null
 }));
 return {scope:'declared_3itt_observation_arithmetic',engine_eligible:false,production_approved:false,report_compatible:false,
  identified,conditions,comparable,deficit_state,parse_status:parsed.status,error:parsed.error,line:parsed.line,
  rows,initial_loss_pct:comparable&&g0&&g1?100*(x.g0-x.g1)/x.g0:null};
}
// Numeric statements from publisher HTML, not digitized curves. IDs refer only
// to the study, NOT the application's L1/L2 levels. CC BY 4.0, adapted labels.
export const miningRecoveryStudy=Object.freeze({
 doi:'10.1007/s43452-025-01223-5',url:'https://doi.org/10.1007/s43452-025-01223-5',
 citation:'M. Paszkowski, S. Olsztyńska-Janus, P. A. Stelmaszek, M. Opałka. Arch. Civ. Mech. Eng. 25, 161 (2025).',
 title:'The impact of mining environment on selected functional properties of commercial greases thickened with lithium soap and calcium sulfonate',
 license:'https://creativecommons.org/licenses/by/4.0/',locator:'§§2, 3.5, 4.4; Eq. ΔR, Fig. 15 discussion',
 temperature_C:40,frequency_Hz:1,strain_pct:.08,shear_rate_s_1:100,load_min:480,recovery_min:60,replicates:3,
 observation_kind:'storage_modulus_deficit_recovered',raw_available:false,engine_eligible:false
});
export const miningRecoveryObservations=Object.freeze([
 {id:'L1',material:'Литиевая',condition:'Свежая',minutes:19,recovery_pct:null,reported_full:true},
 {id:'L2',material:'Литиевая',condition:'После эксплуатации',minutes:60,recovery_pct:39.7,reported_full:false},
 {id:'S1',material:'Кальций-сульфонатная',condition:'Свежая',minutes:60,recovery_pct:13.1,reported_full:false},
 {id:'S2',material:'Кальций-сульфонатная',condition:'После эксплуатации',minutes:60,recovery_pct:10.9,reported_full:false}
].map(x=>Object.freeze({...x,engine_eligible:false})));
