import type {Report,Result,CalcInput} from './types';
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
