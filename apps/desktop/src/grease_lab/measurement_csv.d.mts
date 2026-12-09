export type CsvKind='hb'|'pen';
export const CSV_LIMIT:number;
export const CSV_FORMATS:Readonly<Record<CsvKind,{columns:string[];units:string[];min:number;max:number;template:string}>>;
export type CsvPreview={kind:CsvKind;raw:string;rows:number[][];columns:string[];units:string[];count:number;ranges:{column:string;unit:string;min:number;max:number}[];firstRows:number[][];warnings:string[]};
export function inspectMeasurementCsv(raw:string,kind:CsvKind,options?:{depth_mm?:number|null}):CsvPreview;
