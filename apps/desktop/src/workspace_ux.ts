import type {CalcInput,Selection} from './types';

// A purpose is a presentation filter, not an engineering domain check.
export const operations:Record<string,{name:string;help:string;kinds:string[]}>={
  initial:{name:'Первичная заправка',help:'Заполнение нового или очищенного узла по зонам.',kinds:['initial_mass','initial_volume','factory_fill_mass','free_volume','seal_fill_mass']},
  relube:{name:'Пополнение',help:'Доза на одну операцию по подтверждённому пути подачи.',kinds:['relube_mass','relube_volume']},
  renewal:{name:'Замена смазки',help:'Удаление старой смазки, вытеснение, контроль обновления и специальные режимы; для вытеснения нужен подтверждённый отвод.',kinds:['initial_mass','maintenance_review']},
  interval:{name:'Периодичность',help:'Интервал пополнения с учётом условий эксплуатации.',kinds:['relube_interval']},
  life:{name:'Ресурс заводской смазки',help:'Ресурс заводской смазки и отдельные справочные модели ресурса; не интервал пополнения и не разрешение досмазывать закрытый подшипник.',kinds:['sealed_grease_life','grease_service_life']},
  auto:{name:'Автоматическая подача',help:'Расход, объёмная или массовая интенсивность, доза на цикл.',kinds:['average_feed','average_feed_volume','daily_feed_mass','continuous_feed_mass','continuous_feed_volume','stroke_count']},
};

// Compare structured values rather than object identity or insertion order.
// Unknown/NaN is not silently equated with null.
export function sameValue(a:unknown,b:unknown):boolean{
  if(Object.is(a,b))return true;
  if(a===null||b===null||typeof a!=='object'||typeof b!=='object')return false;
  if(Array.isArray(a)||Array.isArray(b))return Array.isArray(a)&&Array.isArray(b)&&a.length===b.length&&a.every((v,i)=>sameValue(v,b[i]));
  const x=a as Record<string,unknown>,y=b as Record<string,unknown>;
  const keys=Object.keys(x);
  return keys.length===Object.keys(y).length&&keys.every(k=>Object.hasOwn(y,k)&&sameValue(x[k],y[k]));
}
function sharedContext(input:CalcInput){
  const {methods,...shared}=input;
  return shared;
}
// Registry 'needs' is not a complete dependency graph (arithmetic and manual
// applicability can depend on additional shared fields). Until a complete
// contract is audited, changing the shared context invalidates ALL approvals.
// A local parameter change invalidates only its own method. Filters and adding
// another method do not invalidate existing unchanged selections.
export function editDraft(previous:CalcInput,patch:Partial<CalcInput>):CalcInput{
  const next={...previous,...patch};
  const sharedChanged=!sameValue(sharedContext(previous),sharedContext(next));
  const old=new Map(previous.methods.map(s=>[s.id,s]));
  const methods:Selection[]=next.methods.map(s=>{
    const prior=old.get(s.id);
    return sharedChanged||!prior||!sameValue(prior.params,s.params)?{...s,conditions_confirmed:false}:s;
  });
  return {...next,methods};
}
// The original report remains immutable. Historical confirmations do not
// authorize a new calculation under the currently loaded registry.
export function draftFromSnapshot(input:CalcInput):CalcInput{
  const copy=structuredClone(input);
  return {...copy,methods:copy.methods.map(s=>({...s,conditions_confirmed:false}))};
}
