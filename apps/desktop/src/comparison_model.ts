import type {Report,Result,CalcInput,Method} from './types';
import {sameValue} from './workspace_ux';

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
export type ComparisonState='pending'|'current'|'stale'|'historical';
export type ComparisonEvidence={report:Report;method:Method;invalidated:boolean};
export type ComparisonCache=Record<string,ComparisonEvidence>;
export type ComparisonRow={id:string;method?:Method;state:ComparisonState;report?:Report;result?:Result;reason:string};

function shared(input:CalcInput){const {methods,...rest}=input;return rest;}
function sameInputs(report:Report,input:CalcInput,id:string){
 const old=report.input.methods.find(s=>s.id===id),now=input.methods.find(s=>s.id===id);
 return !!old&&!!now&&sameValue(old,now)&&sameValue(shared(report.input),shared(input));
}
export function collectComparison(cache:ComparisonCache,report:Report,methods:Method[]):ComparisonCache{
 const next={...cache};
 for(const result of report.results){
   const method=methods.find(m=>m.id===result.method_id);
   if(method&&method.review!=='blocked_source')next[result.method_id]={report,method,invalidated:false};
 }
 return next;
}
// Conservatively invalidate all shared inputs until each method's complete
// dependency contract is audited. Other method selections/parameters are
// independent. A reverted edit does not silently re-authorize a result.
export function invalidateComparison(cache:ComparisonCache,input:CalcInput):ComparisonCache{
 let next=cache;
 for(const [id,e] of Object.entries(cache)){
   if(!e.invalidated&&!sameInputs(e.report,input,id)){
     if(next===cache)next={...cache};
     next[id]={...e,invalidated:true};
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
   if(e.invalidated||!method||method.review==='blocked_source'||!sameValue(method,e.method)||!sameInputs(e.report,input,id))
     return {id,method,state:'stale',report:e.report,reason:'Устарел: изменились исходные данные, параметры, подтверждение или источник. Требуется пересчёт.'};
   const result=e.report.results.find(r=>r.method_id===id);
   return result?{id,method,state:'current',report:e.report,result,reason:'Последний ответ ядра для неизменённых условий.'}:{id,method,state:'pending',reason:'Нет результата.'};
 });
}
export function selectedGroups(report:Report,ids?:ReadonlySet<string>){
 return compatibleGroups(report).flatMap(g=>{
   const rows=ids?g.rows.filter(r=>ids.has(r.method_id)):g.rows;
   return rows.length>=2?[{...g,rows}]:[];
 });
}
