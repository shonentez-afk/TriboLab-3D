import {createContext,useContext} from 'react';
import type {ReactNode} from 'react';

// Only the explicit legacy QA workspace keeps its old accordion DOM.
// Normal calculator tabs show ordinary, fully visible sections.
export const QuickFlatContext=createContext(false);
export function QuickSection({title,children,className,'data-testid':testId}:{title:ReactNode;children:ReactNode;className?:string;'data-testid'?:string}){
 const flat=useContext(QuickFlatContext);
 return flat?<section className={['quick-flat-section',className].filter(Boolean).join(' ')} data-testid={testId}><h4 className="quick-section-heading">{title}</h4>{children}</section>:<details className={className} data-testid={testId}><summary>{title}</summary>{children}</details>;
}
