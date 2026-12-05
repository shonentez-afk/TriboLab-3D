// Presentation and quick-UI source limits only. No changes to method
// arithmetic, historical report contracts or persisted numeric values.
import type {FieldSpec} from './types';
const units:Record<string,string>={g:'г',h:'ч',kg:'кг',cm3:'см³','g/cm3':'г/см³','g/mm2':'г/мм²','cm3/kg':'см³/кг','cm3/h':'см³/ч','g/h':'г/ч','g/day':'г/сут','1/h':'ч⁻¹',rpm:'об/мин',mm:'мм','mm/s':'мм/с',kN:'кН',N:'Н',day:'сут',degC:'°C','1':'', '%':'%'};
export const engineeringUnit=(u?:string)=>u?units[u]??u:'';
export const decimal=(n:number,digits=6)=>n.toLocaleString('ru-RU',{maximumFractionDigits:n!==0&&Math.abs(n)<10**(-digits)?Math.min(20,Math.ceil(-Math.log10(Math.abs(n)))+2):digits});
const snr=['Q-SNR','PLAN-SNR-PAIR','T-SNR'];
// SNR Industry General Catalogue, pp.129–130 (indexed original text;
// screenshot unavailable). Graph axis limits, not a digitized curve.
export const SNR_REFERENCE='https://ntnsnr.ru/cataloguespdf/SNR_General_catalog.pdf#page=124';
export function sourceBounds(mid:string,f:FieldSpec):{min:number;max:number}|null{
 if(snr.includes(mid)&&f.key==='c'&&f.unit==='g/mm2')return {min:.001,max:.005};
 if(snr.includes(mid)&&f.key==='fb')return {min:100,max:100000};
 return null;
}
export function sourceInputIssue(mid:string,f:FieldSpec,value:unknown):string|null{
 const b=sourceBounds(mid,f);
 return b&&typeof value==='number'&&(value<b.min||value>b.max)?f.label+': вне диапазона оригинальной диаграммы ('+decimal(b.min)+'–'+decimal(b.max)+' '+engineeringUnit(f.unit)+'). Не экстраполировать.':null;
}
export function engineeringRange(mid:string,f:FieldSpec):string{
 if(f.type==='choice')return 'Выбор по категории источника';
 if(f.type!=='number')return 'По документу';
 const k=f.key,u=f.unit;
 const b=sourceBounds(mid,f);
 if(b)return decimal(b.min)+'–'+decimal(b.max)+' · ось диаграммы SNR';
 if(snr.includes(mid)&&['te','ta','tt'].includes(k))return 'Табличные категории: 0,8 / 0,5 / 0,3; условия сверить по оригиналу';
 if(f.min!=null&&f.min===f.max)return decimal(f.min)+' · фиксированное значение карточки';
 if(['bore_mm','outer_mm','width_mm','inner_width'].includes(k))return 'Размер точного исполнения по каталогу';
 if(['rpm','nmax','n_limit'].includes(k))return k==='rpm'?'Фактические обороты, не выше разрешённых для узла и смазки':'Предельные обороты точного исполнения по каталогу';
 if(k==='density')return 'Положительное значение из TDS точной смазки; не универсальная плотность';
 if(k==='temperature_c'&&['L-NSK-GENERAL','L-NSK-WIDE'].includes(mid))return 'Расчётная T: 70–'+(mid==='L-NSK-GENERAL'?'110':'130')+' °C; ниже 70 °C в формуле подстановка 70 °C. Проверить TDS';
 if(k==='temperature_c'&&mid==='L-JTEKT')return '50–120 °C для формулы; ниже 50 °C подстановка 50 °C';
 if(['temperature_c','housing_temp','temperature_limit'].includes(k))return 'По рабочему режиму, паспорту материала и условиям метода';
 if(k==='load_ratio'&&['L-NSK-GENERAL','L-NSK-WIDE','L-JTEKT'].includes(mid))return '0–'+decimal(f.max!)+' · ограничение модели';
 if(u==='%')return decimal(f.min??0,2)+'–'+decimal(f.max??100,2)+' · '+(f.min===0&&f.max===100?'физическая доля; выбрать по условиям':'границы карточки; сверить источник');
 if(k==='initial_fraction'&&mid==='T-NKE-INITIAL')return '0,5–0,6 (50–60% ресурса)';
 if(k==='k_space'&&['Q-NTN-VOL','Q-NTN-INIT'].includes(mid))return '28–61; только значения точной строки таблицы NTN, не произвольное число';
 if(k==='base_interval'&&mid==='T-NTN-MANUAL')return '300–30 000 ч · область реализации; считать по оригинальной диаграмме';
 if(k==='hours_day')return 'До 24 ч/сут; фактическое время';
 if(['annual_hours','operating_hours'].includes(k))return '0–8 760 ч/год (8 784 в високосный год)';
 if(['supports','strokes','done'].includes(k))return 'Целое число по факту';
 if(k==='multiplier'&&['Q-PURGE','Q-KLUBER-PURGE-VOLUME'].includes(mid))return '1–3 · только при подтверждённом отводе и технологии';
 if(k==='kp'&&mid==='T-NSK')return '0,45 / 0,65 / 1 / 1,5; по таблице точного типа и нагрузки';
 if(k==='k'&&mid==='Q-SKF-CONTINUOUS')return '0,3–0,5 · специальный режим';
 if(k==='k'&&mid==='Q-KLUBER-CONTINUOUS')return '0,5–20 · только специальный режим';
 if(['cm3','kg','g','g/h','cm3/h','g/day','kN','N','mm/s'].includes(u??''))return 'Фактическое измеренное или расчётное значение; по точному узлу';
 if(u==='h'||u==='day')return 'По применимой методике, графику или режиму оборудования';
 return 'По таблице/графику точной редакции; универсальный диапазон не установлен';
}
export function sourceHint(mid:string,f:FieldSpec):string|undefined{
 if(sourceBounds(mid,f))return engineeringRange(mid,f)+'; '+(f.key==='c'?'интервал Fc 10–10 000 ч. Пример: 276 ч → c = 0,0028 (не норма для другого узла).':'график по типу и отношению n/nmax 0,05–1.');
 if(snr.includes(mid)&&['te','ta','tt'].includes(f.key))return engineeringRange(mid,f);
 return undefined;
}
