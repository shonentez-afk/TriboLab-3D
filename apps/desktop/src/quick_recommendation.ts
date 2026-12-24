// Navigation assistance, never a proof of applicability or a new numerical gate.
import type {GuideSpec} from './method_guide';
import type {AssemblyFamily,Method,Param,ReferenceRow} from './types';
import type {QuickNodeKind} from './quick_scene';
import {fieldIssue,matchesOperation} from './calc_workspace';
import {shownFillFields,generalFill} from './fill_scope';
import {isDose,isServiceInterval} from './service_applicability.mjs';
export type Construction='unknown'|'open'|'sealed'|'shielded';
export type Route='unknown'|'side'|'ring'|'other';
export type FitContext={node:QuickNodeKind;housing:AssemblyFamily;family:string;construction:Construction;serviceable:'unknown'|'yes'|'no';route:Route;metalCage:'unknown'|'yes'|'no';operation:string;housingRow:ReferenceRow|null;shared:Record<string,Param>;axialWidth?:number|null;local:Record<string,Param>};
export type Fit={state:'candidate'|'clarify'|'different'|'blocked';reasons:string[];missing:number;unverified:string[]};
const narrow:Record<string,string[]>={'Q-SKF-CONTINUOUS':['spherical'],'T-STLE':['ball','cylindrical','spherical'],'T-STLE-CATEGORIES':['ball','cylindrical','needle','tapered','spherical'],'T-NSK':['ball','cylindrical','tapered','spherical'],'T-NTN-MANUAL':['ball','cylindrical','tapered','spherical'],'T-SKF-PRECISION-MANUAL':['angular','cylindrical'],'Q-SKF-PRECISION-MANUAL':['angular','cylindrical'],'Q-NACHI-INIT':['ball','angular','self_aligning','cylindrical','spherical','tapered'],'Q-NACHI-INIT-CONVERT':['ball','angular','self_aligning','cylindrical','spherical','tapered']};
const exactHousing:Record<string,string>={'Q-SNL-LOW':'SNL','Q-SNV-FILL':'SNV','Q-SNCD-FILL':'SNCD','Q-NSK-SAF':'SAF'};
export function assessMethod(m:Method,s:GuideSpec|undefined,c:FitContext):Fit{
 const different:string[]=[],clarify:string[]=[];
 if(!s?.enabled||m.review==='blocked_source')return {state:'blocked',reasons:['Нет действующего расчётного контракта или источник заблокирован.'],missing:0,unverified:[]};
 const scope=s.scope_info;
 if(c.operation&&!matchesOperation(m,c.operation))different.push('Другая операция: '+(m.kind||'справочная'));
 const needs=(x:string)=>m.needs.includes(x);
 if(c.node==='insert'&&needs('open_serviceable')&&(isDose(m)||isServiceInterval(m)))different.push('Вставной узел: нужна методика точного изготовителя для штатной маслёнки.');
 const housed=['split','insert','multi','machine'].includes(c.node)||(c.node==='custom'&&c.housing!=='unknown'&&c.housing!=='bare');
 if(scope?.mounting==='housing_required'||scope?.mounting==='split_specific'){
  if(c.node==='bare')different.push('Нужен корпус; выбран отдельный подшипник.');
  else if(!housed)clarify.push('Уточнить наличие и конструкцию корпуса.');
  if(scope.mounting==='split_specific'&&c.node==='insert')different.push('Метод разъёмного корпуса, а не готовой вставной опоры.');
  else if(scope.mounting==='split_specific'&&c.housing!=='split')clarify.push('Проверить разъёмную конструкцию корпуса.');
 }
 if(scope?.mounting==='insert_specific'){
  if(c.node==='bare'||c.node==='split')different.push('Метод именно вставного / корпусного подшипника.');
  else if(c.node!=='insert')clarify.push('Нужно точное исполнение вставного узла.');
 }
 if(housed&&scope?.object==='bearing'&&['initial_mass','initial_volume'].includes(m.kind))clarify.push('Частичный расчёт: только подшипник. Для всей заправки выберите общую заправку узла.');
 if(c.node==='multi'&&scope?.object==='assembly')different.push('Нужны раздельные опоры и полости; одна опора не равна всему узлу.');
 if(c.node==='insert'&&scope?.object==='bearing')clarify.push('Для обычной формулы подтвердить применимость к вставке, ширину и схему смазывания.');
 if(c.node==='multi'&&scope?.object==='bearing')clarify.push('Расчёт на одну опору; не суммировать разные опоры.');
 if(scope?.mounting==='exact_equipment')clarify.push('Нужна точная норма производителя для исполнения, точки и операции.');
 if(scope?.mounting==='procedure_specific')clarify.push('Нужна подтверждённая специальная технология и её условия.');
 if(scope?.object==='planning'||scope?.object==='mechanics')clarify.push('Вспомогательный расчёт, не самостоятельная норма смазывания.');
 if(c.housingRow?.family==='oil'&&!['planning','mechanics','research'].includes(scope?.object??''))different.push('В выбранной карточке корпус относится к масляной смазке; норму пластичной смазки не выводить.');
 if(exactHousing[m.id]&&(!c.housingRow||!c.housingRow.designation.toUpperCase().startsWith(exactHousing[m.id])))clarify.push('Требуется точная серия '+exactHousing[m.id]+' и руководство.');
 if(needs('open_serviceable')){
  if(c.construction==='sealed'||c.construction==='shielded')different.push('Метод требует открытого исполнения.');
  else if(c.construction==='unknown')clarify.push('Не определено открытое / закрытое исполнение.');
  if(c.serviceable==='no')different.push('Метод требует обслуживаемого исполнения.');
  else if(c.serviceable==='unknown')clarify.push('Не подтверждена обслуживаемость.');
 }
 if(needs('sealed_spherical')||needs('sealed_ball')){
  if(c.construction==='open')different.push('Метод требует уплотнённого исполнения.');
  else if(c.construction!=='sealed')clarify.push('Подтвердить точное уплотнённое исполнение.');
  const required=needs('sealed_spherical')?'spherical':'ball';
  if(c.family&&c.family!==required)different.push('Не соответствует тип подшипника.');
  else if(!c.family)clarify.push('Уточнить тип подшипника.');
  if(needs('sealed_spherical')&&c.serviceable==='no')different.push('Уплотнённый сферический подшипник должен быть обслуживаемым.');
  else if(needs('sealed_spherical')&&c.serviceable==='unknown')clarify.push('Подтвердить разрешённое пополнение.');
  if(needs('sealed_ball'))clarify.push('Проверить однорядное радиальное исполнение и заводскую смазку.');
 }
 if(narrow[m.id]){
  if(c.family&&!narrow[m.id].includes(c.family))different.push('Тип вне поддерживаемой области этой карточки.');
  if(!c.family)clarify.push('Не определён тип подшипника.');
 }
 for(const route of ['side','ring'] as const)if(needs(route)){
  if(c.route!=='unknown'&&c.route!==route)different.push('Другой путь подачи: требуется '+(route==='side'?'сбоку.':'через кольцо.'));
  if(c.route==='unknown')clarify.push('Не подтверждён путь подачи: '+(route==='side'?'сбоку.':'через кольцо.'));
 }
 if(needs('metal_cage')){
  if(c.metalCage==='no')different.push('Оценка требует металлического сепаратора.');
  if(c.metalCage==='unknown')clarify.push('Не подтверждён металлический сепаратор.');
 }
 if(m.id.startsWith('T-NKE-')){
  const series=c.local.series;
  if(typeof series==='string'&&c.family&&series.split(':')[0]!==c.family)different.push('Строка NKE не соответствует выбранному типу.');
  if(!series)clarify.push('Выбрать точную строку таблицы NKE.');
 }
 // SKF B.4 defines B as total T/H for tapered/thrust. Match the form and never use physical B as fallback.
 const shared=(m.id==='Q-SKF-SIDE'||m.id==='Q-SKF-RING')&&(c.family==='tapered'||c.family==='thrust')?{...c.shared,width_mm:c.axialWidth??null}:c.shared;
 const missing=[...s.shared.filter(f=>!f.optional&&(f.when!=='hot'||typeof c.shared.temperature_c==='number'&&c.shared.temperature_c>70)).map(f=>({f,v:shared[f.key]})),...shownFillFields(m.id,s.local,c.local).filter(f=>!(f.type==='number'&&f.min===f.max)).map(f=>({f:generalFill(m.id)?{...f,optional:false}:f,v:c.local[f.key]}))].filter(({f,v})=>!!fieldIssue(f,v)).length;
 if(missing)clarify.push('Заполнить / уточнить расчётные поля: '+missing+'.');
 // Conditions remain visible even for a candidate. No proof checkbox is written.
 return {state:different.length?'different':clarify.length?'clarify':'candidate',reasons:[...new Set(different.length?different:clarify)],missing,unverified:s.conditions};
}
