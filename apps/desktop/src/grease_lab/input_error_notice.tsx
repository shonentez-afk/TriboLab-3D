import type {MouseEvent} from 'react';
import {lineRange} from './input_navigation.mjs';
import type {InputProblem} from './input_navigation.mjs';
export function InputErrorNotice({problem,testId,onHelp}:{problem:InputProblem|null;testId:string;onHelp?:()=>void}){
 if(!problem)return null;
 function jump(e:MouseEvent<HTMLButtonElement>){
  const root=e.currentTarget.closest('[data-gl-form]');
  const target=Array.from(root?.querySelectorAll<HTMLElement>('[data-gl-field]')??[]).find(x=>x.dataset.glField===problem?.field&&!x.matches(':disabled')&&x.getClientRects().length);
  if(!target)return;
  target.focus({preventScroll:true});target.scrollIntoView({block:'center',inline:'nearest'});
  if(problem?.row&&target instanceof HTMLTextAreaElement){const range=lineRange(target.value,problem.row);if(range){target.setSelectionRange(...range);const lineHeight=parseFloat(getComputedStyle(target).lineHeight);if(Number.isFinite(lineHeight))target.scrollTop=Math.max(0,(problem.row-2)*lineHeight)}}
 }
 return <div role="alert" className="notice" data-testid={testId}><p>{problem.message}</p><div className="actions">{problem.field&&<button type="button" className="quick-text-link" data-testid={testId+'-jump'} data-target={problem.field} onClick={jump}>{problem.row?'Перейти к строке '+problem.row:'Перейти к полю'} ↗</button>}{onHelp&&<button type="button" className="quick-text-link" data-testid={testId+'-help'} onClick={onHelp}>Как исправить ↗</button>}</div></div>
}
