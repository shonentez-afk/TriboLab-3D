import type {ReferenceRow,FieldSpec,Param} from './types';
export function catalogAssistedLocal(row:ReferenceRow,spec:{id:string;enabled:boolean;local:FieldSpec[]}):Record<string,Param>;
