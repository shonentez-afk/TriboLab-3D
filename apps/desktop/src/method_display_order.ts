/* Navigation ordering only: never returns applicability, never assigns a method. */
import type {MethodGroup} from './method_groups';
import type {FitContext} from './quick_recommendation';

export function practicalMethodRank(id:string, purpose:MethodGroup|'replacement'|'', context:Pick<FitContext,'node'|'route'>):number {
 if(purpose==='relube'){
  // Favor the explicit confirmed path. Unknown does not constitute a confirmation.
  if(id==='Q-SKF-SIDE')return context.route==='side'?0:context.route==='ring'?2:1;
  if(id==='Q-SKF-RING')return context.route==='ring'?0:context.route==='side'?2:1;
 }
 if(purpose==='interval'){
  if(id==='T-SKF')return 0;
  if(id==='T-SKF-CHECKED')return 1;
 }
 if(purpose==='fill'){
  if(id==='Q-ASSEMBLY-FILL')return context.node==='bare'?2:0;
  if(id==='Q-FILL')return context.node==='bare'?0:1;
 }
 if(purpose==='renew'){
  if(id==='Q-RENEW-ASSEMBLY')return context.node==='bare'?2:0;
  if(id==='Q-RENEW')return context.node==='bare'?0:1;
 }
 return 10;
}
