// UI-only provenance; the archive schema and physical models are unchanged.
export function manualOrigin(scope:string){return 'Ручной ввод: '+scope+'; измерение не подтверждено.'}
export function csvOrigin(name:string){
 const safe=name.replace(/[\u0000-\u001f\u007f]/g,' ').trim().slice(0,100)||'без имени';
 return 'Импорт CSV: '+safe+'; происхождение измерений не подтверждено.';
}
