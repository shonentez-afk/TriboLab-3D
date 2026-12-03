import raw from './CATALOG_OPEN_DGBB.json';
import type {ReferenceRow} from './types';
import type {OpenDgbbModel,OpenDgbbQuery} from './open_dgbb_match';
import {openDgbbType,normalize,selectOpenDgbb} from './open_dgbb_match';
export const openDgbbModels:readonly OpenDgbbModel[]=raw.schema==='tribolab-standalone-open-dgbb-v1'&&raw.units_glb==='m'&&raw.axis==='Z'&&raw.use_for_cavity_calculation===false&&raw.exact_manufacturer_cad===false?raw.models:[];
export type ManualDgbb={confirmed:boolean;brand:string};
export const blankManualDgbb:ManualDgbb={confirmed:false,brand:''};
export function dgbbReferenceRow(m:OpenDgbbModel):ReferenceRow{
 return {id:'open-dgbb:'+m.id,kind:'bearing',manufacturer:m.reference_brand??'Базовое исполнение',designation:m.reference_designation,family:'ball',
  width_kind:'B',construction:'open',dimensions_mm:{bore_mm:m.d_mm,outer_mm:m.D_mm,width_mm:m.B_mm},
  source_level:'manufacturer_pdf_text',source_url:m.dimensions_source,source_locator:'Каталог открытых однорядных радиальных шариковых подшипников; цилиндрическое отверстие. '+m.id,
  note:'Габариты по каталогу; внутренняя геометрия показана схематически. Не OEM CAD; свободный объём и материал базового сепаратора не определены.'};
}
// A restored snapshot must still identify the exact catalogue row. No generic
// "ball" family or nominal dimensions alone can certify the execution.
function matchesCatalogueRow(row:ReferenceRow|null){
 if(!row)return false;
 const m=openDgbbModels.find(x=>'open-dgbb:'+x.id===row.id);
 if(!m)return false;
 const r=dgbbReferenceRow(m),d=row.dimensions_mm;
 return row.kind==='bearing'&&row.family==='ball'&&row.construction==='open'&&row.width_kind==='B'&&
  row.manufacturer===r.manufacturer&&normalize(row.designation)===normalize(r.designation)&&
  row.source_url===r.source_url&&row.source_locator===r.source_locator&&
  d.bore_mm===m.d_mm&&d.outer_mm===m.D_mm&&d.width_mm===m.B_mm;
}
export function resolveQuickDgbb(args:{
 node:string;row:ReferenceRow|null;manual:ManualDgbb;designation:string;family:string;construction:string;
 widthKind:string;d:number|null;D:number|null;B:number|null;
}):OpenDgbbModel|null{
 const {row,manual}=args;
 const known=matchesCatalogueRow(row);
 if(args.node!=='bare'||args.family!=='ball'||args.construction!=='open'||
    (row?.construction!=null&&row.construction!=='open'&&row.construction!=='unknown')||
    (!known&&!manual.confirmed)||(row!=null&&row.kind!=='bearing'))return null;
 if(row?.id.startsWith('open-dgbb:')&&!known)return null;
 const q:OpenDgbbQuery={assembly:false,designation:args.designation,brand:row?.manufacturer??manual.brand,
  family:openDgbbType,closure:'open',bore:'cylindrical',widthKind:args.widthKind,d:args.d,D:args.D,B:args.B};
 return selectOpenDgbb(openDgbbModels,q);
}
