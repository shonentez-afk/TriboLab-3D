import type {Report,Result,CalcInput,Method} from './types';
import {sameValue} from './workspace_ux';
import contracts from './comparison_dependencies.json';

// Never derive a new comparison group from a matching unit, or from the
// current registry. Only use groups carried in the verified report.
export function compatibleGroups(report:Report){
  return report.comparisons.flatMap((group,index)=>{
    const rows=group.methods.map(id=>report.results.find(r=>r.method_id===id));
    const valid=rows.filter((r):r is Result=>!!r&&r.kind===group.kind&&r.basis===group.basis&&r.unit===group.unit&&r.status==='conditional'&&r.value!==null&&Number.isFinite(r.value));
    if(valid.length<2||valid.length!==rows.length||new Set(group.methods).size!==rows.length)return [];
    return [{group,index,rows:valid}];
  });
}
export function resultRelation(a:Result|undefined,b:Result|undefined):'absent'|'not_numeric'|'different_basis'|'same_basis'{
  if(!a||!b)return 'absent';
  if(a.status!=='conditional'||b.status!=='conditional'||a.value===null||b.value===null||!Number.isFinite(a.value)||!Number.isFinite(b.value))return 'not_numeric';
  return a.kind===b.kind&&a.basis===b.basis&&a.unit===b.unit?'same_basis':'different_basis';
}
export type InputDifference={key:string;label:string;A:unknown;B:unknown;equal:boolean};
export function inputDifferences(a:CalcInput,b:CalcInput):InputDifference[]{
  const rows:{key:string;label:string;A:unknown;B:unknown}[]=[
    {key:'bearing',label:'Подшипник / исполнение',A:a.bearing,B:b.bearing},
    {key:'assembly',label:'Корпус / полости / маршруты',A:a.assembly,B:b.assembly},
    {key:'grease',label:'Смазка / свойства',A:a.grease,B:b.grease},
    {key:'rpm',label:'Обороты, об/мин',A:a.rpm,B:b.rpm},
    {key:'temperature_c',label:'Рабочая температура, °C',A:a.temperature_c,B:b.temperature_c},
    {key:'same_grease',label:'Та же заводская смазка',A:a.same_grease,B:b.same_grease},
    {key:'grease_compatible',label:'Применимость материала',A:a.grease_compatible,B:b.grease_compatible},
    {key:'methods',label:'Методы / параметры / подтверждения',A:a.methods,B:b.methods},
  ];
  return rows.map(row=>({...row,equal:sameValue(row.A,row.B)}));
}
// Copy evidence as inputs, not an authorization from an archived result.
// It is deliberately conservative until the per-method contract is complete.
export function copyScenarioDraft(report:Report):CalcInput{
  const input=structuredClone(report.input);
  return {...input,same_grease:null,grease_compatible:null,methods:input.methods.map(s=>({...s,conditions_confirmed:false}))};
}

// H4: independent presentation selection. Cache only the actual immutable
// engine response. Never construct a passport or group by unit alone.
export type ComparisonState='pending'|'current'|'arithmetic'|'stale'|'historical';
export type ComparisonEvidence={report:Report;method:Method;invalidated:boolean;invalidatedReason?:string};
export type ComparisonCache=Record<string,ComparisonEvidence>;
export type ComparisonRow={id:string;method?:Method;state:ComparisonState;report?:Report;result?:Result;reason:string};

function shared(input:CalcInput){const {methods,...rest}=input;return rest;}
const contextLabels:Record<string,string>={bearing:'Подшипник / исполнение / источник',assembly:'Корпус / маршруты / полости / источник',grease:'Материал / свойства / источник',rpm:'Обороты',temperature_c:'Температура',same_grease:'Исходная смазка',grease_compatible:'Совместимость материала'};
type ContextMatch={state:'current'|'arithmetic'|'stale';reason:string};
function validRpm(v:unknown){return typeof v==='number'&&Number.isFinite(v)&&v>=0&&v<=1e7;}
function auditedArithmeticPilot(e:ComparisonEvidence,id:string){
 const registry=e.report.revision===contracts.report_revision?contracts.pilots:e.report.revision===contracts.historical.report_revision?contracts.historical.pilots:null;
 const pilot=registry?.[id as keyof typeof contracts.pilots];
 const r=e.report.results.find(x=>x.method_id===id);
 return !!pilot&&e.method.id===id&&
  e.method.revision===pilot.revision&&e.method.kind===pilot.kind&&e.method.review===pilot.review&&
  contracts.rpm_audit.categories.not_read.includes(id)&&sameValue(e.method.needs,pilot.needs)&&sameValue(pilot.ignored,['rpm'])&&
  !!r&&r.status==='conditional'&&r.value!==null&&Number.isFinite(r.value);
}
function finiteBetween(v:unknown,lo:number,hi:number):v is number{
 return typeof v==='number'&&Number.isFinite(v)&&v>=lo&&v<=hi;
}
function inKnownMaterialRange(input:CalcInput){
 const lo=input.grease.t_min,hi=input.grease.t_max;
 return finiteBetween(lo,-100,500)&&finiteBetween(hi,-100,500)&&lo<=hi&&finiteBetween(input.temperature_c,lo,hi);
}
const greaseLabels:Record<string,string>={name:'наименование',nlgi:'NLGI',penetration:'пенетрация',penetration_min:'нижняя граница пенетрации',penetration_max:'верхняя граница пенетрации',penetration_standard:'стандарт пенетрации',density:'плотность',base_oil:'базовое масло',thickener:'загуститель',nu40:'вязкость ν40',nu100:'вязкость ν100',t_min:'нижняя температурная граница',t_max:'верхняя температурная граница',reference:'TDS / источник'};
function materialReason(before:CalcInput,after:CalcInput,id:string){
 const a=before.grease as unknown as Record<string,unknown>,b=after.grease as unknown as Record<string,unknown>;
 const keys=[...new Set([...Object.keys(a),...Object.keys(b)])].filter(k=>!sameValue(a[k],b[k])||Object.hasOwn(a,k)!==Object.hasOwn(b,k));
 const parts=keys.map(k=>greaseLabels[k]??k);
 const d=contracts.material_audit.density_categories;
 if(keys.includes('density')){
   if(d.required_scalar.includes(id))parts.push('плотность входит в расчёт');
   else if(d.required_guard.includes(id))parts.push('плотность ограничивает область формулы');
   else if(d.optional_mass_equivalent.includes(id))parts.push('плотность меняет массовый эквивалент');
   else parts.push('требуется повторная сверка материала, даже при неизменной формуле');
 }
 if(keys.includes('base_oil')&&contracts.material_audit.hot_mineral_guard.includes(id))parts.push('выше 70 °C проверяется минеральное базовое масло');
 return 'Материал / свойства / источник: '+(parts.join(', ')||'изменена карточка');
}
const bearingLabels:Record<string,string>={designation:'обозначение',family:'тип подшипника',bore_mm:'внутренний диаметр d',outer_mm:'наружный диаметр D',width_mm:'ширина',width_kind:'вид ширины B/T/H',construction:'открытое / закрытое исполнение',serviceable:'обслуживаемость',side:'боковая подача',ring:'подача через кольцо',metal_cage:'сепаратор',housing_applicable:'применимость корпуса',single_row_deep_groove:'однорядное радиальное исполнение',reference:'источник / ревизия'};
function bearingReason(before:CalcInput,after:CalcInput,id:string){
 const a=before.bearing as unknown as Record<string,unknown>,b=after.bearing as unknown as Record<string,unknown>;
 const keys=[...new Set([...Object.keys(a),...Object.keys(b)])].filter(k=>!sameValue(a[k],b[k])||Object.hasOwn(a,k)!==Object.hasOwn(b,k));
 const parts=keys.map(k=>{
   const label=k==='width_mm'?'ширина '+String(after.bearing.width_kind):bearingLabels[k]??k;
   const groups:Record<'scalar'|'trace_or_branch'|'guard'|'planning'|'not_read'|'blocked',string[]>|undefined=contracts.bearing_audit.dimensions[k as keyof typeof contracts.bearing_audit.dimensions];
   if(!groups)return label;
   if(groups.scalar.includes(id))return label+' (входит в число)';
   if(groups.trace_or_branch.includes(id))return label+' (трасса / область расчёта)';
   if(groups.guard.includes(id))return label+' (ограничение применимости)';
   if(groups.planning.includes(id))return label+' (дополнительные расчёты)';
   return label+' (требуется сверка узла и условий)';
 });
 return 'Подшипник / исполнение / источник: '+(parts.join(', ')||'изменена карточка');
}
const assemblyLabels:Record<string,string>={family:'тип корпуса',designation:'исполнение корпуса',bearing_ref:'точная связь с подшипником',reference:'источник корпуса / объёмов',origin:'происхождение данных',seal:'уплотнения',end_cover:'торцевая крышка',preferred_route:'предпочтительный маршрут',seal_zone:'выбранная сторона уплотнения',bearing_volume:'свободный объём подшипника',housing_left_volume:'левая полость корпуса',housing_right_volume:'правая полость корпуса',seal_left_volume:'левая полость уплотнения',seal_right_volume:'правая полость уплотнения'};
const routeLabels:Record<string,string>={side_left:'левый боковой вход',side_right:'правый боковой вход',ring:'подача через кольцо',seal_left:'левое уплотнение',seal_right:'правое уплотнение',escape:'отвод старой смазки'};
const portLabels:Record<string,string>={state:'состояние',reference:'источник / подтверждение',position_mm:'координаты',axis:'ориентация'};
function changedKeys(a:Record<string,unknown>,b:Record<string,unknown>){
 return [...new Set([...Object.keys(a),...Object.keys(b)])].filter(k=>!sameValue(a[k],b[k])||Object.hasOwn(a,k)!==Object.hasOwn(b,k));
}
function assemblyReason(before:CalcInput,after:CalcInput,id:string){
 const a=before.assembly,b=after.assembly;
 if(!a||!b)return 'Корпус / маршруты / полости / источник: изменено наличие карточки узла';
 const keys=changedKeys(a as unknown as Record<string,unknown>,b as unknown as Record<string,unknown>);
 const c=contracts.assembly_audit;
 const parts=keys.flatMap(k=>{
   if(k==='ports'){
     if(!a.ports||!b.ports||typeof a.ports!=='object'||typeof b.ports!=='object')return ['наличие карточки маршрутов'];
     const routes=changedKeys(a.ports as Record<string,unknown>,b.ports as Record<string,unknown>);
     return routes.map(route=>{
       const x=a.ports[route as keyof typeof a.ports],y=b.ports[route as keyof typeof b.ports];
       const fields=x&&y?changedKeys(x as unknown as Record<string,unknown>,y as unknown as Record<string,unknown>).map(f=>portLabels[f]??f).join(', '):'наличие записи';
       return (routeLabels[route]??route)+': '+fields;
     });
   }
   const label=assemblyLabels[k]??k;
   if(k==='bearing_volume'&&c.bearing_volume_match.includes(id))return [label+' (сверка с объёмом метода)'];
   if((k==='housing_left_volume'||k==='housing_right_volume')&&c.housing_total_match.includes(id))return [label+' (сумма полостей должна совпасть с методом)'];
   if((k==='seal_left_volume'||k==='seal_right_volume')&&c.selected_seal_volume_match.includes(id))return [label+' (сверка выбранной стороны)'];
   return [label];
 });
 return 'Корпус / маршруты / полости / источник: '+(parts.join(', ')||'изменена карточка');
}
function temperatureReason(input:CalcInput,id:string){
 const t=input.temperature_c,lo=input.grease.t_min,hi=input.grease.t_max,c=contracts.temperature_audit.categories;
 if(!finiteBetween(t,-100,500))return 'Температура: отсутствует или вне диапазона входных данных';
 if((lo!==null&&t<lo)||(hi!==null&&t>hi))return 'Температура: вне указанного диапазона смазки';
 if(c.scalar.includes(id))return 'Температура: входит в арифметику или температурные ограничения методики';
 if(c.method_guard.includes(id))return 'Температура: дополнительное ограничение методики';
 if(c.manual_housing_temperature.includes(id))return 'Температура: диапазон материала и отдельная проверка температуры / поправки корпуса';
 return 'Температура: диапазон материала и применимость исходных условий'+(!inKnownMaterialRange(input)?' (полный диапазон не подтверждён)':'');
}
// A reviewed exception preserves only the arithmetic of the original
// passport, not an engineering approval or a newly valid full passport.
// Never derive exceptions from equal numbers or a registry "needs" list.
function contextMatch(e:ComparisonEvidence,input:CalcInput,id:string):ContextMatch{
 const old=e.report.input.methods.find(s=>s.id===id),now=input.methods.find(s=>s.id===id);
 const reasons:string[]=[];
 if(!old||!now)reasons.push('Изменён выбор метода для расчёта');
 else{
   if(!sameValue(old.params,now.params)){
     const changed=[...new Set([...Object.keys(old.params),...Object.keys(now.params)])].filter(k=>!sameValue(old.params[k],now.params[k])||Object.hasOwn(old.params,k)!==Object.hasOwn(now.params,k));
     reasons.push('Параметры метода: '+changed.map(k=>{const f=e.method.fields.find(f=>f.key===k);return (f?.label??k)+(f?.type==='text'?' (источник / обоснование)':'');}).join(', '));
   }
   if(old.conditions_confirmed!==now.conditions_confirmed)reasons.push('Подтверждение условий');
 }
 const before=shared(e.report.input) as Record<string,unknown>,after=shared(input) as Record<string,unknown>;
 const changed=[...new Set([...Object.keys(before),...Object.keys(after)])].filter(k=>!sameValue(before[k],after[k])||Object.hasOwn(before,k)!==Object.hasOwn(after,k));
 const onlyRpm=!reasons.length&&changed.length===1&&changed[0]==='rpm'&&validRpm(before.rpm)&&validRpm(after.rpm)&&auditedArithmeticPilot(e,id);
 if(onlyRpm)return {state:'arithmetic',reason:'Обороты не входят в проверенную арифметику этой карточки. Показано прежнее значение при неизменных собственных параметрах. Их применимость к новому режиму не подтверждена. Паспорт не обновлён; не производственная норма.'};
 const onlyTemperature=!reasons.length&&changed.length===1&&changed[0]==='temperature_c'&&
   contracts.temperature_audit.bounded_old_arithmetic.includes(id)&&auditedArithmeticPilot(e,id)&&
   inKnownMaterialRange(e.report.input)&&inKnownMaterialRange(input);
 if(onlyTemperature)return {state:'arithmetic',reason:'Температура изменилась внутри указанного диапазона материала; в проверенную арифметику этой карточки она не входит. Показано прежнее значение. Применимость исходных параметров к новому режиму не подтверждена. Паспорт не обновлён; не производственная норма.'};
 if(changed.length)reasons.push(...changed.map(k=>k==='grease'?materialReason(e.report.input,input,id):k==='temperature_c'?temperatureReason(input,id):k==='bearing'?bearingReason(e.report.input,input,id):k==='assembly'?assemblyReason(e.report.input,input,id):contextLabels[k]??k));
 return reasons.length?{state:'stale',reason:reasons.join('; ')}:{state:'current',reason:'Последний ответ ядра для неизменённых условий.'};
}
export function collectComparison(cache:ComparisonCache,report:Report,methods:Method[]):ComparisonCache{
 const next={...cache};
 for(const result of report.results){
   const method=methods.find(m=>m.id===result.method_id);
   if(method&&method.review!=='blocked_source')next[result.method_id]={report,method,invalidated:false};
 }
 return next;
}
// Conservative fallback for all non-audited methods and all other fields.
// Only explicitly audited arithmetic cards can retain their old
// scalar after a valid audited RPM-only or bounded temperature-only edit,
// never as a new passport.
export function invalidateComparison(cache:ComparisonCache,input:CalcInput):ComparisonCache{
 let next=cache;
 for(const [id,e] of Object.entries(cache)){
   const match=contextMatch(e,input,id);
   if(!e.invalidated&&match.state==='stale'){
     if(next===cache)next={...cache};
     next[id]={...e,invalidated:true,invalidatedReason:match.reason};
   }
 }
 return next;
}
export function comparisonRows(ids:string[],cache:ComparisonCache,input:CalcInput,methods:Method[],historical:Report|null):ComparisonRow[]{
 return ids.map(id=>{
   const method=methods.find(m=>m.id===id);
   if(historical){
     const result=historical.results.find(r=>r.method_id===id);
     return result?{id,method,state:'historical',report:historical,result,reason:'Исторический паспорт; не текущая норма.'}:{id,method,state:'pending',reason:'Нет результата в открытом паспорте.'};
   }
   const e=cache[id];
   if(!e)return {id,method,state:'pending',reason:!method||method.review==='blocked_source'?'Метод недоступен для нового расчёта.':'Результат не рассчитан в текущем сеансе. Откройте методику.'};
   const match=contextMatch(e,input,id);
   const sourceChanged=!method||method.review==='blocked_source'||!sameValue(method,e.method);
   if(e.invalidated||sourceChanged||match.state==='stale'){
     const reasons=[e.invalidatedReason,sourceChanged?'Ревизия, содержание или доступность карточки источника':null,match.state==='stale'?match.reason:null].filter((v):v is string=>!!v);
     return {id,method,state:'stale',report:e.report,reason:'Устарел: '+([...new Set(reasons)].join('; ')||'значимый ввод был изменён')+'. Требуется пересчёт.'};
   }
   const result=e.report.results.find(r=>r.method_id===id);
   return result?{id,method,state:match.state,report:e.report,result,reason:match.reason}:{id,method,state:'pending',reason:'Нет результата.'};
 });
}
export function selectedGroups(report:Report,ids?:ReadonlySet<string>){
 return compatibleGroups(report).flatMap(g=>{
   const rows=ids?g.rows.filter(r=>ids.has(r.method_id)):g.rows;
   return rows.length>=2?[{...g,rows}]:[];
 });
}
