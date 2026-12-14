// 4D.4: tabulated laboratory aging observations, NOT aging kinetics.
// Adapted from Dokter & Osara (2026), J Tribol 148(2), 024603,
// accepted author manuscript, Table 3, p.8, reproduced there from 2025 experiments.
// Repository declares CC BY 4.0; Russian labels, data structure and descriptive arithmetic.
// Source text/table inspected, page-image verification pending. No digitization or raw data.
export const agingSource=Object.freeze({
 id:'dokter-osara-2026-table3',revision:'accepted-text-v1',
 authors:'J. Dokter, J. A. Osara',
 title:'On the thermal degradation of lubricant grease: Degradation analysis',
 publication:'Journal of Tribology 148(2), 024603 (2026)',
 doi:'10.1115/1.4069430',url:'https://doi.org/10.1115/1.4069430',
 repository_url:'https://research.utwente.nl/en/publications/on-the-thermal-degradation-of-lubricant-grease-degradation-analys/',
 manuscript_url:'https://ris.utwente.nl/ws/portalfiles/portal/504676494/trib-25-1200.pdf',
 experiment_doi:'10.1115/1.4068738',experiment_url:'https://doi.org/10.1115/1.4068738',
 locator:'§3, Table 3, p.8 (accepted author manuscript)',
 license:'CC BY 4.0',license_url:'https://creativecommons.org/licenses/by/4.0/',
 oven_temperature_C:130,environment:'Азотная атмосфера вакуумной печи',
 measurement_temperature_C:null,uncertainty:null,raw_available:false,
 transcription_status:'text_verified_visual_pending',engine_eligible:false
});
export const agingDays=Object.freeze([0,10,20,30]);
export const agingMetrics=Object.freeze([
 Object.freeze({id:'yield',label:'Предел текучести',symbol:'τᵧ',unit:'Па',note:'Определён по протоколу авторов; не универсальный предел текучести HB для рабочего узла.'}),
 Object.freeze({id:'storage',label:'Модуль накопления',symbol:'G′',unit:'кПа',note:'Модуль исследованного образца; не переменная структуры L2.'}),
 Object.freeze({id:'heat',label:'Удельная теплоёмкость',symbol:'c',unit:'Дж/(кг·К)',note:'Свойство после выдержки; это не зависимость cp(T) и не температура измерения.'}),
 Object.freeze({id:'bleed',label:'Показатель выделения масла',symbol:'dᵦ',unit:'мм',note:'Показатель авторского испытания в миллиметрах, не массовый процент и не скорость выделения масла.'}),
 Object.freeze({id:'strain',label:'Коэффициент термической деформации',symbol:'αᵧ',unit:'1/кК',note:'Единица сохранена из таблицы. Не коэффициент объёмного расширения β и не плотность.'})
]);
const data=[
 ['Li/M','Литиевая · минеральное масло',3.0,[
  [30.72,1684,57.48,1.372,51.59],
  [30.22,2222,58.38,1.567,48.86],
  [30.96,1885,51.61,2.248,65.55],
  [30.22,1814,55.43,1.409,69.16]]],
 ['Li/SS','Литиевая · полусинтетическое масло',2.5,[
  [35.73,2658,55.07,.6501,53.07],
  [34.21,2051,61.84,.6639,164.8],
  [34.97,2290,82.92,.6479,172.2],
  [35.47,2071,86.05,.5871,147.0]]],
 ['PU/E','Полимочевинная · синтетический эфир',2.5,[
  [22.98,2429,46.46,1.043,45.90],
  [22.98,2035,151.8,.5765,283.0],
  [23.48,1954,46.06,.6348,214.6],
  [25.48,1658,53.06,.8630,287.6]]]
];
export const agingSamples=Object.freeze(data.map(([sample,label,nlgi,rows])=>Object.freeze({
 id:agingSource.id+':'+sample,sample,label,nlgi,commercial_name:null,batch:null,
 source_id:agingSource.id,engine_eligible:false,production_approved:false,
 rows:Object.freeze(rows.map(([bleed,heat,storage,strain,yieldStress],i)=>Object.freeze({
 day:agingDays[i],bleed,heat,storage,strain,yield:yieldStress,
 oven_temperature_C:130,measurement_temperature_C:null,uncertainty:null
 })))
})));
export function agingPoint(id,day){
 return agingSamples.find(p=>p.id===id)?.rows.find(p=>p.day===day)??null;
}
// Returns a new read-only descriptive comparison of exact tabulated times only.
export function agingComparison(metric){
 const m=agingMetrics.find(p=>p.id===metric);
 if(!m)return null;
 const samples=agingSamples.map(p=>{
  const fresh=p.rows[0][metric];
  const rows=p.rows.map(row=>Object.freeze({day:row.day,value:row[metric],change_pct:100*(row[metric]-fresh)/fresh}));
  const diffs=rows.slice(1).map((row,i)=>row.value-rows[i].value);
  return Object.freeze({id:p.id,sample:p.sample,label:p.label,nlgi:p.nlgi,
   rows:Object.freeze(rows),nonmonotonic:diffs.some(d=>d>0)&&diffs.some(d=>d<0)});
 });
 return Object.freeze({scope:'published_oven_aging_observations',metric:m,
  samples:Object.freeze(samples),engine_eligible:false,production_approved:false,report_compatible:false,
  interpolation:false,life_prediction:false});
}
