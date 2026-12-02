// Explicit, manually curated nominal-reference associations only.
// No OEM geometry identity, bore inference, suffix stripping or flow path.
import type {CalcInput} from './types';
export type CadIndexRow={id:string;manifest:string;manifest_sha256:string;title:string;kind:string;designation:string;family:string;construction:string;dimensions:number[]|null;kitIds:string[];license:string;author:string};
export type CadContext={label:string;input:CalcInput;sha:string|null;kitId:string|null};
const key=(s:string)=>s.toUpperCase().replace(/\s+/g,'');
export function nominalRelation(row:CadIndexRow,c:CadContext):string|null{
 const b=c.input.bearing,a=c.input.assembly;
 if(row.kind==='mounted'){
   // An exact catalog kit may reference a separately labelled generic
   // analogue; not a claim that the analogue fits or is its manufacturer.
   if(c.kitId&&row.kitIds.includes(c.kitId)&&a?.family===row.family)return 'Типовой аналог комплекта, не OEM';
   if(a?.family===row.family&&key(a.designation)===key(row.designation))return 'Одноимённая справочная модель узла, посадка не подтверждена';
   return null;
 }
 if(row.kind==='housing')return a?.family===row.family&&key(a.designation)===key(row.designation)?'Одноимённая габаритная модель корпуса, без вставки':null;
 if(key(b.designation)!==key(row.designation)||b.family!==row.family||b.width_kind!=='B'||!row.dimensions||
    [b.bore_mm,b.outer_mm,b.width_mm].some((n,i)=>n!==row.dimensions![i]))return null;
 if(row.kind==='envelope')return 'Только габаритные кольца; нет роликов, дорожек и сепаратора';
 if(b.construction!==row.construction)return null;
 return 'Номинальное обозначение и размеры совпали; исполнение OEM не подтверждено';
}
