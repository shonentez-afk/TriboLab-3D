import type {Catalog} from './types';
import type {QuickCadChoice} from './cad_exact_identity';
import {cadNodeRows,kitNodeRows} from './quick_node_model';
import {openDgbbModels,dgbbReferenceRow} from './open_dgbb_catalog';
import {catalogueEvidence} from './planning_persistence.mjs';
import type {PlanningSnapshot,NodeEvidence} from './planning_persistence.mjs';

// Use the exact source records, not the deduplicated/presentation picker.
// CAD evidence includes the complete registry entry and all asset digests.
export function livePlanningEvidence(c:PlanningSnapshot,catalog:Catalog|null|undefined,cad:readonly QuickCadChoice[]){
 const id=c.selectedBearing?.id;
 if(!id||!catalog)return null;
 const nodes:NodeEvidence[]=[];
 if(id.startsWith('quick-cad-bearing:')){
  for(const x of cad.filter(x=>'quick-cad-bearing:'+x.key===id))nodes.push({kind:'cad',id:x.key,revision:x,...cadNodeRows(x)});
 }else if(id.startsWith('quick-kit-bearing:')){
  for(const x of (catalog.node_kits??[]).filter(x=>'quick-kit-bearing:'+x.id===id))nodes.push({kind:'kit',id:x.id,revision:x,...kitNodeRows(x)});
 }else if(id.startsWith('open-dgbb:')){
  for(const x of openDgbbModels.filter(x=>'open-dgbb:'+x.id===id))nodes.push({kind:'dgbb',id:x.id,revision:x,bearing:dgbbReferenceRow(x),housing:null});
 }else{
  for(const x of (catalog.reference_library?.records??[]).filter(x=>x.id===id))nodes.push({kind:'reference',id:x.id,revision:x,bearing:x,housing:null});
 }
 return catalogueEvidence(c,catalog,nodes);
}
