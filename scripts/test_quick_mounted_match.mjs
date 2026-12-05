import assert from 'node:assert/strict';
import {test} from 'node:test';

import {readFileSync} from 'node:fs';
import {buildQuickCadChoices,availableQuickCadChoices,explicitQuickCadChoice,automaticQuickCadChoice} from '../apps/desktop/src/cad_exact_identity.ts';
const json=name=>JSON.parse(readFileSync(new URL('../apps/desktop/src/'+name,import.meta.url),'utf8'));
import {cadNodeRows,selectedCadNode,cadChoicesForHousing,groupCadMounts,withoutSupersededPrior,referenceLabel,standardOpenCoversNominal} from '../apps/desktop/src/quick_node_model.ts';
const choices=buildQuickCadChoices(json('mounted_cad_catalog.json'),json('snl_range_registry.json'));
const context={node:'split',housingFamily:'split',bearingName:'22220 E',bearingManufacturer:'SKF',housingName:'SNL 520-617',housingManufacturer:'SKF',family:'spherical',construction:'open',widthKind:'B',d:100,D:180,B:46};
const find=(q,key)=>explicitQuickCadChoice(choices,q,key);
test('real registry: direct and sleeve exact shaft and seal, no guessed selection',()=>{
 const direct=availableQuickCadChoices(choices,context);
 assert.equal(direct.length,2);
 assert.ok(direct.every(c=>c.shaft_mm===100&&c.adapter===null));
 assert.deepEqual(new Set(direct.map(c=>c.seal)),new Set([null,'TSN 220 L']));
 const q={...context,bearingName:'22220 EK',shaft:90,adapter:'H 320'};
 const sleeve=availableQuickCadChoices(choices,q);
 assert.equal(sleeve.length,2);
 assert.ok(sleeve.every(c=>c.shaft_mm===90&&c.adapter==='H 320'));
 assert.deepEqual(new Set(sleeve.map(c=>c.seal)),new Set([null,'TSN 520 L']));
 assert.equal(automaticQuickCadChoice(choices,context),null);
 assert.equal(automaticQuickCadChoice(choices,{...q,seal:'none',endCover:'none'})?.shaft_mm,90);
 assert.equal(availableQuickCadChoices(choices,{...q,shaft:100}).length,0);
 assert.equal(availableQuickCadChoices(choices,{...q,adapter:'H 321'}).length,0);
 assert.equal(availableQuickCadChoices(choices,{...q,sealArticle:'TSN 220 L'}).length,0);
 assert.equal(find(q,direct[0].key),null);
});
test('real registry: no wrong maker, suffix, size, oil, cover, or unknown adapter inference',()=>{
 for(const patch of [{bearingManufacturer:'FAG'},{housingManufacturer:'BRM'},{B:45.99},{bearingName:'22220 E/C3'},{housingName:'SNL 522-619'},{endCover:'left'},{seal:'labyrinth'},{widthKind:'T'},{d:null},{node:'multi'}])assert.equal(availableQuickCadChoices(choices,{...context,...patch}).length,0,JSON.stringify(patch));
 assert.equal(choices.filter(c=>c.housing?.startsWith('SONL')).length,0);
 assert.equal(automaticQuickCadChoice(choices,{...context,bearingManufacturer:null}),null);
});
test('real registry: UC/UK/FC dimensions and shaft independent; SNL 528, SE 508, bare SKF',()=>{
 const uc={node:'insert',housingFamily:'flange4',bearingName:'UC216',bearingManufacturer:'JTEKT',housingName:'FC216',housingManufacturer:'JTEKT',family:'ball',construction:'sealed',widthKind:'B',d:80,D:140,B:82.6};
 assert.equal(availableQuickCadChoices(choices,uc)[0]?.shaft_mm,80);
 const uk={...uc,bearingName:'UK216',B:55,adapter:'H2316X',shaft:70};
 assert.equal(availableQuickCadChoices(choices,uk)[0]?.shaft_mm,70);
 assert.equal(availableQuickCadChoices(choices,{...uk,shaft:80}).length,0);
 assert.equal(availableQuickCadChoices(choices,{...uk,bearingManufacturer:'BRM'}).length,0);
 for(const [house,bearingName,d,D,B,shaft,adapter,sealArticle] of [['SNL 528','22228 CCK/W33',140,250,68,125,'H 3128','TSN 528 L'],['SE 508-607','22208 EK',40,80,23,35,'H 308','TSN 508 L']]){
  const choice=availableQuickCadChoices(choices,{...context,housingName:house,bearingName,d,D,B,shaft,adapter,sealArticle});
  assert.equal(choice.length,1,house);
  assert.equal(choice[0].assets.filter(a=>a.role==='seal').length,1);
 }
 const b=json('snl_range_registry.json').bearings.find(x=>x.bearing==='23228 CC/W33');
 const bare={...context,node:'bare',housingFamily:'bare',housingName:'',housingManufacturer:null,bearingName:b.bearing,d:b.d,D:b.D,B:b.B};
 assert.equal(automaticQuickCadChoice(choices,bare)?.kind,'bearing');
 assert.equal(automaticQuickCadChoice(choices,bare)?.shaft_mm,null);
});

test('all exact catalogue selections project bearing dimensions and roundtrip mounting independently',()=>{
 for(const c of choices){
  const {bearing,housing}=cadNodeRows(c);
  assert.deepEqual(bearing.dimensions_mm,{bore_mm:c.bore_mm,outer_mm:c.outer_mm,width_mm:c.width_mm},c.key);
  if(!housing){assert.equal(c.kind,'bearing');continue}
  assert.equal(housing.dimensions_mm.shaft_mm,c.shaft_mm,c.key);
  const restored=JSON.parse(JSON.stringify({bearing,housing}));
  assert.equal(selectedCadNode(choices,restored.bearing,restored.housing)?.key,c.key);
  assert.equal(selectedCadNode(choices,{...bearing,designation:bearing.designation+' fake'},housing),null);
  assert.equal(selectedCadNode(choices,bearing,{...housing,dimensions_mm:{shaft_mm:c.shaft_mm+1}}),null);
  assert.equal(selectedCadNode(choices,bearing,{...housing,adapter:'wrong'}),null);
  const q={node:c.kind==='insert'?'insert':'split',housingFamily:c.housingFamily,bearingName:bearing.designation,bearingManufacturer:bearing.manufacturer,housingName:housing.designation,housingManufacturer:housing.manufacturer,family:bearing.family,construction:bearing.construction,widthKind:bearing.width_kind,d:c.bore_mm,D:c.outer_mm,B:c.width_mm,shaft:c.shaft_mm,adapter:c.adapter,seal:c.seal?'contact':'none',sealArticle:c.seal,endCover:'none'};
  assert.equal(automaticQuickCadChoice(choices,q)?.key,c.key);
 }
 const shell={id:'fixture',kind:'housing',manufacturer:'SKF',designation:'SNL 520-617',family:'split',dimensions_mm:{},source_level:'manufacturer_pdf_text'};
 const snl=cadChoicesForHousing(choices,shell);
 assert.equal(snl.length,10);
 assert.equal(groupCadMounts(snl).length,6);
 assert.equal(snl.filter(x=>x.bearing==='22220 E'||x.bearing==='22220 EK').length,4);
 assert.equal(cadChoicesForHousing(choices,{...shell,dimensions_mm:{shaft_mm:90}}).length,4);
 assert.equal(cadChoicesForHousing(choices,{...shell,manufacturer:'FAG'}).length,0);
});

test('standard search removes legacy duplicates but not valid differing executions or user revisions',()=>{
 const fixture=(id,designation,source_level,kind='housing')=>({id,designation,source_level,kind,manufacturer:'',family:'split',dimensions_mm:{},source_url:'',source_locator:''});
 const rows=[fixture('prior-520','SNL 520-617','prior_reference'),fixture('prior-unknown','SN 12345','prior_reference'),fixture('real-520','SNL 520-617','manufacturer_web_text'),fixture('own-520','SNL 520-617','user_revision'),fixture('prior-ucp','UCP205','prior_reference','unit'),fixture('nominal','6205','nominal','bearing'),fixture('prior-6205','6205','prior_reference','bearing')];
 assert.deepEqual(withoutSupersededPrior(rows,choices).map(r=>r.id),['prior-unknown','real-520','own-520','nominal']);
 assert.equal(referenceLabel(rows[3]),'SNL 520-617 · моя карточка');
 assert.equal(referenceLabel({...rows[5],manufacturer:'Стандартный размер'}),'6205');
 const r={...rows[5],family:'ball',width_kind:'B',dimensions_mm:{bore_mm:25,outer_mm:52,width_mm:15}};
 const o={...r,manufacturer:'Базовое исполнение',source_level:'manufacturer_pdf_text'};
 assert.equal(standardOpenCoversNominal(r,[o]),true);
 assert.equal(standardOpenCoversNominal({...r,dimensions_mm:{...r.dimensions_mm,width_mm:16}},[o]),false);
});

import {greaseQuantity,greaseZone} from '../apps/desktop/src/quick_grease_quantity.ts';
test('grease overlay reports a quantity, not an invented cavity or retained mass',()=>{
 const res=(kind,unit,value,shared={})=>({status:'arithmetic',kind,unit,value,method_id:'fixture',input:{shared,params:{}}});
 const dose=greaseQuantity(res('relube_mass','g',41.4),.9);
 assert.equal(dose.label,'Порция пополнения');assert.equal(dose.retainedUnknown,true);assert.ok(Math.abs(dose.volume-46)<1e-10);
 assert.equal(greaseQuantity(res('relube_mass','g',41.4),null).volume,null);
 assert.equal(greaseQuantity(res('relube_mass','g',41.4),0).volume,null);
 const fill=greaseQuantity(res('initial_mass','g',2.7,{density:.9}),1);
 assert.equal(fill.mass,2.7);assert.equal(fill.volume,3);assert.equal(fill.retainedUnknown,false);
 assert.equal(greaseQuantity(res('initial_volume','cm3',3),.9).mass,2.7);
 assert.equal(greaseQuantity(res('free_volume','cm3',10),.9).kind,'capacity');
 assert.equal(greaseQuantity(res('free_volume','cm3',10),.9).mass,null);
 for(const k of ['average_feed','relube_interval','continuous_feed_mass','fatigue_life'])assert.equal(greaseQuantity(res(k,'g',3),.9),null);
 assert.equal(greaseQuantity({...res('initial_mass','g',3),status:'missing_input'},.9),null);
 assert.equal(greaseZone(10,30),3);assert.equal(greaseZone(null,30),null);assert.equal(greaseZone(10,110),null);
});
