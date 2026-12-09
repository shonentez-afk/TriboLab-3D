// UI-only error routing. Physical model functions remain the authoritative gate.
export class FieldInputError extends Error {
 constructor(field,message,row){super(message);this.name='FieldInputError';this.field=field;if(row!=null)this.row=row}
}
export const fail=(field,message,row)=>{throw new FieldInputError(field,message,row)};
export function csvLine(message){const m=String(message).match(/(?:^|[\s·])Строка (\d+):/);return m?Number(m[1]):undefined}
export function lineRange(raw,row){
 if(!Number.isInteger(row)||row<1)return null;
 const matches=[...String(raw).matchAll(/[^\r\n]*(?:\r\n|\r|\n|$)/g)].filter(m=>m[0].length>0);
 const m=matches[row-1];
 if(!m)return row===matches.length+1&&/[\r\n]$/.test(raw)?[raw.length,raw.length]:null;
 return [m.index,m.index+m[0].replace(/[\r\n]+$/,'').length];
}
export function asProblem(e,field){
 if(e==null||e==='')return null;
 const message=e instanceof Error?e.message:String(e);
 return {message,field:e instanceof FieldInputError?e.field:field,row:e instanceof FieldInputError?e.row:undefined};
}
export function fromCsv(e,field){const msg=e instanceof Error?e.message:String(e);return new FieldInputError(field,msg,csvLine(msg))}
export function checked(raw,field,label,min=-Infinity,max=Infinity,integer=false){
 if(typeof raw!=='string'||!raw.trim())fail(field,'Не задано: '+label);
 const v=Number(raw.replace(',','.'));
 if(!Number.isFinite(v))fail(field,'Некорректное число: '+label);
 if(v<min||v>max)fail(field,min===Number.MIN_VALUE&&max===Infinity?label+': значение должно быть больше нуля.':label+': допустимый диапазон '+(Number.isFinite(min)?min:'−∞')+' … '+(Number.isFinite(max)?max:'+∞'));
 if(integer&&!Number.isInteger(v))fail(field,label+': требуется целое число');
 return v
}
export function required(raw,field,label){if(typeof raw!=='string'||!raw.trim())fail(field,'Не задано: '+label);return raw.trim()}
const fieldMap={
 density:{'ρref > 0 кг/м³':'rho','β, 1/K':'beta',Tmin:'Tmin',Tmax:'Tmax','Tref в диапазоне':'Tref','T в диапазоне измерений':'T'},
 penetration:{'Пенетрация до':'before','Пенетрация после':'after'},
 pipe:{'R > 0 м':'R','L > 0 м':'L','Δp ≥ 0 Па':'dp','τy ≥ 0 Па':'tau','K > 0':'K','n 0.1–2':'n'},
 heat:{T0:'T0',Ta:'Ta',n:'rpm','M ≥ 0 Н·м':'M','Pother ≥ 0 Вт':'other','H ≥ 0 Вт/К':'H','C > 0 Дж/К':'C','t ≥ 0 с':'seconds'},
 ehl:{'U > 0':'U','G > 0':'G','W > 0':'W','k 1–8':'k','Rx > 0 м':'Rx','Rq1 ≥ 0 м':'rq1','Rq2 ≥ 0 м':'rq2','Нужна ненулевая суммарная шероховатость':'rq1'}
};
export function physicalProblem(id,e){const message=e instanceof Error?e.message:String(e);return asProblem(e,fieldMap[id]?.[message])}
export function checkRheometer({model,T,tau,K,n,lo,hi},fit){
 checked(T,'T','Температура испытания, °C');
 if(fit)return;
 if(model!=='PowerLaw')checked(tau,'tau','Предел текучести, Па',0,1e7);
 checked(K,'K','K или μ',Number.MIN_VALUE);
 if(model==='HB'||model==='PowerLaw')checked(n,'n','Показатель течения n',.1,2);
 const a=checked(lo,'lo','Нижняя скорость сдвига, с⁻¹',Number.MIN_VALUE);
 const b=checked(hi,'hi','Верхняя скорость сдвига, с⁻¹',Number.MIN_VALUE);
 if(b<=a)fail('hi','Верхняя скорость сдвига должна быть больше нижней.');
}
export function checkPenProtocol(p,state,decimal){
 for(const [key,label] of [['method','Метод / редакция протокола'],['cone','Тип, масштаб и чертёж конуса']])required(p[key],key,label);
 const n=(key,label,min,max)=>{
  try{decimal(p[key])}catch(e){fail(key,label+': '+e.message)}
  return checked(p[key],key,label,min,max)
 };
 n('mass_g','Масса подвижной сборки, г',.001,10000);
 n('cup_mm','Внутренний диаметр чашки, мм',.01,1000);
 n('depth_mm','Высота образца, мм',.01,1000);
 n('T_C','Температура образца, °C',-100,300);
 if(!['unworked','worked60','prolonged','research'].includes(state))fail('state','Выберите подготовку образца.');
 const strokes=n('strokes','Двойные ходы обработки',0,10000000);
 if(!Number.isInteger(strokes)||(state==='unworked'&&strokes!==0)||(state==='worked60'&&strokes!==60)||(state==='prolonged'&&strokes<=60))fail('strokes','Число двойных ходов не соответствует подготовке образца.');
 required(p.instrument,'instrument','Прибор / запись калибровки');
}
export function checkCycle(d){
 checked(d.T0,'T0','Начальная T, °C',-100,300);
 checked(d.C,'C','Теплоёмкость, Дж/К',.001,1e12);
 if(d.oil){
  const mass=checked(d.mass,'mass','Начальная масса всего образца, г',0,1e9);
  const fraction=checked(d.fraction,'fraction','Массовая доля масла, %',0,100);
  const reservoir=checked(d.reservoir,'reservoir','Свободное масло в резервуаре, г',0,1e9);
  const contact=checked(d.contact,'contact','Исходное масло в контакте, г',0,1e9);
  if(reservoir/1000+contact/1000>(mass/1000)*(fraction/100)+1e-15)fail('contact','Сумма свободного масла в резервуаре и контакте превышает исходное содержание масла. Проверьте массы и долю.');
 }
 let total=0;
 for(const [i,p] of d.phases.entries()){
  const n=(key,label,min,max)=>checked(p[key],'phase-'+i+'-'+key,'Этап '+(i+1)+' · '+label,min,max);
  if(/[\u0000-\u001f]/.test(p.name))fail('phase-'+i+'-name','Этап '+(i+1)+': название не должно содержать управляющих символов.');
  total+=n('seconds','Длительность, с',.001,1e7);
  if(total>1e7)fail('phase-'+i+'-seconds','Суммарная длительность превышает 10^7 с.');
  n('rpm','Обороты со знаком, об/мин',-100000,100000);
  n('Ta','T среды, °C',-100,300);n('M','Момент трения, Н·м',0,1e7);
  n('other','Прочие теплопритоки, Вт',0,1e9);n('H','Теплоотдача, Вт/К',0,1e9);
  if(d.oil)for(const [k,l] of [['bleed','Связанное → резервуар'],['supply','Резервуар → контакт'],['loss','Контакт → потери']])n(k,l+', 1/ч',0,36000);
 }
}
export function checkL2(d){
 const n=(key,label,min,max)=>checked(d[key],key,label,min,max);
 const R=n('R','Внутренний радиус слоя R, мм',5,1000);
 n('B','Длина участка B, мм',5,500);
 const h=n('h','Начальная толщина h, мм',0,Infinity);
 if(h/1000>.1*(R/1000))fail('h','Начальная толщина h не должна превышать 0,1 R.');
 const T=n('T','Температура T, °C',-100,300);
 n('rpm','Обороты (со знаком), об/мин',-10000,10000);
 n('tilt','Наклон оси, °',-90,90);n('traction','Тяга поверхности, Па/(об/мин)',0,10);
 n('swirl','Доля вращения массы',0,1);n('feed','Подача, г/с',0,100);n('drain','Отвод, г/с',0,100);
 n('feedAngle','Азимут подачи, °',-360,360);
 for(const side of ['A','B']){
  required(d['name'+side],'name'+side,'Название образца '+side);
  const q=(key,label,min,max)=>n(side+key,side+' · '+label,min,max);
  const a=q('aT','T₁, °C',-100,300),b=q('bT','T₂, °C',-100,300);
  if(b<=a)fail(side+'bT',side+': T₂ должна быть больше T₁.');
  if(T<a||T>b)fail('T',side+': рабочая T вне двух температурных наборов HB. Проверьте T, T₁ и T₂.');
  for(const [slot,sub] of [['a','₁'],['b','₂']]){
   q(slot+'tau','τy'+sub+', Па',0,5000);q(slot+'K','K'+sub+', Па·сⁿ',.01,5000);q(slot+'n','n'+sub,.1,2);
  }
  q('rho20','ρ при 20 °C, кг/м³',300,2000);q('beta','β, 1/К',0,.003);
  q('tRec','tRec, с',.1,1e5);q('kBreak','kBreak',0,10);q('residual','Остаточная доля',0,1);
 }
}
