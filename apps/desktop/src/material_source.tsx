import type {ReactNode} from 'react';

// Only long bibliographic strings collapse. Their exact content and all
// underlying material identities and reference data remain unchanged.
export function briefMaterialSource(reference:string|null|undefined):string{
 const s=reference?.trim()??'';
 if(!s)return 'Источник не указан';
 return s.length<=160?s:s.slice(0,157)+'…';
}
export function MaterialSource({reference}:{reference:string|null|undefined}){
 const s=reference??'';
 if(!s.trim())return <p className="muted material-source-text">Источник не указан</p>;
 if(s.trim().length<=160)return <p className="muted material-source-text">{s}</p>;
 return <details className="material-source-details" data-testid="material-source-details">
 <summary>Источник и редакция</summary><p className="muted material-source-text" data-testid="material-source-full">{s}</p>
 </details>;
}
export function MaterialSourceSection({title,children}:{title:string;children:ReactNode}){
 return <details className="material-source-details" data-testid="material-source-section"><summary>{title}</summary>{children}</details>;
}
