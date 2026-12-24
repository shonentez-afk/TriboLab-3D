import type {ReactNode} from 'react';
import type {HostCalcInput} from './grease_lab/study_core.mjs';
import {QuickSection,QuickFlatContext} from './quick_sections';
import {catalogAssistedLocal} from './catalog_assistance.mjs';
import {planningPrimary} from './planning_progress.mjs';
import {PlanningProgress} from './planning_progress_card';
import {planAccepts,planSourceKey,makePlanFact,usablePlanFact,planFieldValue,sessionPlanContext} from './planning_handoff.mjs';
import type {PlanFact,PlanKey} from './planning_handoff.mjs';
import {catalogueFingerprints,makePlanningIntent,intentStillMatches,verifiedPlanningProposal,verifiedPlanningReplay} from './planning_persistence.mjs';
import type {PlanningSnapshot,PlanningIntents,PlanningPreview,CatalogueFingerprints} from './planning_persistence.mjs';
import {livePlanningEvidence} from './planning_catalogue_live';
import {useEffect,useId,useMemo,useRef,useState} from 'react';
import {rpc,quickStartupRead,quickFormulaRead} from './api';
import {useDraftRecovery} from './draft_workspace';
import {LocaleNumber,nkeLabel} from './focused_method';
import {kind,basisLabel,statuses} from './result_labels';
import type {FieldSpec,Method,Param,Catalog,MethodScope,ReferenceRow,ReferenceQuantity,FillBalance} from './types';
import {ReferenceLookup,BearingVolumeAssistant} from './reference_lookup';
import {QuickScene,nodeLabels} from './quick_scene';
import {generalFill,zoneMode,shownFillFields,switchFillParams,isCavitySpecificField} from './fill_scope';
import type {QuickNodeKind} from './quick_scene';
import type {QuickCadContext,QuickCadChoice} from './cad_exact_identity';
import {quickCadCatalog} from './quick_catalog_cad';
import {QuickNodePicker} from './quick_node_picker';
import {cadNodeRows,kitNodeRows,selectedCadNode} from './quick_node_model';
import type {OEMKit} from './types';
import {previewFamilies} from './quick_geometry';
import {MethodGuide} from './method_guide';
import {needsSourceChart} from './source_chart_catalog';
import {SourceLibrary} from './source_chart_guide';
import {engineeringUnit,decimal,sourceBounds,sourceHint,sourceInputIssue,engineeringRange} from './engineering_fields';
import {HousingVolumeAssistant} from './housing_volume_assistant';
import {BearingCapacityCard} from './bearing_capacity_card';
import {HousingCapacityCard} from './housing_capacity_card';
import {SKF_HOUSING_ORIGIN,housingCapacityEvidence} from './housing_capacity_evidence';
import {fixedInsertRoute,normalizeServiceFit,isDose,isServiceInterval,isRouteInitialFill,serviceIssue,koyoUcp205,KOYO_205_SOURCE,KOYO_205_ORIGIN} from './service_applicability.mjs';
import {CavityReportCard} from './cavity_report_card';
import type {CavityAssignment,CavityTargets} from './cavity_report_card';
import {makeCavityBinding,bindingKey,isStepOrigin,stripStepInputs} from './cavity_report_model.js';
import {MethodPicker} from './method_picker';
import {MechanicTaskBar,MechanicTaskPanel,MechanicMissingFields,MechanicGreaseAB,rankMechanicMethods} from './mechanic_workflow';
import {methodGroup,methodGroups} from './method_groups';
import type {MechanicTask} from './mechanic_workflow';
import type {FitContext} from './quick_recommendation';
import {Sensitivity} from './sensitivity';
import type {GuideSpec} from './method_guide';
import type {Assembly,AssemblyFamily,Bearing,Grease,QuickTransferContext,SaveQuickReference} from './types';
import {QuickMaterial} from './quick_material';
import {QuickSaveReference} from './quick_save_reference';
import {effectiveGrease,greaseInputs,userBoundBearing} from './quick_catalog_model';
import {bearingReference} from './node_context';
import {emptyAssembly} from './assembly';
import {OpenDgbbPicker} from './open_dgbb_picker';
import {blankManualDgbb,resolveQuickDgbb} from './open_dgbb_catalog';
import type {ManualDgbb} from './open_dgbb_catalog';

export type QuickStandSnapshot={scene:Omit<Parameters<typeof QuickScene>[0],'active'|'onDensity'>;bearing:string;housing:string;shaft:number|null;adapter:string|null;seal:string|null;grease:Grease|null;rpm:number|null;temperature:number|null;method:Method;result:QuickResult};
type QuickField=FieldSpec&{optional?:boolean;when?:'hot';option_labels?:Record<string,string>};
type QuickSpec=GuideSpec;
type NkeHint={status:'matched'|'ambiguous'|'unrecognized';candidates:string[];designation:string;family:string;scope:'designation_hint_only';applicability_verified:false;production_approved:false};
export type QuickResult={fill_balance?:FillBalance;method_id:string;scope:'formula_only';status:string;value:number|null;kind:string;basis:string;unit:string;formula:string;notes:string[];trace:Record<string,unknown>[];conditions:string[];source_location:string;source_url:string|null;review:string;production_approved:false;applicability_verified:false;report_compatible:false;input:{shared:Record<string,Param>;params:Record<string,Param>};mass_equivalent_g?:number;planning?:Record<string,number|boolean>};
type Values=Record<string,Param>;
type QuickFit=Pick<FitContext,'construction'|'serviceable'|'route'|'metalCage'>;
type CatalogRestore={kind:'cad'|'kit';key:string;revision:string;label:string};
const unknownFit:QuickFit={construction:'unknown',serviceable:'unknown',route:'unknown',metalCage:'unknown'};
function fitFromBearing(row:ReferenceRow|null):QuickFit{return {...unknownFit,construction:row?.construction==='open'||row?.construction==='sealed'||row?.construction==='shielded'?row.construction:'unknown',metalCage:row?.metal_cage===true?'yes':row?.metal_cage===false?'no':'unknown'}}
// Formula-only recovery is not a full report or an applicability approval.
type QuickSavedResult={revision:string;shared:Values;params:Values;value:number;unit:string;context:string;step:boolean;reason?:string|null};
const stableKey=(value:unknown)=>JSON.stringify(value,(_k,v)=>v&&typeof v==='object'&&!Array.isArray(v)?Object.fromEntries(Object.keys(v).sort().map(k=>[k,v[k]])):v);
type QuickDraft={version:1;id:string;shared:Values;local:Record<string,Values>;origins:Record<string,Record<string,string>>;greaseProfile:Grease|null;selectedBearing:ReferenceRow|null;selectedHousing:ReferenceRow|null;node:QuickNodeKind;housing:AssemblyFamily;manualName:string;housingName:string;axialWidth:number|null;marked:string[];fitConditions?:QuickFit|null;manualDgbb?:ManualDgbb|null;savedResults?:Record<string,QuickSavedResult>;planningIntents?:PlanningIntents|null};
const fmt=(n:number|null|undefined)=>n==null?'—':decimal(n);
const unit=engineeringUnit;
const choices:Record<string,string>={
 yes:'Да',no:'Нет',week:'Неделя',month:'Месяц',year:'Год',conservative:'Консервативная',special:'Специальная',
 base:'Базовая доза',plus20:'С увеличением на 20%',horizontal:'Горизонтально',vertical:'Вертикально','45deg':'45°',
 below80:'Менее 80%', '80to90':'80–90%',condensation:'Конденсация',water:'Вода',
 light_nonabrasive:'Небольшое неабразивное',heavy_nonabrasive:'Сильное неабразивное',light_abrasive:'Небольшое абразивное',heavy_abrasive:'Сильное абразивное',
 single:'Индивидуальная',central_approved:'Централизованная (подтверждённая)',inner:'Внутреннее кольцо',outer_confirmed:'Наружное кольцо (подтверждённое)',
 ball:'Шариковый',roller:'Роликовый',tapered:'Конический',cyl_axial:'Цилиндрический, осевая нагрузка',cyl_floating:'Цилиндрический, плавающая опора',cyl_full:'Цилиндрический, без сепаратора',cyl_locating:'Цилиндрический, фиксирующая опора',needle_cage:'Игольчатый с сепаратором',srb_213_222_238_239:'Сферический 213/222/238/239',srb_223_230_231_232_240_248_249:'Сферический 223/230/231/232/240/248/249',srb_241:'Сферический 241',srb_axial:'Сферический, осевая нагрузка',srb_large_230_231_232_240_248_249:'Сферический крупный 230/231/232/240/248/249',srb_large_238_239:'Сферический крупный 238/239',srb_large_241:'Сферический крупный 241',thrust_ball:'Упорный шариковый',thrust_cyl_needle:'Упорный цилиндрический / игольчатый',thrust_spherical:'Упорный сферический',
};
const planningLabels:Record<string,string>={annual_average_g:'Расход за год, г',cartridge_operating_h:'Ресурс картриджа, ч',strokes_exact:'Расчётное число ходов',daily_g:'Расход за сутки, г',cartridge_feed_hours:'Ресурс картриджа, ч',cartridge_days:'Ресурс картриджа, дни',dose_g:'Доза, г',average_feed_g_h:'Средняя подача, г/ч',g_per_stroke:'Масса за ход, г',floor_strokes:'Ходов с округлением вниз',ceil_strokes:'Ходов с округлением вверх',floor_mass:'Масса при округлении вниз, г',ceil_mass:'Масса при округлении вверх, г',floor_within_tolerance:'Округление вниз в допуске',ceil_within_tolerance:'Округление вверх в допуске',interval_days:'Интервал, дней',ppr_cycles:'Циклы ППР',ppr_days:'Дни ППР',remaining_hours:'Остаток, ч',operations_per_support_average:'Операций на опору в год'};
function localValues(s:QuickSpec,values:Values){return Object.fromEntries(s.local.map(f=>[f.key,f.type==='number'&&f.min===f.max?f.min??null:values[f.key]??null]))}
function visibleShared(s:QuickSpec,values:Values){return s.shared.filter(f=>f.when!=='hot'||(typeof values.temperature_c==='number'&&values.temperature_c>70))}
function Field({f,value,onChange,rows,mid}:{f:QuickField;value:Param;onChange:(v:Param)=>void;rows:QuickSpec['nke_rows'];mid:string}){
 const label=f.label+(unit(f.unit)?', '+unit(f.unit):'');
 if(f.type==='number'&&f.min===f.max)return <div className="simple-fixed"><small>{f.label}</small><b>{fmt(f.min)} {unit(f.unit)}</b></div>;
 if(f.type==='number'){const b=sourceBounds(mid,f),hint=sourceHint(mid,f);return <LocaleNumber label={label} displayLabel={f.label} unitSuffix={unit(f.unit)} value={typeof value==='number'?value:null} min={b?.min??f.min} max={b?.max??f.max} onChange={onChange} hint={hint}/>;}
 if(f.type==='choice')return <label className="field"><span>{f.label}</span><select aria-label={f.label} value={String(value??'')} onChange={e=>onChange(e.target.value||null)}><option value="">Выберите…</option>{f.options?.map(o=><option key={o} value={o}>{rows[o]?nkeLabel(o)+' · a='+rows[o][0]+', b='+rows[o][1]:f.option_labels?.[o]??choices[o]??o}</option>)}</select></label>;
 return <label className="field"><span>{f.label}</span><input aria-label={f.label} value={String(value??'')} onChange={e=>onChange(e.target.value)}/></label>;
}
function FieldOrigin({origin,range,showRange=false}:{origin:string;range:string;showRange?:boolean}){
 // Only supplementary provenance expands; range violations and source-specific
 // instructions still appear beside the edited input.
 const summary=origin.startsWith('Из указанного источника:')?'Из указанного источника':origin.split(' · ')[0];
 return <>{showRange&&<small className="input-origin">{range}</small>}<details className="dev110-field-help" data-testid="dev110-field-help"><summary>{summary} · подробнее</summary><small className="input-origin">{origin}{!showRange&&' · '+range}</small></details></>;
}
function visibleEngineeringRange(mid:string,f:QuickField){
 if(sourceHint(mid,f))return false; // LocaleNumber already renders it.
 return ['initial_fraction','k_space','base_interval','hours_day','annual_hours','operating_hours','supports','strokes','done','multiplier','kp','k','load_ratio','density'].includes(f.key)
  ||f.unit==='%'||(f.key==='temperature_c'&&['L-NSK-GENERAL','L-NSK-WIDE','L-JTEKT'].includes(mid));
}
function resultReason(r:QuickResult){
 if(r.method_id==='Q-SKF-SIDE')return 'Боковая подача: коэффициент 0,005. Другой маршрут, чем через кольцо.';
 if(r.method_id==='Q-SKF-RING')return 'Подача через кольцо: коэффициент 0,002. Не заменяет боковую подачу.';
 if(r.method_id==='T-SKF'||r.method_id==='T-SNR')return 'Собственный базовый интервал и поправки источника.';
 return basisLabel(r.basis);
}
const traceLabels:Record<string,string>={D:'Наружный диаметр D, мм',B:'Ширина B, мм',d:'Внутренний диаметр d, мм',n:'Частота вращения n, об/мин',k:'Коэффициент k',a:'Коэффициент a',b:'Коэффициент b',rho:'Плотность ρ, г/см³',V:'Свободный объём V, см³',phi:'Доля заполнения φ',base_hours:'Базовый ресурс, ч',F_T:'Поправка температуры',F_env:'Поправка условий',fraction:'Доля ресурса',base:'Базовое значение',n_dm_bf:'n × dₘ × bf',fb:'Базовый интервал SNR, ч',te:'Коэффициент Te',ta:'Коэффициент Ta',tt:'Коэффициент Tt',bearing_volume:'Объём подшипника, см³',housing_volume:'Объём корпуса, см³',free_volume_cm3:'Свободный объём, см³'};
function substitution(r:QuickResult){
 const t=Object.assign({},...r.trace) as Record<string,unknown>;
 const f=(k:string)=>typeof t[k]==='number'?fmt(t[k] as number):null;
 if(r.status!=='arithmetic')return null;
 if(['Q-SKF-SIDE','Q-SKF-RING','Q-SKF-SEALED-SRB'].includes(r.method_id)&&f('k')&&f('D')&&f('B'))return f('k')+' × '+f('D')+' × '+f('B')+' = '+fmt(r.value)+' '+unit(r.unit);
 if(['Q-FILL','Q-RENEW'].includes(r.method_id)&&f('rho')&&f('V')&&f('phi'))return f('rho')+' × '+f('V')+' × '+f('phi')+' = '+fmt(r.value)+' '+unit(r.unit);
 if(r.method_id.startsWith('T-NKE-')&&f('a')&&f('b')&&f('d')&&f('n')&&f('base_hours')){
  const base=f('a')+' × 10⁶ / ('+f('n')+' × √'+f('d')+') − '+f('b')+' × '+f('d')+' = '+f('base_hours')+' ч';
  return r.method_id==='T-NKE-INITIAL'&&f('F_T')&&f('fraction')&&f('F_env')?base+'; '+f('base_hours')+' × '+f('fraction')+' × '+f('F_T')+' × '+f('F_env')+' = '+fmt(r.value)+' ч':base;
 }
 if(r.method_id==='Q-SNR'&&['c','D','B'].every(k=>f(k)))return ['c','D','B'].map(k=>f(k)).join(' × ')+' = '+fmt(r.value)+' '+unit(r.unit);
 if(r.method_id==='T-SNR'&&['fb','te','ta','tt'].every(k=>f(k)))return ['fb','te','ta','tt'].map(k=>f(k)).join(' × ')+' = '+fmt(r.value)+' '+unit(r.unit);
 return null;
}
function Trace({result,widthLabel}:{result:QuickResult;widthLabel?:string}){
 if(!result.trace.length)return <p>Дополнительных численных шагов нет.</p>;
 return <div className="simple-trace">{result.trace.map((step,i)=><dl key={i}>{Object.entries(step).map(([k,v])=><div key={k}><dt>{k==='B'&&widthLabel?widthLabel:traceLabels[k]??k}</dt><dd>{typeof v==='number'?fmt(v):typeof v==='string'?v:Array.isArray(v)?v.map(q=>typeof q==='number'?fmt(q):String(q)).join(' · '):JSON.stringify(v)}</dd></div>)}</dl>)}</div>
}
function ActualInputs({result:r,spec:s,originFor,afterTable}:{result:QuickResult;spec:QuickSpec;originFor?:(f:QuickField,local:boolean)=>string;afterTable?:ReactNode}){
 const rows=[...s.shared.map(f=>({f,value:r.input.shared[f.key],local:false})),...s.local.map(f=>({f,value:r.input.params[f.key],local:true}))].filter(({value})=>value!=null);
 return <QuickSection className="simple-source" data-testid="simple-actual-inputs" title={<>Подстановка исходных данных и ход расчёта</>}>
 <p><b>Формула:</b> {r.formula}</p>
 {rows.length>0&&<div className="tablewrap quick-evidence-wrap"><table className="quick-evidence-table" data-testid="quick-input-table" role="table" aria-label="Подставленные величины"><thead role="rowgroup"><tr role="row"><th scope="col" role="columnheader">Величина</th><th scope="col" role="columnheader">Подставлено</th>{originFor&&<th scope="col" role="columnheader">Происхождение</th>}</tr></thead><tbody role="rowgroup">{rows.map(({f,value,local},i)=><tr role="row" key={f.key+':'+i} data-field={f.key}><td role="rowheader">{f.label}</td><td role="cell"><small className="quick-evidence-label" aria-hidden="true">Подставлено</small><span className="quick-evidence-value">{typeof value==='number'?fmt(value)+(unit(f.unit)?' '+unit(f.unit):''):typeof value==='string'?f.option_labels?.[value]??(s.nke_rows[value]?nkeLabel(value):choices[value]??value):String(value)}</span></td>{originFor&&<td role="cell"><small className="quick-evidence-label" aria-hidden="true">Происхождение</small>{originFor(f,local)}</td>}</tr>)}</tbody></table></div>}
 {afterTable}
 {r.trace.length>0&&<><h4 data-testid="dev92-core-trace">Численные шаги ядра</h4><Trace result={r} widthLabel={s.shared.find(f=>f.key==='width_mm'&&f.label.includes('(SKF)'))?.label}/></>}
 <p className="muted">Использованы значения именно этого результата, не текущие поля другой методики. Численные шаги переданы расчётным ядром; если отдельный шаг не возвращён, он не реконструируется предположением.</p>
 </QuickSection>
}
export function QuickResultStand({snapshot:s,onBack}:{snapshot:QuickStandSnapshot;onBack:()=>void}){
 const r=s.result;
 return <section className="panel" data-testid="quick-result-stand"><div className="sectionhead"><h2>Открыт расчёт калькулятора · {s.method.id}</h2><button type="button" onClick={onBack}>Вернуться к текущему черновику</button></div>
 <p className="notice">Неизменяемый снимок арифметики калькулятора. Не является полным паспортом, утверждённой нормой или подтверждением применимости. Учебный стенд открывается отдельно.</p>
 <div className="node-summary-grid"><div><small>Подшипник</small><b>{s.bearing||'Не выбран'}</b></div><div><small>Корпус</small><b>{s.housing||'Без корпуса'}</b><span>Вал Ø{s.shaft??'—'} мм · {s.adapter||'Без втулки / не задана'} · {s.seal||'Уплотнение не задано'}</span></div><div><small>Смазка</small><b>{s.grease?.name||'Не выбрана'}</b><span>ρ {s.scene.density??'—'} г/см³</span></div><div><small>Режим</small><b>{s.rpm??'—'} об/мин</b><span>{s.temperature??'—'} °C</span></div></div>
 <div className="scenario-result" data-testid="quick-stand-value"><b>{s.method.name} · {s.method.revision}</b><h3>{fmt(r.value)} {unit(r.unit)}</h3><p>{r.formula}</p>{substitution(r)&&<p>{substitution(r)}</p>}<p>{r.source_location}</p></div>
 <QuickScene {...s.scene} active densityEditable={false}/><p className="muted">Цветное заполнение условно. Изменения на стенде не записываются в исходный черновик.</p>
 </section>
}
const quickTabs=[['calc','Расчёт'],['node','Узел'],['grease','Смазка'],['method','Все методики'],['analysis','Графики и таблицы'],['compare','Сравнение']] as const;
type QuickPane=typeof quickTabs[number][0];
export function SimpleCalculator({methods,catalog,active,connected,hasDraft=false,onTransfer,onLab,onOpenStand,onSaveReference,onGreaseLab,returnRequest=0,flat=false}:{methods:Method[];onSaveReference:SaveQuickReference;active:boolean;catalog?:Catalog|null;connected:boolean;hasDraft?:boolean;onTransfer?:(m:Method,shared:Values,local:Values,context?:QuickTransferContext)=>void;onLab?:()=>void;onOpenStand?:(snapshot:QuickStandSnapshot)=>void;returnRequest?:number;onGreaseLab?:(host:HostCalcInput,revision:string)=>void;flat?:boolean}){
 const calculatorFormId=useId();
 const [pane,setPane]=useState<QuickPane>('calc'),[sourceLibraryOpened,setSourceLibraryOpened]=useState(false);
 // A task-specific discovery session is presentation only, never persisted in the calculation draft.
 const [pickerEntry,setPickerEntry]=useState<{purpose:Exclude<MechanicTask,'replacement'>|'';revision:number}>({purpose:'',revision:0});
 const [task,setTask]=useState<MechanicTask>('relube'),[manualEntryOpen,setManualEntryOpen]=useState(false),[scopeFilter,setScopeFilter]=useState(''),[scopeFilterOpen,setScopeFilterOpen]=useState(false);
 const focusComparison=useRef(false);
 const [specs,setSpecs]=useState<QuickSpec[]>([]),[loadError,setLoadError]=useState(''),[specsAttempt,setSpecsAttempt]=useState(0),[id,setId]=useState('Q-SKF-SIDE'),[search,setSearch]=useState('');
 const [shared,setShared]=useState<Values>({}),[local,setLocal]=useState<Record<string,Values>>({});
 const [greaseProfile,setGreaseProfile]=useState<Grease|null>(null);
 const [results,setResults]=useState<Record<string,QuickResult>>({}),[marked,setMarked]=useState<string[]>([]),[error,setError]=useState(''),[busy,setBusy]=useState(false),[transferAsk,setTransferAsk]=useState(false);
 const [savedResults,setSavedResults]=useState<Record<string,QuickSavedResult>>({});
 const [restoringResults,setRestoringResults]=useState(false);
 const [changeHistory,setChangeHistory]=useState<Record<string,{before:number;after:number;reason:string;unit:string}>>({});
 const [objectFilter,setObjectFilter]=useState(''),[selectedBearing,setSelectedBearing]=useState<ReferenceRow|null>(null),[origins,setOrigins]=useState<Record<string,Record<string,string>>>({});
 const [node,setNode]=useState<QuickNodeKind>('bare'),[housing,setHousing]=useState<AssemblyFamily>('split'),[selectedHousing,setSelectedHousing]=useState<ReferenceRow|null>(null),[manualName,setManualName]=useState(''),[housingName,setHousingName]=useState('');
 const [axialWidth,setAxialWidth]=useState<number|null>(null),[objectRevision,setObjectRevision]=useState(0);
 const [catalogRestore,setCatalogRestore]=useState<CatalogRestore|null>(null);
 const [fitConditions,setFitConditions]=useState<QuickFit>(unknownFit);
 const fixedRoute=fixedInsertRoute(node,selectedHousing,selectedBearing,housingName);
 const exactKoyo205=flat&&node==='insert'&&koyoUcp205(selectedHousing,selectedBearing);
 // Opening this optional editor is a presentation choice for this exact object.
 // It neither confirms an OEM condition nor modifies the calculation draft.
 const [cageEditorRevision,setCageEditorRevision]=useState<number|null>(null);
 const compactCage=flat&&task==='relube'&&(id==='Q-SKF-SIDE'||id==='Q-SKF-RING')&&(pane==='calc'||pane==='analysis');
 const cageEditorOpen=cageEditorRevision===objectRevision;
 const cageValue=fitConditions.metalCage==='yes'?'Да':fitConditions.metalCage==='no'?'Нет':'Неизвестно';
 const [manualDgbb,setManualDgbb]=useState<ManualDgbb>(blankManualDgbb);
 const [planFacts,setPlanFacts]=useState<Record<string,PlanFact>>({});
 const [planLinks,setPlanLinks]=useState<Partial<Record<PlanKey,string>>>({});
 const [planNotice,setPlanNotice]=useState('');
 const [remembered,setRemembered]=useState<PlanningIntents|null>(null);
 const [catalogueHash,setCatalogueHash]=useState<{key:string;value:CatalogueFingerprints|null}|null>(null);
 const [planningReply,setPlanningReply]=useState<{key:string;reply:PlanningPreview|null;error?:string}|null>(null);
 const physicalContext=useMemo<PlanningSnapshot>(()=>({shared,greaseProfile,selectedBearing,selectedHousing,node,housing,manualName,housingName,axialWidth,fitConditions,manualDgbb}),[shared,greaseProfile,selectedBearing,selectedHousing,node,housing,manualName,housingName,axialWidth,fitConditions,manualDgbb]);
 const liveEvidence=useMemo(()=>livePlanningEvidence(physicalContext,catalog,quickCadCatalog),[physicalContext,catalog]);
 const catalogueKey=stableKey(liveEvidence);
 const fingerprints=catalogueHash?.key===catalogueKey?catalogueHash.value:null;
 useEffect(()=>{
  let live=true;
  if(!liveEvidence)return;
  void catalogueFingerprints(liveEvidence).then(value=>{if(live)setCatalogueHash({key:catalogueKey,value})}).catch(()=>{if(live)setCatalogueHash({key:catalogueKey,value:null})});
  return()=>{live=false};
 },[catalogueKey]);
 function removeRemembered(test:(mid:string,key:PlanKey)=>boolean){
  setRemembered(old=>{
   if(!old)return old;
   const remove=(['dose','interval'] as const).filter(key=>old[key]&&test(old[key]!.mid,key));
   if(!remove.length)return old;
   const next={...old};for(const key of remove)delete next[key];
   return next.dose||next.interval?next:null;
  });
 }
 const [nkeReply,setNkeReply]=useState<{key:string;hint:NkeHint|null;error?:string}|null>(null);
 const nkeDesignation=(selectedBearing?.designation??manualName).trim();
 const nkeFamily=typeof shared.family==='string'?shared.family:'';
 const nkeMethod=id==='T-NKE-LIFE'||id==='T-NKE-INITIAL';
 const nkeBlocked=fitConditions.construction==='sealed'||fitConditions.construction==='shielded'||selectedBearing?.construction==='sealed'||selectedBearing?.construction==='shielded'||fitConditions.serviceable==='no';
 const nkeReady=nkeMethod&&!nkeBlocked&&!!nkeDesignation&&nkeDesignation.length<=100&&['ball','angular','self_aligning','cylindrical','spherical','tapered','needle','thrust'].includes(nkeFamily);
 const nkeKey=stableKey([nkeDesignation,nkeFamily,objectRevision,selectedBearing?.id??null]);
 useEffect(()=>{
  if(!connected||!nkeReady)return;
  let live=true;
  void rpc<NkeHint>('method.nke.suggest',{designation:nkeDesignation,family:nkeFamily}).then(hint=>{
   if(hint.scope!=='designation_hint_only'||hint.applicability_verified!==false||hint.production_approved!==false||hint.designation!==nkeDesignation||hint.family!==nkeFamily||!Array.isArray(hint.candidates))throw Error('Неверный ответ классификатора');
   if(live)setNkeReply({key:nkeKey,hint});
  }).catch(()=>{if(live)setNkeReply({key:nkeKey,hint:null,error:'Локальный подбор недоступен. Выберите строку вручную по источнику.'})});
  return()=>{live=false};
 },[connected,nkeReady,nkeKey]);
 const planContext=stableKey([node,housing,selectedBearing,selectedHousing,manualName,housingName,axialWidth,objectRevision,shared,greaseProfile,fitConditions,manualDgbb]);
 const previousPlanContext=useRef(planContext);
 useEffect(()=>{
  if(previousPlanContext.current===planContext)return;
  previousPlanContext.current=planContext;
  if(Object.keys(planLinks).length){
   invalidateQuick(mid=>(['dose','interval'] as const).some(k=>!!planLinks[k]&&planAccepts(mid,k)&&local[mid]?.[k]==null),'Изменился узел, материал или рабочий режим; перенос нужно подтвердить заново.');
   setPlanNotice('Связь с расчётами снята: изменились узел, материал или рабочий режим. Пересчитайте исходные методики.');
  }
  setPlanFacts({});setPlanLinks({});
 },[planContext]);
 const resultRef=useRef<HTMLElement>(null),staleRef=useRef<HTMLElement>(null),calcPanelRef=useRef<HTMLElement>(null),methodPanelRef=useRef<HTMLElement>(null),servicePanelRef=useRef<HTMLElement>(null),sourcePanelRef=useRef<HTMLElement>(null),inlineSourceRef=useRef<HTMLDivElement>(null);
 const consumedReturn=useRef(0);
 const nodePanelRef=useRef<HTMLDivElement>(null),greasePanelRef=useRef<HTMLDivElement>(null),analysisPanelRef=useRef<HTMLDivElement>(null),comparePanelRef=useRef<HTMLDivElement>(null);
 const materialEditorRef=useRef<HTMLElement>(null);
 const [materialEditorOpen,setMaterialEditorOpen]=useState(false);
 const [methodJump,setMethodJump]=useState<'picker'|'source'|null>(null);
 function reveal(el:HTMLElement|null){if(!el)return;el.focus({preventScroll:true});el.scrollIntoView({block:'start',inline:'nearest',behavior:'instant'})}
 // Focus the existing input in the active calculation; never set a value,
 // switch the method, confirm a condition or trigger calculation.
 function focusMissingField(kind:'shared'|'local',key:string){
  if(busy)return;
  const attr=kind==='shared'?'data-simple-input':'data-simple-local';
  const field=Array.from(calcPanelRef.current?.querySelectorAll<HTMLElement>('['+attr+']')??[]).find(el=>el.getAttribute(attr)===key);
  const control=field?.querySelector<HTMLElement>('input:not([type=hidden]):not(:disabled), select:not(:disabled), textarea:not(:disabled)');
  if(!control||!control.getClientRects().length)return;
  control.focus({preventScroll:true});control.scrollIntoView({block:'center',inline:'nearest',behavior:'instant'});
 }

 function openMaterialEditor(){setMaterialEditorOpen(true);setPane('grease');setMethodJump(null);requestAnimationFrame(()=>reveal(materialEditorRef.current))}
 const comparisonRef=useRef<HTMLElement>(null);
 function focusCompare(){const el=comparisonRef.current;if(el){el.focus({preventScroll:true});el.scrollIntoView({block:"start"});}}
 function goComparison(){if(flat&&pane!=='compare'){focusComparison.current=true;setPane('compare')}else focusCompare()}
 useEffect(()=>{if(pane==='compare'&&focusComparison.current){focusComparison.current=false;focusCompare()}},[pane]);
 function choosePane(next:QuickPane,target:'picker'|'source'='picker',purpose?:Exclude<MechanicTask,'replacement'>){
  setMaterialEditorOpen(false);setPane(next);
  if(next==='method'){
   setSourceLibraryOpened(true);setMethodJump(target);
   // Task entry starts with just that purpose. Global navigation remains a full
   // inventory, and jumping directly to originals leaves filter state intact.
   if(target==='picker'){
    setSearch('');setObjectFilter('');
    setPickerEntry(old=>({purpose:purpose??'',revision:old.revision+1}));
   }
  }else {
   setMethodJump(null);
   if(flat)requestAnimationFrame(()=>reveal(next==='calc'?calcPanelRef.current:next==='node'?nodePanelRef.current:next==='grease'?greasePanelRef.current:next==='analysis'?analysisPanelRef.current:comparisonRef.current??comparePanelRef.current));
  }
 }
 useEffect(()=>{if(!flat||!active||pane!=='method'||!methodJump)return;const frame=requestAnimationFrame(()=>{reveal(methodJump==='source'?sourcePanelRef.current:methodPanelRef.current);setMethodJump(null)});return()=>cancelAnimationFrame(frame)},[flat,active,pane,methodJump]);
 const quickDraft=useMemo<QuickDraft>(()=>({version:1,id,shared,local,origins,greaseProfile,selectedBearing,selectedHousing,node,housing,manualName,housingName,axialWidth,marked,fitConditions,manualDgbb,...(remembered?{planningIntents:remembered}:{}),savedResults:Object.fromEntries(Object.entries(savedResults).filter(([mid])=>mid===id||marked.includes(mid)).map(([mid,r])=>[mid,sessionPlanContext(r.context)?{...r,reason:r.reason||'Перенос действовал в предыдущем сеансе; восстановите исходные расчёты и связь.'}:r]))}),[id,shared,local,origins,greaseProfile,selectedBearing,selectedHousing,node,housing,manualName,housingName,axialWidth,marked,fitConditions,manualDgbb,savedResults,remembered]);
 const recovery=useDraftRecovery(quickDraft,connected,'quick.draft');
 // Bind every asynchronous preview/replay to the exact acknowledged draft
 // and live catalogue fingerprints. An older response cannot activate a link.
 const previewSha=recovery.entry?.sha256??'';
 const previewKey=connected&&recovery.ready&&recovery.state==='saved'&&!restoringResults&&remembered&&fingerprints&&previewSha&&specs.length&&methods.length?stableKey([previewSha,quickDraft,fingerprints]):'';
 const latestPreview=useRef(previewKey);latestPreview.current=previewKey;
 useEffect(()=>{
  if(!previewKey)return;
  let live=true;
  void rpc<PlanningPreview>('quick.draft.planning.preview',{expected_sha256:previewSha,current:quickDraft}).then(reply=>{
   if(live&&latestPreview.current===previewKey)setPlanningReply({key:previewKey,reply});
  }).catch(e=>{if(live&&latestPreview.current===previewKey)setPlanningReply({key:previewKey,reply:null,error:String(e instanceof Error?e.message:e)})});
  return()=>{live=false};
 },[previewKey]);
 function restoreQuick(d:QuickDraft){
  setId(d.id);setTask(methodGroup(d.id));setScopeFilter('');setScopeFilterOpen(false);setShared(d.shared);setCatalogRestore(null);
  setPlanFacts({});setPlanLinks({});setPlanNotice('');setRemembered(d.planningIntents??null);setPlanningReply(null);
  const restored=flat?stripStepInputs(d.local,d.origins):{local:d.local,origins:d.origins};
  setLocal(restored.local);setOrigins(restored.origins);
  // Old quick-draft snapshots remain readable; unverified references are no
  // longer linked to an external project or treated as a confirmed maker.
  const clean=(row:ReferenceRow|null):ReferenceRow|null=>row?.source_level==='prior_reference'?{...row,manufacturer:'',source_url:'',note:'Неподтверждённая справочная запись. Требует сверки.'}:row;
  setGreaseProfile(d.greaseProfile);setSelectedBearing(clean(d.selectedBearing));setSelectedHousing(clean(d.selectedHousing));
  setNode(d.node);setHousing(d.housing);setManualName(d.manualName);setHousingName(d.housingName);setAxialWidth(d.axialWidth);setMarked(d.marked);
  setResults({});setChangeHistory({});setSavedResults(Object.fromEntries(Object.entries(d.savedResults??{}).map(([mid,r])=>[mid,r.step?{...r,reason:'После запуска исходные STEP необходимо проверить заново.'}:r])));setRestoringResults(Object.keys(d.savedResults??{}).length>0);setError('');setTransferAsk(false);setObjectRevision(n=>n+1);
  setFitConditions(normalizeServiceFit(d.fitConditions??fitFromBearing(d.selectedBearing),fixedInsertRoute(d.node,d.selectedHousing,d.selectedBearing,d.housingName)));setManualDgbb(d.manualDgbb??blankManualDgbb);
 }
 useEffect(()=>{if(connected)void recovery.load(row=>{if(row)restoreQuick(row.draft)}).catch(()=>{});},[connected]);
 useEffect(()=>{if(!connected)return;let live=true;setLoadError('');void quickStartupRead<QuickSpec[]>('method.quick.specs').then(s=>{if(!Array.isArray(s)||!s.length)throw Error('Пустой список методик');if(live)setSpecs(s)}).catch(e=>{if(live)setLoadError(String(e instanceof Error?e.message:e))});return()=>{live=false}},[connected,specsAttempt]);
 const byId=useMemo(()=>new Map(specs.map(s=>[s.id,s])),[specs]);
 const cards=useMemo(()=>methods.filter(m=>byId.get(m.id)?.enabled),[methods,byId]);
 const method=cards.find(m=>m.id===id),spec=byId.get(id);
 // The calculation selector is independent of the method discovery filters.
 const objects=[...new Map(specs.filter(s=>s.enabled&&s.scope_info).map(s=>[s.scope_info!.object,s.scope_info!.label])).entries()];
 const groups=[...new Set(cards.map(m=>m.kind))];
 const browseTask=task==='replacement'?methodGroup(id):task;
 const taskCards=cards.filter(m=>methodGroup(m.id)===browseTask);
 const taskScopes=[...new Map(taskCards.map(m=>{const sc=byId.get(m.id)?.scope_info;return [sc?.object??'unknown',sc?.label??'Объект не указан'] as const})).entries()];
 const scopedCards=taskCards.filter(m=>!scopeFilter||(byId.get(m.id)?.scope_info?.object??'unknown')===scopeFilter);
 const browsingOther=!scopedCards.some(m=>m.id===id);
 const fitContext:Omit<FitContext,'operation'|'local'>={node,housing,family:typeof shared.family==='string'?shared.family:'',housingRow:selectedHousing,shared,axialWidth,...fitConditions};
 const rankedMethods=rankMechanicMethods(scopedCards,specs,browseTask,fitContext,local);
 const selectorFitLabels={candidate:'По известным условиям подходит',clarify:'Требуются уточнения',different:'Другие условия / объект',blocked:'Источник заблокирован'} as const;
 const isDoseMethod=(mid:string)=>isDose(cards.find(m=>m.id===mid));
 const guardReason=(mid:string)=>{
  const m=cards.find(m=>m.id===mid);
  // The explicitly opened legacy engineering screen still permits its historical
  // formula-only initial-fill/interval exercises. Session/restore links are
  // independently checked by makePlanFact and the engine.
  if(!flat&&!fixedRoute&&!isDose(m)&&!isRouteInitialFill(m))return '';
  return serviceIssue(m,{...fitConditions,node,housing,family:typeof shared.family==='string'?shared.family:'',selectedConstruction:selectedBearing?.construction,fixedRoute});
 };
 const doseGuard=(mid:string)=>!!guardReason(mid);
 const incompatibleInsert=(m:Method)=>node==='insert'&&m.needs.includes('open_serviceable')&&(isDose(m)||isServiceInterval(m));
 const workingMethods=rankedMethods.filter(({m})=>!incompatibleInsert(m)||m.id===id);
 const blockedLabel=(mid:string)=>isDoseMethod(mid)?'Доза не назначена':isServiceInterval(cards.find(m=>m.id===mid))?'Интервал не назначен':'Заправка не назначена';
 function currentPlanFact(mid:string):PlanFact|undefined{
  const f=planFacts[mid];
  if(!f||!planSourceKey(mid)||f.context!==planContext||doseGuard(mid))return undefined;
  return usablePlanFact(f,planContext,resultFor(mid),cards.find(m=>m.id===mid))?f:undefined;
 }
 function activePlanFact(mid:string,key:string):PlanFact|undefined{
  if(!planAccepts(mid,key)||key!=='dose'&&key!=='interval')return undefined;
  const source=planLinks[key],fact=source?currentPlanFact(source):undefined;
  return planFieldValue(byId.get(mid),key,local[mid]?.[key],fact)!==null?fact:undefined;
 }
 function linkedPlanKeys(mid:string){return (['dose','interval'] as const).flatMap(key=>{const f=activePlanFact(mid,key);return f?[{key,mid:f.mid,revision:f.revision,value:f.value}]:[]})}
 function effectiveLocal(mid:string):Values{
  const sp=byId.get(mid);
  if(!sp)return {};
  const v=localValues(sp,local[mid]??{});
  for(const key of ['dose','interval'] as const){const f=activePlanFact(mid,key);if(f)v[key]=f.value}
  return v;
 }
 const params=effectiveLocal(id);
 const detailedZones=zoneMode(id,params);
 // SKF 17000/1 EN, B.4 p.113: symbol B denotes the full axial bearing width.
 // For tapered and thrust bearings the source explicitly requires T or H.
 // Keep the separately stored ring width B for methods that actually require B.
 function skfAxial(mid:string){return (mid==='Q-SKF-SIDE'||mid==='Q-SKF-RING')&&(shared.family==='tapered'||shared.family==='thrust')}
 function methodShared(mid:string):Values{return skfAxial(mid)?{...shared,width_mm:axialWidth}:shared}
 function displayField(mid:string,f:QuickField):QuickField{return f.key==='width_mm'&&skfAxial(mid)?{...f,label:shared.family==='tapered'?'Полная осевая ширина T (SKF)':'Полная осевая высота H (SKF)'}:f}
 const displaySpec=spec?{...spec,shared:spec.shared.map(f=>displayField(id,f))}:undefined;
 function engineeringContext(_mid:string){
  if(!flat)return undefined; // Legacy QA keeps the explicit formula-only contract.
  const positive=(v:unknown,max:number)=>typeof v==='number'&&Number.isFinite(v)&&v>0&&v<=max?v:null;
  const designation=(selectedBearing?.designation??manualName).slice(0,100);
  const family=typeof shared.family==='string'?shared.family:'';
  const d=positive(shared.bore_mm,5000),D=positive(shared.outer_mm,6000),B=positive(skfAxial(_mid)?axialWidth:shared.width_mm??axialWidth,3000);
  const a=selectedHousing?.user_assembly,b=a?.bearing_ref;
  const same=!!b&&b.designation===designation&&b.family===family&&b.bore_mm===d&&b.outer_mm===D&&b.width_mm===B&&a?.origin!=='unknown'&&!!a?.reference?.trim();
  const exact=!!selectedBearing?.manufacturer?.trim()&&!!selectedBearing?.source_url?.trim()&&!!selectedBearing?.source_locator?.trim();
  const limits=exact?[selectedBearing?.grease_limit_rpm,selectedBearing?.mechanical_limit_rpm].map(v=>positive(v,1e7)).filter((v):v is number=>v!=null):[];
  return {node,designation,housing_designation:(selectedHousing?.designation??housingName).slice(0,100),family,construction:fitConditions.construction,bore_mm:d,outer_mm:D,width_mm:B,
   base_oil:(greaseProfile?.base_oil?.trim()||String(shared.base_oil??'')).slice(0,150),
   metal_cage:fitConditions.metalCage==='yes'?true:fitConditions.metalCage==='no'?false:null,
   bearing_capacity:same?positive(a?.bearing_volume,1e8):null,seal:same?a?.seal??'unknown':'unknown',housing_left_volume:same?a?.housing_left_volume??null:null,housing_right_volume:same?a?.housing_right_volume??null:null,seal_left_volume:same?a?.seal_left_volume??null:null,seal_right_volume:same?a?.seal_right_volume??null:null,speed_limit:limits.length?Math.min(...limits):null};
 }
 function projected(mid:string){
  const sp=byId.get(mid);
  return sp?{shared:Object.fromEntries(visibleShared(sp,methodShared(mid)).map(f=>[f.key,methodShared(mid)[f.key]??null])),params:effectiveLocal(mid)}:null;
 }
 function contextFor(mid:string){
  const base:unknown[]=[node,housing,selectedBearing?.id??null,selectedHousing?.id??null,manualName,housingName,axialWidth,
   shared.bore_mm??null,shared.outer_mm??null,shared.width_mm??null,shared.family??null,
   greaseProfile?.name??null,greaseProfile?.reference??null,origins[mid]??{}];
  if(flat&&cards.find(m=>m.id===mid)?.revision==='p2-0.2.0-dev6')base.push({engineering:engineeringContext(mid)});
  const links=linkedPlanKeys(mid);
  return stableKey(links.length?[...base,{sessionPlanning:links}]:base);
 }
 function mismatch(mid:string,saved:QuickSavedResult){
  if(saved.reason)return saved.reason;
  const m=cards.find(x=>x.id===mid),sp=byId.get(mid),now=projected(mid);
  if(!m||!sp?.enabled||m.revision!==saved.revision||m.unit!==saved.unit)return 'Изменилась редакция или доступность методики.';
  if(!now)return 'Методика недоступна.';
  for(const [old,cur,fields] of [[saved.shared,now.shared,sp.shared],[saved.params,now.params,sp.local]] as const){
   for(const k of new Set([...Object.keys(old),...Object.keys(cur)])){
    if(!Object.is(old[k]??null,cur[k]??null))return (fields.find(f=>f.key===k)?.label??k)+': '+String(old[k]??'не задано')+' → '+String(cur[k]??'не задано')+'.';
   }
  }
  return saved.context!==contextFor(mid)?'Изменился узел, материал или источник входных данных.':'';
 }
 function resultFor(mid:string){const r=results[mid],saved=savedResults[mid];return r?.status==='arithmetic'&&saved&&mismatch(mid,saved)?undefined:r}
 const result=resultFor(id);
 const unsafeDose=doseGuard(id);
 const partialFill=result?.fill_balance?.status==='partial_balance';
 const volumeEstimate=!!result?.fill_balance;
 const guardMessage=guardReason(id);
 const oemDirect=id==='Q-OEM-INITIAL'||id==='Q-OEM-RELUBE';
 const oemOrigin=oemDirect?origins[id]?.value:undefined;
 // No arithmetic RPC here: show the existing live result, or the stale/missing status.
 // The parent restores window scroll in a layout effect; focus after that commit.
 useEffect(()=>{if(!flat||!active||!returnRequest||consumedReturn.current===returnRequest||recovery.state==='loading'||restoringResults)return;if(pane!=='calc'){setPane('calc');return}const el=resultRef.current??staleRef.current??calcPanelRef.current;if(!el)return;const frame=requestAnimationFrame(()=>{reveal(el);consumedReturn.current=returnRequest});return()=>cancelAnimationFrame(frame)},[flat,active,returnRequest,pane,recovery.state,restoringResults,result,savedResults]);
 function invalidateQuick(test:(mid:string)=>boolean,reason:string){
  const retired=(['dose','interval'] as const).filter(key=>!!planLinks[key]&&test(planLinks[key]!));
  const affected=(mid:string)=>test(mid)||retired.some(key=>planAccepts(mid,key)&&local[mid]?.[key]==null);
  setResults(old=>Object.fromEntries(Object.entries(old).filter(([mid])=>!affected(mid))));
  setSavedResults(old=>Object.fromEntries(Object.entries(old).map(([mid,r])=>[mid,affected(mid)?{...r,reason}:r])));
  setPlanFacts(old=>Object.fromEntries(Object.entries(old).filter(([mid])=>!test(mid))));
  removeRemembered(mid=>test(mid));
  if(retired.length){
   setPlanLinks(old=>Object.fromEntries(Object.entries(old).filter(([key])=>!retired.includes(key as PlanKey))));
   setPlanNotice('Связь с исходным расчётом снята. '+reason);
  }
 }
 function choosePlanFact(key:PlanKey,mid:string|null){
  if(busy)return;
  const fact=mid?currentPlanFact(mid):undefined;
  if(mid&&(!fact||fact.key!==key))return;
  if((planLinks[key]??null)===mid)return;
  removeRemembered((_mid,k)=>k===key);
  invalidateQuick(target=>planAccepts(target,key)&&local[target]?.[key]==null,'Изменён источник планирования.');
  setPlanLinks(old=>{const next={...old};if(mid)next[key]=mid;else delete next[key];return next});
  setPlanNotice(mid?'Связь действует для пустых полей планирования в текущем сеансе.':'Связь снята; введите значение вручную или выберите другой источник.');
  setTransferAsk(false);
 }
 // Persistent intentions are deliberately narrower than session links.
 // Context edits revoke the saved intention even while it is only a pending
 // suggestion; a later return to the same numbers does not revive it.
 const rememberedKey=stableKey(remembered);
 const sourceStateKey=stableKey([physicalContext,local,origins,methods.map(m=>[m.id,m.revision,m.kind,m.basis,m.unit,m.source_url,m.source_location]),specs.map(sp=>[sp.id,sp.enabled])]);
 useEffect(()=>{
  if(!remembered||!recovery.ready||!catalog||!specs.length||!methods.length)return;
  const retired=(['dose','interval'] as const).flatMap(key=>{
   const intent=remembered[key];if(!intent)return [];
   if(!liveEvidence||!intentStillMatches(intent,physicalContext,projected(intent.mid),origins[intent.mid]??{},cards.find(m=>m.id===intent.mid))||
      fingerprints&&stableKey(fingerprints)!==stableKey(intent.catalogue))return [intent.mid];
   return [];
  });
  if(retired.length){
   invalidateQuick(mid=>retired.includes(mid),'Сохранённый источник изменён; требуется новый расчёт и выбор.');
   setPlanNotice('Сохранённая связь отозвана: изменились исходные данные или точная редакция каталога.');
  }
 },[rememberedKey,sourceStateKey,catalogueKey,fingerprints,recovery.ready,!!catalog]);
 function rememberCurrent(key:PlanKey){
  const mid=planLinks[key],fact=mid?currentPlanFact(mid):undefined,m=mid?cards.find(x=>x.id===mid):undefined,r=mid?resultFor(mid):undefined;
  if(!mid||!fact||!m||!r||!fingerprints||busy||!recovery.ready||recovery.state==='error')return;
  const intent=makePlanningIntent(key,r,m,physicalContext,origins[mid]??{},fingerprints);
  if(!intent||!intentStillMatches(intent,physicalContext,projected(mid),origins[mid]??{},m))return;
  setRemembered(old=>({...old,version:1,[key]:intent}));
  setPlanNotice('Источник будет сохранён в быстром черновике. После запуска потребуется повторная проверка и отдельное подтверждение связи.');
 }
 function proposalVerified(key:PlanKey){
  const intent=remembered?.[key];
  return !!intent&&!doseGuard(intent.mid)&&!!previewKey&&planningReply?.key===previewKey&&verifiedPlanningProposal(planningReply.reply,previewSha,key,intent,fingerprints);
 }
 async function restorePlanLink(key:PlanKey){
  const intent=remembered?.[key],m=intent?cards.find(x=>x.id===intent.mid):undefined,sp=intent?byId.get(intent.mid):undefined;
  if(!intent||!m||!sp||doseGuard(intent.mid)||!proposalVerified(key)||busy||restoringResults||!planAccepts(id,key)||local[id]?.[key]!=null)return;
  const checkedKey=previewKey;
  setBusy(true);setError('');setTransferAsk(false);
  try{
   // Recheck the acknowledged CAS row on explicit confirmation, not only
   // the earlier displayed proposal. The existing write CAS remains active.
   const fresh=await rpc<PlanningPreview>('quick.draft.planning.preview',{expected_sha256:previewSha,current:quickDraft});
   if(latestPreview.current!==checkedKey)return;
   if(!verifiedPlanningProposal(fresh,previewSha,key,intent,fingerprints))throw Error('Сохранённый источник больше не подтверждён.');
   const r=await rpc<QuickResult>('method.quick.calculate',{id:intent.mid,shared:intent.shared,params:intent.params,context:engineeringContext(intent.mid)});
   if(latestPreview.current!==checkedKey)return;
   if(!verifiedPlanningReplay(r,m,intent))throw Error('Повторный расчёт источника не совпал.');
   const fact=makePlanFact(r,m,sp.scope_info?.object,planContext,{bearing:(selectedBearing?.designation??manualName).trim(),grease:greaseProfile?.name.trim()??'',node,construction:fitConditions.construction,selectedConstruction:selectedBearing?.construction,serviceable:fitConditions.serviceable,route:fitConditions.route});
   if(!fact||planFieldValue(byId.get(id),key,local[id]?.[key],fact)===null)throw Error('Источник не подходит к текущему полю.');
   invalidateQuick(target=>planAccepts(target,key)&&local[target]?.[key]==null,'Источник восстановлен; выполните новый расчёт.');
   setResults(old=>({...old,[intent.mid]:r}));
   setSavedResults(old=>({...old,[intent.mid]:{revision:m.revision,shared:r.input.shared,params:r.input.params,value:intent.value,unit:intent.unit,context:contextFor(intent.mid),step:false}}));
   setPlanFacts(old=>({...old,[intent.mid]:fact}));setPlanLinks(old=>({...old,[key]:intent.mid}));
   setPlanNotice('Связь восстановлена после повторного расчёта. Ручные значения сохранены; для нового результата рассчитайте планирование.');
  }catch(e){if(latestPreview.current===checkedKey){removeRemembered((_mid,k)=>k===key);setPlanNotice('Восстановление отклонено: '+String(e instanceof Error?e.message:e))}}finally{setBusy(false)}
 }
 function validQuick(r:QuickResult,mid:string){
  return r.scope==='formula_only'&&r.method_id===mid&&r.production_approved===false&&r.applicability_verified===false&&r.report_compatible===false;
 }
 // Reproduce the stored arithmetic from the exact current inputs and method
 // revision before displaying a recovered number. Do not recover STEP
 // inputs or manufacture a full passport. Never trust a persisted trace.
 useEffect(()=>{
  if(!restoringResults||!connected||!specs.length||!methods.length)return;
  let live=true;
  void(async()=>{
   const restored:Record<string,QuickResult>={},updated={...savedResults};
   for(const [mid,saved] of Object.entries(savedResults)){
    const reason=mismatch(mid,saved);
    if(reason){updated[mid]={...saved,reason};continue}
    try{
     const r=await quickStartupRead<QuickResult>('method.quick.calculate',{id:mid,shared:saved.shared,params:saved.params,context:engineeringContext(mid)});
     if(!validQuick(r,mid)||r.status!=='arithmetic'||r.value!==saved.value||r.unit!==saved.unit||stableKey(r.input)!==stableKey({shared:saved.shared,params:saved.params}))throw Error('Контрольный результат не совпадает с сохранённым.');
     restored[mid]=r;
    }catch(e){updated[mid]={...saved,reason:'Восстановление не подтверждено: '+String(e instanceof Error?e.message:e)}}
   }
   if(live){setResults(restored);setSavedResults(updated);setRestoringResults(false)}
  })();
  return()=>{live=false};
 },[restoringResults,connected,specs,methods]);

 const fields=displaySpec?visibleShared(displaySpec,methodShared(id)):[];
 const input=Object.fromEntries(fields.map(f=>[f.key,methodShared(id)[f.key]??null]));
 const mainFields=fields.filter(f=>!f.optional),optionalFields=fields.filter(f=>f.optional);
 const material=effectiveGrease(greaseProfile,shared);
 function clearKoyoReference(){
  if(origins['Q-OEM-RELUBE']?.value!==KOYO_205_ORIGIN)return;
  setLocal(old=>({...old,'Q-OEM-RELUBE':{...old['Q-OEM-RELUBE'],value:null}}));
  setOrigins(old=>({...old,'Q-OEM-RELUBE':Object.fromEntries(Object.entries(old['Q-OEM-RELUBE']??{}).filter(([k])=>k!=='value'))}));
  invalidateQuick(mid=>mid==='Q-OEM-RELUBE','Условия таблицы Koyo изменились; подтвердите заново.');
 }
 function applyGrease(g:Grease|null){
  if(busy)return;clearKoyoReference();setGreaseProfile(g);setShared(old=>({...old,...greaseInputs(g)}));invalidateQuick(()=>true,'Изменилась смазка.');setError('');setTransferAsk(false);
  const stale=new Set(['f10','gpf','l10','life','base_interval','fb','f_temp','f_load']);
  setLocal(old=>Object.fromEntries(Object.entries(old).map(([mid,v])=>[mid,Object.fromEntries(Object.entries(v).filter(([k])=>!stale.has(k)))])));
  setOrigins(old=>Object.fromEntries(Object.entries(old).map(([mid,v])=>[mid,Object.fromEntries(Object.entries(v).filter(([k])=>!stale.has(k)))])));
 }
 function invalidate(key:string,value:Param){
  const label=specs.flatMap(s=>s.shared).find(f=>f.key===key)?.label??key;
  invalidateQuick(mid=>!!byId.get(mid)?.shared.some(f=>f.key===key),label+': '+String(shared[key]??'не задано')+' → '+String(value??'не задано')+'.');
 }
 function clearAssistedBearing(){
  setSelectedBearing(null);setObjectRevision(n=>n+1);setFitConditions(unknownFit);setManualDgbb(blankManualDgbb);
  // A geometry change is a new physical context, even for formula-only cards
  // with no dimensions (e.g. a manually supplied free volume). Retain general
  // choices, but not old specimen-specific volumes, catalogue facts or readings.
  const obsolete=(mid:string,k:string)=>isCavitySpecificField(k)||!!byId.get(mid)?.scope_info?.volume_inputs?.[k]||['mass_kg','nmax','n_limit','series','row','k_space','base_interval','fb','f10','life','l10','gpf','c','c_p','c0_p','inner_width','value','additional_mass'].includes(k)||!!origins[mid]?.[k];
  setLocal(old=>Object.fromEntries(Object.entries(old).map(([mid,v])=>[mid,Object.fromEntries(Object.entries(v).filter(([k])=>!obsolete(mid,k)))])));
  setOrigins({});invalidateQuick(()=>true,'Изменились подшипник или его геометрия.');
 }
 // A token describes only the original catalogue choice and its exact
 // revision (including asset hashes for CAD). Never restore a stored result.
 function rememberCatalogue(){
  if(!selectedBearing)return;
  const sameRows=(r:{bearing:ReferenceRow;housing:ReferenceRow|null})=>stableKey(r.bearing)===stableKey(selectedBearing)&&stableKey(r.housing)===stableKey(selectedHousing);
  const c=quickCadCatalog.filter(x=>selectedBearing.id==='quick-cad-bearing:'+x.key&&sameRows(cadNodeRows(x)));
  if(c.length===1){const x=c[0];setCatalogRestore({kind:'cad',key:x.key,revision:stableKey(x),label:[x.housing,x.bearing,x.adapter,x.seal].filter(Boolean).join(' · ')});return}
  const k=(catalog?.node_kits??[]).filter(x=>selectedBearing.id==='quick-kit-bearing:'+x.id&&sameRows(kitNodeRows(x)));
  if(k.length===1){const x=k[0];setCatalogRestore({kind:'kit',key:x.id,revision:stableKey(x),label:[x.housing,x.bearing.designation,x.adapter].filter(Boolean).join(' · ')});}
 }
 function manualBearing(){rememberCatalogue();clearAssistedBearing()}
 function changeAxialWidth(value:number|null){if(Object.is(axialWidth,value))return;manualBearing();setAxialWidth(value);setError('');setTransferAsk(false)}
 function changeShared(key:string,value:Param){if(Object.is(shared[key]??null,value))return;
  if(['rpm','temperature_c','density','bore_mm','outer_mm','width_mm','family'].includes(key))clearKoyoReference();
  if(['bore_mm','outer_mm','width_mm','family'].includes(key))manualBearing();
  if(key==='family'){setAxialWidth(null);setShared(old=>({...old,width_mm:null,[key]:value}))}else setShared(old=>({...old,[key]:value}));
  invalidate(key,value);setError('');setTransferAsk(false)
 }
 function changeLocal(key:string,value:Param){if(Object.is(local[id]?.[key]??null,value))return;setLocal(old=>({...old,[id]:{...old[id],[key]:value}}));setOrigins(old=>{const v={...old[id]};delete v[key];return {...old,[id]:v}});invalidateQuick(mid=>mid===id,(spec?.local.find(f=>f.key===key)?.label??key)+': '+String(local[id]?.[key]??'не задано')+' → '+String(value??'не задано')+'.');setError('');setTransferAsk(false)}
 function applyBearing(row:ReferenceRow){
  if(!spec||busy)return;setCatalogRestore(null);clearAssistedBearing();setSelectedBearing(row);setManualName('');setAxialWidth(row.width_kind==='T'||row.width_kind==='H'?row.dimensions_mm.width_mm??null:null);setFitConditions(fitFromBearing(row));
  const keys=['bore_mm','outer_mm','width_mm','family'];
  setShared(old=>{const n={...old};for(const k of keys)delete n[k];for(const k of keys)n[k]=k==='family'?row.family:k==='width_mm'&&row.width_kind!=='B'?null:row.dimensions_mm[k]??null;return n});
  const additions:Record<string,Values>={};
  for(const s of specs.filter(s=>s.enabled)){
   const v=catalogAssistedLocal(row,s);
   if(Object.keys(v).length)additions[s.id]=v;
  }
  setLocal(old=>{const next={...old};for(const [mid,v] of Object.entries(additions))next[mid]={...next[mid],...v};return next});
  setOrigins(Object.fromEntries(Object.entries(additions).map(([mid,v])=>[mid,Object.fromEntries(Object.keys(v).map(k=>[k,'Подшипник: '+row.manufacturer+' '+row.designation+'; '+row.source_url]))])));
  invalidateQuick(()=>true,'Изменился выбранный подшипник.');setError('');setTransferAsk(false);
 }
 function applyVolume(key:string,value:number,source:string){changeLocal(key,value);setOrigins(old=>({...old,[id]:{...old[id],[key]:'Подшипник: '+source}}))}
 function invalidateVolume(key:string){if(origins[id]?.[key]?.startsWith('Подшипник: Оценка SKF'))changeLocal(key,null)}
 function clearStepValues(){
  const affected=new Set(Object.keys(origins).filter(mid=>Object.values(origins[mid]).some(isStepOrigin)));
  if(!affected.size)return;
  setLocal(old=>stripStepInputs(old,origins).local);
  setOrigins(old=>stripStepInputs(local,old).origins);
  invalidateQuick(mid=>affected.has(mid),'Отозвана проверка исходных STEP.');
  setError('');setTransferAsk(false);
 }
 function clearHousing(){
  setCatalogRestore(null);clearStepValues();
  setSelectedHousing(null);setHousingName('');setObjectRevision(n=>n+1);setFitConditions(old=>({...old,route:'unknown',serviceable:'unknown'}));invalidateQuick(()=>true,'Изменилась комплектация корпуса.');setLocal(old=>Object.fromEntries(Object.entries(old).map(([mid,v])=>[mid,Object.fromEntries(Object.entries(v).filter(([k])=>byId.get(mid)?.scope_info?.volume_inputs?.[k]!=='housing'&&byId.get(mid)?.scope_info?.volume_inputs?.[k]!=='seal'&&!isCavitySpecificField(k)&&!(origins[mid]?.[k]?.startsWith('Корпус: '))))])));setOrigins(old=>Object.fromEntries(Object.entries(old).map(([mid,v])=>[mid,Object.fromEntries(Object.entries(v).filter(([,v])=>!v.startsWith('Корпус: ')))])));
 }
 function beginManual(query:string){
  if(query){
   // A new unresolved designation is a new object; never silently carry
   // over the last bearing dimensions, type, housing or future feed route.
   clearHousing();clearAssistedBearing();setCatalogRestore(null);
   setNode('bare');setHousing('bare');setAxialWidth(null);
   setShared(old=>({...old,bore_mm:null,outer_mm:null,width_mm:null,family:null}));
   setManualName(query);
  }else if(selectedBearing){
   const name=selectedBearing.designation;manualBearing();setManualName(name);
  }
  setManualEntryOpen(true);setError('');setTransferAsk(false);
 }
 function chooseNode(value:QuickNodeKind){if(value===node)return;clearHousing();setNode(value);setHousing(value==='insert'?'pillow':value==='split'?'split':'unknown');setError('');setTransferAsk(false)}
 function applyStandalone(row:ReferenceRow){if(!spec||busy)return;setManualEntryOpen(false);clearHousing();setNode('bare');setHousing('bare');applyBearing(row)}
 function applyMountedRows(b:ReferenceRow,h:ReferenceRow){if(!spec||busy)return;setManualEntryOpen(false);clearHousing();setSelectedHousing(h);setHousingName('');setHousing(h.family as AssemblyFamily);setNode(h.family==='split'?'split':'insert');applyBearing(b);if(flat&&task==='relube'&&fixedInsertRoute('insert',h,b)&&byId.get('Q-OEM-RELUBE')?.enabled)choose('Q-OEM-RELUBE')}
 function applyCadNode(c:QuickCadChoice){const rows=cadNodeRows(c);if(rows.housing)applyMountedRows(rows.bearing,rows.housing);else applyStandalone(rows.bearing)}
 function applyKitNode(k:OEMKit){const rows=kitNodeRows(k);applyMountedRows(rows.bearing,rows.housing)}
 const restoreCad=catalogRestore?.kind==='cad'?quickCadCatalog.filter(c=>c.key===catalogRestore.key&&stableKey(c)===catalogRestore.revision):[];
 const restoreKit=catalogRestore?.kind==='kit'?(catalog?.node_kits??[]).filter(k=>k.id===catalogRestore.key&&stableKey(k)===catalogRestore.revision):[];
 const restoreAvailable=restoreCad.length+restoreKit.length===1;
 function restoreCatalogue(){if(busy||!spec||!restoreAvailable)return;if(restoreCad.length===1)applyCadNode(restoreCad[0]);else if(restoreKit.length===1)applyKitNode(restoreKit[0]);}
 function manualHousing(){const previous=catalogRestore;clearHousing();if(previous)setCatalogRestore(previous);else rememberCatalogue();}
 function applyObject(row:ReferenceRow){if(busy)return;setManualEntryOpen(false);clearHousing();setSelectedHousing(row);setHousingName('');if(row.user_assembly){const a=row.user_assembly;const ref=userBoundBearing(a);if(ref)applyBearing(ref);else{clearAssistedBearing();setManualName('');setAxialWidth(null);setShared(old=>({...old,bore_mm:null,outer_mm:null,width_mm:null,family:null}))}setHousing(a.family);setNode(a.family==='split'?'split':['pillow','flange2','flange4','take_up'].includes(a.family)?'insert':a.family==='machine'?'machine':'custom');setError('');setTransferAsk(false);return;}// A housing-only reference must never retain dimensions of the previous bearing.
 clearAssistedBearing();setManualName('');setAxialWidth(null);setShared(old=>({...old,bore_mm:null,outer_mm:null,width_mm:null,family:null}));
 if(row.family==='multi_bearing'){setNode('multi');setHousing('unknown')}else if(row.kind==='unit'||row.kind==='insert'){setNode('insert');const k=row.housing_style??'';setHousing(/FL/.test(k)?'flange2':/F/.test(k)?'flange4':/T/.test(k)?'take_up':k?'pillow':'unknown')}else{setNode(row.family==='split'?'split':'custom');setHousing(row.family==='split'?'split':'unknown')}setTransferAsk(false)}
 function applyQuantity(row:ReferenceRow,q:ReferenceQuantity){
  if(busy)return;const mid=q.operation==='initial'?'Q-OEM-INITIAL':'Q-OEM-RELUBE';
  if(!byId.get(mid)?.enabled||q.unit!=='g')return;
  applyObject(row);setLocal(old=>({...old,[mid]:{...old[mid],value:q.value}}));setOrigins(old=>({...old,[mid]:{...old[mid],value:'Корпус: '+row.manufacturer+' '+row.designation+'; '+(q.housing_fill_percent!=null?q.housing_fill_percent+'% корпуса; ':'')+q.scope+'; '+row.source_locator+'; '+row.source_url}}));invalidateQuick(x=>x===mid,'Изменено каталожное значение.');setObjectFilter('');setSearch('');choose(mid);
 }
 function updateFitConditions(next:QuickFit){
  next=normalizeServiceFit(next,fixedRoute);
  if(busy)return;
  if(origins['Q-OEM-RELUBE']?.value===KOYO_205_ORIGIN&&stableKey(next)!==stableKey(fitConditions))clearKoyoReference();
  if(flat&&(next.construction!==fitConditions.construction||next.metalCage!==fitConditions.metalCage)){
   const constructionChanged=next.construction!==fitConditions.construction;
   const bearingConflict=next.construction!=='open'||next.metalCage==='no';
   const stale=(mid:string,k:string)=>isStepOrigin(origins[mid]?.[k])||(constructionChanged&&!!origins[mid]?.[k]?.startsWith('Корпус: '+SKF_HOUSING_ORIGIN))||(bearingConflict&&!!origins[mid]?.[k]?.startsWith('Подшипник: Оценка SKF'));
   const affected=new Set(Object.keys(origins).filter(mid=>Object.keys(origins[mid]).some(k=>stale(mid,k))));
   if(affected.size){setLocal(old=>Object.fromEntries(Object.entries(old).map(([mid,v])=>[mid,Object.fromEntries(Object.entries(v).filter(([k])=>!stale(mid,k)))])));setOrigins(old=>Object.fromEntries(Object.entries(old).map(([mid,v])=>[mid,Object.fromEntries(Object.entries(v).filter(([k])=>!stale(mid,k)))])));invalidateQuick(mid=>affected.has(mid),'Изменилось исполнение или подтверждение полости.');}
  }
  setFitConditions(next);
 }
 function choose(mid:string){if(!mid)return;setId(mid);setTask(methodGroup(mid));setScopeFilter('');setScopeFilterOpen(false);setError('');setTransferAsk(false);if(flat){setPane('calc');requestAnimationFrame(()=>{const panel=calcPanelRef.current,control=panel?.querySelector('[aria-label="Методика калькулятора"]');const box=control?.getBoundingClientRect();if(!box||box.top<0||box.bottom>innerHeight)reveal(panel)})}}
 function selectFillMode(mid:string,mode:'aggregate'|'zones'){
  if(busy||!generalFill(mid))return;
  setLocal(old=>({...old,[mid]:switchFillParams(old[mid]??{},mode)}));
  setOrigins(old=>({...old,[mid]:Object.fromEntries(Object.entries(old[mid]??{}).filter(([k])=>!isCavitySpecificField(k)||k==='bearing_volume'))}));
  invalidateQuick(x=>x===mid,'Изменён способ учёта свободных полостей; необходим пересчёт.');choose(mid);
 }
 function capacityConflict(r:QuickResult){
  if(r.value==null||!['initial_mass','initial_volume'].includes(r.kind)||byId.get(r.method_id)?.scope_info?.object!=='bearing')return '';
  const rho=r.input.shared.density??shared.density;
  const volume=r.unit==='cm3'?r.value:r.unit==='g'&&typeof rho==='number'&&rho>0?r.value/rho:null;
  if(volume==null)return '';
  return ['Q-SKF-VOL','Q-NTN-VOL'].flatMap(mid=>{const cap=resultFor(mid);return cap?.status==='arithmetic'&&cap.value!=null&&volume>cap.value+1e-8?['Противоречие оценок: заправка '+fmt(volume)+' см³ > '+fmt(cap.value)+' см³ ('+mid+'). Сверить одну полость и источник; не назначать норму.']:[]}).join(' ');
 }
 async function calculate(mid=id){
   const m=cards.find(x=>x.id===mid),sp=byId.get(mid),request=projected(mid);
   if(!m||!sp?.enabled||!request||!connected||busy)return;
   const sourceIssue=[...sp.shared.map(f=>sourceInputIssue(mid,f,request.shared[f.key])),...sp.local.map(f=>sourceInputIssue(mid,f,request.params[f.key]))].find(Boolean);
   if(sourceIssue){invalidateQuick(x=>x===mid,sourceIssue);setError(sourceIssue);return}
   setBusy(true);setError('');setTransferAsk(false);
   invalidateQuick(x=>x===mid,'Требуется пересчёт.');
   try{
    const r=await quickFormulaRead<QuickResult>({id:mid,...request,context:engineeringContext(mid)});
    if(!validQuick(r,mid))throw Error('Неверный формат ответа');
    setResults(old=>({...old,[mid]:r}));
    if(r.status==='arithmetic'&&r.value!=null){
     const previous=savedResults[mid],why=previous?mismatch(mid,previous):'';
     if(previous&&!previous.step&&why)setChangeHistory(old=>({...old,[mid]:{before:previous.value,after:r.value!,reason:why,unit:r.unit}}));
     else setChangeHistory(old=>Object.fromEntries(Object.entries(old).filter(([key])=>key!==mid)));
     setSavedResults(old=>({...old,[mid]:{revision:m.revision,shared:r.input.shared,params:r.input.params,value:r.value!,unit:r.unit,context:contextFor(mid),step:Object.values(origins[mid]??{}).some(isStepOrigin)}}));
     const fact=makePlanFact(r,m,sp.scope_info?.object,planContext,{bearing:(selectedBearing?.designation??manualName).trim(),grease:greaseProfile?.name.trim()??'',node,construction:fitConditions.construction,selectedConstruction:selectedBearing?.construction,serviceable:fitConditions.serviceable,route:fitConditions.route});
     if(fact&&!doseGuard(mid))setPlanFacts(old=>({...old,[mid]:fact}));
    }else setSavedResults(old=>old[mid]?{...old,[mid]:{...old[mid],reason:r.notes.at(-1)??r.status}}:old);
    if(mid===id&&pane!=='compare')requestAnimationFrame(()=>{const el=resultRef.current,box=el?.querySelector('[data-testid="simple-result-value"]')?.getBoundingClientRect();if(!flat||!box||box.top<0||box.bottom>innerHeight)el?.scrollIntoView({block:flat?'start':'nearest'})});
   }catch(e){const message=String(e instanceof Error?e.message:e);setError(message);setSavedResults(old=>old[mid]?{...old,[mid]:{...old[mid],reason:message}}:old)}finally{setBusy(false)}
 }

 function transfer(){if(!method||!spec||linkedPlanKeys(id).length||doseGuard(id)||(flat&&browsingOther))return;setTransferAsk(false);const source=origins[id]?.value;
  const context:QuickTransferContext={};if(material)context.grease=material;
  // Keep the explicit chosen/identified node, not fabricated defaults.
  if(selectedBearing||manualName.trim()){
   const row=selectedBearing;
   const num=(k:string)=>typeof shared[k]==='number'?shared[k] as number:null;
   const family=typeof shared.family==='string'?shared.family:'';
   context.bearing={designation:(row?.designation??manualName).slice(0,100),family,bore_mm:num('bore_mm'),outer_mm:num('outer_mm'),width_mm:family==='tapered'||family==='thrust'?axialWidth:num('width_mm'),width_kind:family==='tapered'?'T':family==='thrust'?'H':'B',reference:row?[row.source_url,row.source_locator,'точное исполнение и условия проверить.'].filter(Boolean).join(' · ').slice(0,1000):'Ручной ввод; точное исполнение и источник проверить.'};
  }
  if(node!=='bare'&&(selectedHousing||housingName.trim()))context.assembly={family:node==='multi'||node==='machine'?'unknown':housing,designation:(selectedHousing?.designation??housingName).slice(0,100),reference:selectedHousing?[selectedHousing.source_url,selectedHousing.source_locator,'посадка и маршрут не подтверждены.'].filter(Boolean).join(' · ').slice(0,1000):'Ручной ввод; геометрия и монтаж не подтверждены.',origin:'unknown'};
  if(context.assembly&&context.bearing&&result?.fill_balance?.detailed&&result.fill_balance.status==='complete_balance'&&typeof params.zones_reference==='string'){
   const b=context.bearing,ref=bearingReference({...ownBearing,...b});
   if(ref)context.assembly={...context.assembly,bearing_ref:ref,origin:'assumed',reference:('Перенесённый баланс: '+params.zones_reference).slice(0,1000),...Object.fromEntries(result.fill_balance.zones.map(z=>[z.id==='bearing_internal'?'bearing_volume':z.id+'_volume',z.capacity_cm3]))};
  }
  onTransfer?.(method,input,source?{...params,equipment:source,reading_ref:source}:params,context)
 }
 const bearingVolumeKey=Object.entries(spec?.scope_info?.volume_inputs??{}).find(([,v])=>v==='bearing')?.[0];
 const housingVolumeKey=detailedZones?undefined:Object.entries(spec?.scope_info?.volume_inputs??{}).find(([,v])=>v==='housing')?.[0];
 const separateWidth=shared.family==='tapered'||shared.family==='thrust';
 const previewValues=separateWidth?{...shared,width_mm:axialWidth}:shared;
 const dimension=(k:string)=>typeof shared[k]==='number'?shared[k] as number:null;
 const ownBearing:Bearing={designation:(selectedBearing?.designation??manualName).trim(),family:typeof shared.family==='string'?shared.family:'',bore_mm:dimension('bore_mm'),outer_mm:dimension('outer_mm'),width_mm:separateWidth?axialWidth:dimension('width_mm'),width_kind:shared.family==='tapered'?'T':shared.family==='thrust'?'H':'B',construction:'unknown',serviceable:null,side:null,ring:null,metal_cage:null,housing_applicable:null,single_row_deep_groove:null,reference:''};
 const ownAssembly:Assembly|null=node==='bare'||node==='multi'||node==='machine'?null:{...emptyAssembly(),family:housing,designation:(selectedHousing?.designation??housingName).trim(),bearing_ref:bearingReference(ownBearing),origin:'unknown'};
 const dgbbModel=resolveQuickDgbb({node,row:selectedBearing,manual:manualDgbb,designation:ownBearing.designation,family:ownBearing.family,construction:fitConditions.construction,widthKind:ownBearing.width_kind,d:ownBearing.bore_mm,D:ownBearing.outer_mm,B:ownBearing.width_mm});
 const housingShaftA=selectedHousing?.dimensions_mm.shaft_mm,housingShaftB=selectedHousing?.dimensions_mm.shaft_diameter_mm;
 const cadShaft=typeof housingShaftA==='number'&&typeof housingShaftB==='number'&&housingShaftA!==housingShaftB?Number.NaN:housingShaftA??housingShaftB??null;
 const exactCad=selectedCadNode(quickCadCatalog,selectedBearing,selectedHousing);
 const cadContext:QuickCadContext={node,housingFamily:housing,bearingName:ownBearing.designation,bearingManufacturer:selectedBearing?.manufacturer??null,housingName:ownAssembly?.designation??'',housingManufacturer:node==='bare'?null:selectedHousing?.manufacturer??null,family:ownBearing.family,construction:fitConditions.construction,widthKind:ownBearing.width_kind,d:ownBearing.bore_mm,D:ownBearing.outer_mm,B:ownBearing.width_mm,shaft:node==='bare'?null:cadShaft,adapter:node==='bare'?undefined:exactCad?exactCad.adapter:selectedHousing?.adapter,seal:exactCad?(exactCad.seal?'contact':'none'):selectedHousing?.user_assembly?.seal,sealArticle:exactCad?exactCad.seal:undefined,endCover:exactCad?'none':selectedHousing?.user_assembly?.end_cover};
 const oemInitialTable=flat&&id==='Q-OEM-INITIAL'?housingCapacityEvidence(exactCad,cadContext):null;
 const tableComparison=flat&&result?.fill_balance&&origins[id]?.housing_volume?.startsWith('Корпус: '+SKF_HOUSING_ORIGIN)&&origins[id]?.bearing_volume?.startsWith('Подшипник: Оценка SKF')?housingCapacityEvidence(exactCad,cadContext):null;
 const comparisonVb=result?.input.params.bearing_volume,comparisonVh=result?.input.params.housing_volume;
 const catalogueBalance=tableComparison&&typeof comparisonVb==='number'&&typeof comparisonVh==='number'?[{fraction:20,oem:tableComparison.mass20,estimate:tableComparison.referenceDensity*(comparisonVb+.2*comparisonVh)},{fraction:40,oem:tableComparison.mass40,estimate:tableComparison.referenceDensity*(comparisonVb+.4*comparisonVh)}]:null;
 const cavityBinding=flat?makeCavityBinding(cadContext,selectedBearing?.id??null,selectedHousing?.id??null,exactCad?.key??null,fitConditions.metalCage,manualDgbb.brand):null;
 const cavityTargets:CavityTargets={};
 for(const [zone,key] of [['bearing',bearingVolumeKey],['housing',housingVolumeKey]] as const){
  const f=key&&spec?.local.find(x=>x.key===key&&x.type==='number'&&x.min!==x.max&&x.unit==='cm3');
  if(f&&typeof f==='object')cavityTargets[zone]={key:f.key,min:f.min,max:f.max};
 }
 const stepApplied=Object.values(origins[id]??{}).some(isStepOrigin);
 function openGreaseLab(){
  if(!onGreaseLab)return;
  const volume=bearingVolumeKey&&origins[id]?.[bearingVolumeKey]&&typeof params[bearingVolumeKey]==='number'?Number(params[bearingVolumeKey]):null;
  const bearing={...ownBearing,reference:selectedBearing?[selectedBearing.source_url,selectedBearing.source_locator].filter(Boolean).join(' · '):'Ручной ввод; точность геометрии не подтверждена.'};
  const grease:Grease=material??{name:'',nlgi:null,penetration:null,density:dimension('density'),base_oil:'',thickener:'',nu40:null,nu100:null,t_min:null,t_max:null,reference:dimension('density')==null?'':'Плотность введена вручную, температура не задана'};
  const assembly={designation:ownAssembly?.designation??'',reference:[selectedHousing?.source_url,selectedHousing?.source_locator,bearingVolumeKey&&origins[id]?.[bearingVolumeKey]].filter(Boolean).join(' · '),bearing_volume:volume,housing_left_volume:null,housing_right_volume:null};
  onGreaseLab({bearing,grease,assembly,rpm:dimension('rpm'),temperature_c:dimension('temperature_c')},'quick-draft · '+id);
 }
 function openResultStand(){
  if(!method||!result||result.status!=='arithmetic'||!onOpenStand||doseGuard(id))return;
  onOpenStand(structuredClone({scene:{values:previewValues,node,method,result,dgbbModel,cadContext,density:dimension('density'),compact:true,stepCavity:stepApplied},
    bearing:ownBearing.designation,housing:ownAssembly?.designation??'',shaft:cadContext.shaft??null,adapter:cadContext.adapter??null,seal:cadContext.sealArticle??null,grease:material,rpm:dimension('rpm'),temperature:dimension('temperature_c'),method,result}));
 }
 function applyCavityValues(values:CavityAssignment[]){
  if(!flat||busy||!cavityBinding||!values.length)return;
  const valid=values.every(v=>Object.values(cavityTargets).some(f=>f.key===v.key&&Number.isFinite(v.value)&&v.value>0&&v.value>=(f.min??0)&&v.value<=(f.max??Infinity))&&isStepOrigin(v.origin));
  if(!valid)return;
  setLocal(old=>({...old,[id]:{...old[id],...Object.fromEntries(values.map(v=>[v.key,v.value]))}}));
  setOrigins(old=>({...old,[id]:{...old[id],...Object.fromEntries(values.map(v=>[v.key,v.origin]))}}));
  invalidateQuick(mid=>mid===id,'Подставлены новые объёмы STEP.');setError('');setTransferAsk(false);choosePane('calc');
 }
 function originFor(f:QuickField,isLocal:boolean){
  if(isLocal){
   const linked=activePlanFact(id,f.key);
   if(linked)return 'Связано с '+linked.name+' · '+linked.revision+' · условный расчёт текущего сеанса';
   if(origins[id]?.[f.key])return 'Из указанного источника: '+origins[id][f.key];
   if(f.key==='series'&&typeof params.series==='string'&&spec?.nke_rows[params.series])return 'Из строки таблицы NKE 9.5 · '+nkeLabel(params.series);
   if(f.type==='number'&&f.min!=null&&f.min===f.max)return 'Из формулы / таблицы источника';
   return 'Ввод пользователя · сверить с источником';
  }
  if(f.key==='width_mm'&&skfAxial(id))return (selectedBearing?'Каталожная осевая величина · '+selectedBearing.designation:'Ручной ввод осевой величины')+' · '+(shared.family==='tapered'?'T':'H')+' по SKF; B не подставляется';
  if(selectedBearing&&['bore_mm','outer_mm','width_mm','family'].includes(f.key))return 'Каталог подшипника · '+selectedBearing.designation;
  if(greaseProfile&&f.key==='density'&&shared.density===greaseProfile.density)return 'Из карточки смазки · '+greaseProfile.name;
  return 'Ввод пользователя';
 }
 const needsBearing=true;
 const needsHousing=node!=='bare'||!!spec?.scope_info&&['assembly','housing','insert','seal','machine'].includes(spec.scope_info.object)||spec?.scope_info?.mounting==='housing_required';
 const selectedNKE=typeof params.series==='string'?spec?.nke_rows[params.series]:undefined;
 const hintReply=nkeReady&&nkeReply?.key===nkeKey?nkeReply:null;
 const hintRow=hintReply?.hint?.status==='matched'&&hintReply.hint.candidates.length===1&&spec?.nke_rows[hintReply.hint.candidates[0]]?hintReply.hint.candidates[0]:null;
 function acceptNkeHint(){
  if(!hintRow||busy||!nkeReady||!nkeMethod||params.series===hintRow)return;
  changeLocal('series',hintRow);
  setOrigins(old=>({...old,[id]:{...old[id],series:'NKE, табл. 9.5 · обозначение '+nkeDesignation+' · '+nkeLabel(hintRow)+' · строка выбрана пользователем'}}));
 }
 const nkeHelp=nkeMethod&&<section className="gl-source nke-hint" data-testid="nke-hint" data-state={nkeBlocked?'blocked':!nkeReady?'missing':hintReply?.error?'error':!hintReply?'checking':hintRow?'matched':'unrecognized'} aria-live="polite">
  <h3>Строка таблицы по подшипнику</h3>
  {nkeBlocked?<p>Для выбранного закрытого или необслуживаемого исполнения автоматическое предложение не применяется.</p>:!nkeReady?<p>Выберите подшипник с обозначением и типом. Без этих данных строка выбирается вручную.</p>:!hintReply?<p>Проверяется обозначение {nkeDesignation}…</p>:hintReply.error?<p>{hintReply.error}</p>:hintRow?<><p><b data-testid="nke-hint-designation">{nkeDesignation}</b> · <span data-testid="nke-hint-row">{nkeLabel(hintRow)}</span></p><p>a = {fmt(spec!.nke_rows[hintRow][0])}; b = {fmt(spec!.nke_rows[hintRow][1])}</p>
   {params.series&&params.series!==hintRow&&<p className="notice" data-testid="nke-hint-conflict">Текущая строка отличается от распознанной. Сверьте исполнение; выбор не заменён автоматически.</p>}
   <button type="button" data-testid="nke-hint-apply" disabled={busy||params.series===hintRow} onClick={acceptNkeHint}>{params.series===hintRow?'Строка выбрана':'Использовать предложенную строку'}</button>
  </>:<p>Однозначное соответствие обозначения {nkeDesignation} не найдено. Проверьте точную серию по оригиналу.</p>}
  <small>Это подбор строки существующей таблицы, не проверка применимости. Исполнение, условия и оригинальную страницу необходимо сверить; значения коэффициентов не изменены.</small>
 </section>;
 const primaryPlan=spec?planningPrimary(spec.id):null;
 const localField=(f:QuickField,zoneCell=false)=>{
  const linked=activePlanFact(id,f.key);
  return <div key={id+':'+f.key} data-simple-local={f.key}>{linked?<div className="reference-applied plan-linked-field" data-testid={'plan-linked-'+f.key}><small>{f.label}</small><b>{fmt(linked.value)} {unit(linked.unit)}</b><small>{linked.name}</small><button type="button" disabled={busy} onClick={()=>choosePlanFact(f.key as PlanKey,null)}>Снять связь и ввести вручную</button></div>:<Field f={f} value={params[f.key]??null} onChange={v=>changeLocal(f.key,v)} rows={spec?.nke_rows??{}} mid={id}/>}
   {flat&&!zoneCell&&<FieldOrigin origin={originFor(f,true)} range={engineeringRange(id,f)} showRange={visibleEngineeringRange(id,f)}/>} {flat&&zoneCell&&origins[id]?.[f.key]&&<FieldOrigin origin={originFor(f,true)} range={engineeringRange(id,f)}/>}
  </div>
 };
 const zoneLabels=[['bearing','Подшипник'],['housing_left','Корпус слева'],['housing_right','Корпус справа'],['seal_left','Уплотнение слева'],['seal_right','Уплотнение справа']] as const;
 const zoneFieldKeys=new Set<string>(zoneLabels.flatMap(([key])=>[key+'_volume',key+'_fraction']));
 const shownLocal=spec?shownFillFields(id,spec.local,params,!flat).filter(f=>!primaryPlan||primaryPlan.includes(f.key)):[];
 const showZoneInputs=flat&&detailedZones&&zoneLabels.every(([key])=>['volume','fraction'].every(suffix=>shownLocal.some(f=>f.key===key+'_'+suffix)));
 const availablePlanFacts=primaryPlan?Object.keys(planFacts).map(currentPlanFact).filter((f):f is PlanFact=>!!f&&planAccepts(id,f.key)):[];
 const handoff=primaryPlan&&<section className="gl-source" data-testid="planning-handoff">
  <h3>Взять из расчётов этого узла</h3>
  <p>Одна обслуживаемая опора · обычное пополнение SKF. Выбирайте совместимые дозу и интервал одного режима. Расчёт не подтверждает технологию смазывания.</p>
  {(['dose','interval'] as const).filter(key=>planAccepts(id,key)).map(key=><div key={key} className="reference-detail planning-handoff-slot" data-testid={'handoff-'+key}><b>{key==='dose'?'Доза пополнения':'Интервал пополнения'}</b>
   {availablePlanFacts.filter(f=>f.key===key).map(f=><div key={f.mid} className="actions"><button type="button" disabled={busy||planLinks[key]===f.mid} data-testid={'handoff-use-'+f.mid} onClick={()=>choosePlanFact(key,f.mid)}>{planLinks[key]===f.mid?'Связано: ':'Использовать: '}{f.name} · {fmt(f.value)} {unit(f.unit)}</button>{planLinks[key]===f.mid&&<button type="button" disabled={busy} data-testid={'handoff-clear-'+key} onClick={()=>choosePlanFact(key,null)}>Снять связь</button>}</div>)}
   {planLinks[key]&&currentPlanFact(planLinks[key]!)&&!remembered?.[key]&&<div className="actions"><button type="button" data-testid={'handoff-remember-'+key} disabled={busy||!fingerprints||!recovery.ready||recovery.state==='error'} onClick={()=>rememberCurrent(key)}>Запомнить для следующего запуска</button>{!fingerprints&&<small>Постоянная связь требует однозначной точной карточки узла и смазки; обычная связь в сеансе доступна.</small>}</div>}
   {remembered?.[key]&&<div className="notice planning-recovery-card" data-testid={'handoff-recovery-'+key} data-state={planLinks[key]===remembered[key]?.mid?'active':proposalVerified(key)?'verified':!previewKey||planningReply?.key!==previewKey?'checking':'unavailable'}>
    <b>Сохранённый источник · {cards.find(m=>m.id===remembered[key]?.mid)?.name??remembered[key]?.mid}</b>
    {planLinks[key]===remembered[key]?.mid?<small className="planning-recovery-detail">Источник запомнен. После перезапуска связь не активируется автоматически.</small>:proposalVerified(key)?<p className="planning-recovery-detail">Повторный расчёт совпал: {fmt(remembered[key]?.value)} {unit(remembered[key]?.unit??'')}. Норма не утверждена.</p>:<small className="planning-recovery-detail">{planningReply?.key===previewKey&&planningReply?.error?'Не удалось проверить сохранённый источник.':!fingerprints?'Ожидается точная каталожная редакция.':!previewKey||planningReply?.key!==previewKey?'Проверка сохранённого источника…':'Источник не подтверждён; пересчитайте методику.'}</small>}
    <div className="actions planning-recovery-actions">{planLinks[key]!==remembered[key]?.mid&&proposalVerified(key)&&<button type="button" data-testid={'handoff-restore-'+key} disabled={busy||restoringResults||local[id]?.[key]!=null} onClick={()=>void restorePlanLink(key)}>Восстановить связь</button>}
    <button type="button" data-testid={'handoff-forget-'+key} disabled={busy} onClick={()=>{removeRemembered((_mid,k)=>k===key);setPlanNotice('Источник больше не запоминается между запусками.')}}>Не запоминать</button></div>
   </div>}
   {!availablePlanFacts.some(f=>f.key===key)&&!remembered?.[key]&&<small data-testid={'handoff-empty-'+key}>Нет актуального результата. Сначала рассчитайте {key==='dose'?'SKF: пополнение сбоку / через кольцо':'интервал SKF'} при выбранных узле, смазке и режиме.</small>}
   {local[id]?.[key]!=null&&<small>Здесь уже введено значение вручную. Оно сохраняется; очистите поле, чтобы использовать связанный результат.</small>}
  </div>)}
  {planNotice&&<p role="status" data-testid="handoff-notice">{planNotice}</p>}
  <small>Связи подставляют только пустые поля. Для точных каталожных карточек источник можно запомнить отдельно. После перезапуска он перепроверяется, но связь восстанавливается только по вашей кнопке. Изменение источника, узла, смазки или режима отзывает сохранённое намерение.</small>
 </section>;
 const sharedField=(f:QuickField)=><div key={f.key} data-simple-input={f.key}><Field f={f} value={methodShared(id)[f.key]??null} onChange={v=>f.key==='width_mm'&&skfAxial(id)?changeAxialWidth(typeof v==='number'?v:null):changeShared(f.key,v)} rows={{}} mid={id}/>{flat&&<FieldOrigin origin={originFor(f,false)} range={engineeringRange(id,f)} showRange={visibleEngineeringRange(id,f)}/>}</div>;
 // Do not hide startup failures behind the saved-result gate. A failed
 // recovery read must not enable an empty draft or overwrite the saved row.
 if(connected&&!recovery.ready&&recovery.state==='error')return <section className="panel" data-testid="simple-calculator"><div role="alert" data-testid="quick-startup-recovery-error"><b>Не удалось прочитать сохранённый быстрый черновик</b><p>{recovery.error}. Сохранённые данные не заменены. Повторите чтение.</p><button type="button" data-testid="quick-startup-retry-recovery" onClick={()=>void recovery.load(row=>{if(row)restoreQuick(row.draft)}).catch(()=>{})}>Повторить загрузку черновика</button></div></section>;
 if(connected&&loadError)return <section className="panel" data-testid="simple-calculator"><div role="alert" data-testid="quick-startup-specs-error"><b>Не удалось загрузить методики калькулятора</b><p>{loadError}. Ввод из сохранённого черновика не сброшен; результаты ещё не подтверждены.</p><button type="button" data-testid="quick-startup-retry-specs" onClick={()=>{setLoadError('');setSpecsAttempt(n=>n+1)}}>Повторить загрузку методик</button></div></section>;
 if(!connected||recovery.state==='loading'||!specs.length||restoringResults)return <section className="panel" data-testid="simple-calculator"><p data-testid="quick-startup-stage" data-stage={!connected?'connecting':recovery.state==='loading'?'draft':!specs.length?'specs':'replay'}>Подключение и проверка сохранённого быстрого черновика…</p></section>;
 const materialCard=<QuickMaterial catalog={catalog} value={material} temperature={dimension('temperature_c')} manualDensity={dimension('density')} disabled={busy||!connected} onApply={applyGrease} onSave={onSaveReference} replacementMode={flat&&task==='replacement'} onApplyAndReturn={flat?g=>{applyGrease(g);choosePane(task==='replacement'?'grease':'calc')}:undefined}/>;
 const volumeTools=<>
   {bearingVolumeKey&&!separateWidth&&<BearingVolumeAssistant key={id+':'+objectRevision} bearing={selectedBearing} geometry={{bore_mm:typeof shared.bore_mm==='number'?shared.bore_mm:null,outer_mm:typeof shared.outer_mm==='number'?shared.outer_mm:null,width_mm:typeof shared.width_mm==='number'?shared.width_mm:null}} onApply={(v,source)=>applyVolume(bearingVolumeKey,v,source)} onInvalidate={()=>invalidateVolume(bearingVolumeKey)}/>}
   {housingVolumeKey&&<HousingVolumeAssistant key={id+':'+objectRevision} onApply={(v,source)=>{changeLocal(housingVolumeKey,v);setOrigins(old=>({...old,[id]:{...old[id],[housingVolumeKey]:'Корпус: '+source}}))}} onInvalidate={()=>{if(origins[id]?.[housingVolumeKey]?.startsWith('Корпус: Оценка цилиндрических'))changeLocal(housingVolumeKey,null)}}/>}
</>;
 const methodGuide=method&&spec?<>
   <QuickSection className="simple-source" data-testid="simple-source" title={<>Как считать, источник и условия применения</>}>{<p><b>Формула:</b> {method.formula}</p>}<MethodGuide method={method} spec={displaySpec??spec} activeFillParams={flat?params:undefined} selectedNke={typeof params.series==='string'?params.series:undefined} onSelectNke={flat?v=>changeLocal('series',v):undefined} disabled={busy}/>{method.source_url&&<p className="url"><a href={method.source_url} target="_blank" rel="noreferrer">Первоисточник · {method.source_location}</a></p>}
    {!flat&&result&&<QuickSection title={<>Ход расчёта</>}><Trace result={result}/></QuickSection>}
   </QuickSection>
</>:null;
 const methodObjectFilter=<label className="field"><span>Объект методики</span><select aria-label="Объект методики" value={objectFilter} disabled={busy} onChange={e=>setObjectFilter(e.target.value)}><option value="">Все объекты</option>{objects.map(([k,v])=><option key={k} value={k}>{v}</option>)}</select></label>;
 const methodFilters=<>{/* Discovery filters: never change the active calculation. */}<label className="field"><span>Найти по названию</span><input aria-label="Поиск в калькуляторе" value={search} disabled={busy} placeholder="SKF, NKE, периодичность…" onChange={e=>setSearch(e.target.value)}/></label>
  {flat?methodObjectFilter:<QuickSection className="reference-help" title={<>Фильтр по объекту расчёта</>}>{methodObjectFilter}</QuickSection>}</>;
 const methodSearch=flat?<>{/* Operation selection comes first in the flat workspace. */}{specs.length>0&&<MethodPicker key={pickerEntry.revision} initialPurpose={pickerEntry.purpose} compact onEditConditions={()=>reveal(servicePanelRef.current)} methods={methods} specs={specs} activeId={id} filters={methodFilters} objectFilter={objectFilter} search={search} onResetFilters={()=>{setSearch('');setObjectFilter('')}} context={fitContext} local={local} disabled={busy} onConditions={updateFitConditions} onChoose={choose}/>}</>:<QuickSection className="reference-help" title={<>Расширенный поиск методик</>}>{methodFilters}{specs.length>0&&<MethodPicker methods={methods} specs={specs} activeId={id} objectFilter={objectFilter} search={search} onResetFilters={()=>{setSearch('');setObjectFilter('')}} context={fitContext} local={local} disabled={busy} onConditions={updateFitConditions} onChoose={choose}/>}</QuickSection>;
 const nodeSettings=<>
 <QuickSection className="panel quick-object" data-testid="quick-object" title={<>Ручной ввод и дополнительные настройки <small>необязательно</small></>}><fieldset disabled={busy} className="quick-object-fields">
  <div className="quick-object-head"><label className="field"><span>Объект смазывания (необязательно)</span><select aria-label="Объект смазывания" value={node} disabled={busy} onChange={e=>chooseNode(e.target.value as QuickNodeKind)}>{Object.entries(nodeLabels).map(([k,v])=><option key={k} value={k}>{v}</option>)}</select></label><div><small>Подшипник</small><b data-testid="quick-bearing-name">{selectedBearing?selectedBearing.designation:manualName||'Ручной ввод'}</b></div>{node!=='bare'&&<div><small>Корпус / узел</small><b>{selectedHousing?selectedHousing.designation:housingName||'Не выбран'}</b></div>}</div>
  {selectedHousing&&node!=='bare'&&/^SNL\s*520[-–]617$/i.test(selectedHousing.designation)&&!exactCad&&<p className="notice" data-testid="quick-housing-conflict">Подшипник {selectedBearing?.designation||manualName||'с ручными размерами'} не подтверждён для корпуса {selectedHousing.designation}: каталожная комплектация должна совпадать по обозначению, размерам d/D/B, посадке, валу, втулке и уплотнению. Выберите точную комплектацию из списка; геометрия такого сочетания не подтверждена.</p>}
  {needsBearing&&<QuickSection className="reference-help" data-testid="simple-bearing-reference" title={<>Найти подшипник в справочнике{selectedBearing?' · '+selectedBearing.designation:''}</>}><ReferenceLookup catalog={catalog} mode="bearing" onBearing={applyBearing}/></QuickSection>}
  {node==='bare'&&<OpenDgbbPicker disabled={busy||!spec} onApply={applyBearing}/>}
  {needsHousing&&<QuickSection className="reference-help" data-testid="simple-housing-reference" title={<>Найти корпус, узел и каталожное количество</>}><ReferenceLookup catalog={catalog} mode="housing" onQuantity={applyQuantity} onObject={applyObject} onCadChoice={applyCadNode}/><p className="muted">Свободная полость требует подтверждённого внутреннего объёма. Каталожную порцию нельзя вводить вместо объёма.</p></QuickSection>}
  <QuickSection className="reference-help" data-testid="quick-manual" title={<>Ручной ввод / уточнение геометрии для 3D</>}><fieldset className="simple-fields" disabled={busy}>
  <label className="field"><span>Обозначение (по желанию)</span><input aria-label="Обозначение для 3D" value={selectedBearing?.designation??manualName} onChange={e=>{manualBearing();setManualName(e.target.value)}}/></label>
  <label className="field"><span>Тип для 3D</span><select aria-label="Тип для 3D" value={String(shared.family??'')} onChange={e=>changeShared('family',e.target.value||null)}><option value="">Не задан</option>{Object.entries(previewFamilies).filter(([k])=>k!=='insert').map(([k,v])=><option key={k} value={k}>{v}</option>)}</select></label>
  {['bore_mm','outer_mm','width_mm'].map((k,i)=><LocaleNumber key={k} label={i===2&&separateWidth?'3D: полная ширина '+(shared.family==='tapered'?'T':'H')+', мм':['3D: d, мм','3D: D, мм','3D: ширина, мм'][i]} value={i===2&&separateWidth?axialWidth:typeof shared[k]==='number'?shared[k] as number:null} min={.000001} onChange={v=>{if(i===2&&separateWidth)changeAxialWidth(v);else changeShared(k,v)}}/>)}
  {node==='bare'&&shared.family==='ball'&&<div className="reference-help" data-testid="open-dgbb-manual">
   <label className="confirm"><input type="checkbox" aria-label="Подтверждаю открытый однорядный радиальный с цилиндрическим отверстием" disabled={selectedBearing?.id.startsWith('open-dgbb:')||selectedBearing?.construction==='sealed'||selectedBearing?.construction==='shielded'} checked={fitConditions.construction==='open'&&(!!selectedBearing?.id.startsWith('open-dgbb:')||manualDgbb.confirmed)} onChange={e=>{setManualDgbb(v=>({...v,confirmed:e.target.checked}));updateFitConditions({...fitConditions,construction:e.target.checked?'open':'unknown'})}}/>Открытый однорядный радиальный шариковый с цилиндрическим отверстием (для 3D)</label>
   {!selectedBearing&&<label className="field"><span>Производитель фирменного исполнения</span><select aria-label="Производитель для 3D" value={manualDgbb.brand} onChange={e=>{clearStepValues();setManualDgbb(v=>({...v,brand:e.target.value}))}}><option value="">Не указан / базовое исполнение</option><option value="Timken">Timken</option><option value="SKF">SKF</option><option value="other">Другой</option></select></label>}
   <small className="muted">Уточнение только для подбора. Не является подтверждением применимости формулы; неизвестное исполнение не отображается.</small>
  </div>}
  <LocaleNumber label="3D: обороты, об/мин" value={typeof shared.rpm==='number'?shared.rpm:null} min={0} onChange={v=>changeShared('rpm',v)}/>
  {node!=='bare'&&<><label className="field"><span>Обозначение корпуса</span><input aria-label="Обозначение корпуса для 3D" value={selectedHousing?.designation??housingName} onChange={e=>{manualHousing();setHousingName(e.target.value)}}/></label><label className="field"><span>Типовая форма корпуса</span><select aria-label="Типовая форма корпуса" value={housing} onChange={e=>{manualHousing();setHousing(e.target.value as AssemblyFamily)}}>{Object.entries({unknown:'Не задана',split:'Разъёмный',pillow:'Стоечный',flange2:'Фланец 2 болта',flange4:'Фланец 4 болта',take_up:'Натяжной'}).map(([k,v])=><option key={k} value={k}>{v}</option>)}</select></label></>}
  </fieldset><p className="muted">Ручные поля не обязательны для формулы. Для одиночного подшипника модель выбирается только по точному каталогу. Для конического и упорного подшипника полная осевая ширина T/H для 3D хранится отдельно от ширины, требуемой формулой.</p></QuickSection>
 {!flat&&methodSearch}
 <QuickSaveReference bearing={ownBearing} assembly={ownAssembly} onSave={onSaveReference} disabled={busy||!connected}/></fieldset>
 </QuickSection>
</>;
 const analysisTools=result&&spec&&result.status==='arithmetic'&&(!flat||!unsafeDose)?<>
    {result.value!=null&&<Sensitivity base={{id:result.method_id,...result.input,value:result.value,unit:result.unit,basis:result.basis,kind:result.kind}} spec={spec}/>}
    {result.planning&&<QuickSection title={<>Дополнительные результаты</>}><div className="simple-derived">{Object.entries(result.planning).map(([k,v])=><div key={k}><small>{planningLabels[k]??k}</small><b>{typeof v==='number'?fmt(v):v?'Да':'Нет'}</b></div>)}</div></QuickSection>}
</>:null;
 const comparison=marked.length>0&&<section ref={comparisonRef} tabIndex={-1} aria-label="Сравнение отмеченных результатов" className="panel simple-comparison" data-testid="simple-comparison"><h2>Сравнение ({marked.length})</h2><p className="muted">Только отмеченные результаты. Сверяйте объект, операцию, единицы, исходные величины и коэффициенты. Разные объекты, операции, единицы и способы подачи не усредняются. Полная заправка узла, заправка подшипника и добавляемая порция — разные величины.</p><div className="simple-compare-list">{marked.map(mid=>{const r=resultFor(mid),saved=savedResults[mid];return <div className="simple-compare-row" data-testid="simple-compare-row" data-method-id={mid} data-state={r?.status==='arithmetic'?'current':'stale'} key={mid}><div><button type="button" className="simple-text-button" onClick={()=>choose(mid)} disabled={busy}>{cards.find(m=>m.id===mid)?.name??mid}</button>{r?.status==='arithmetic'?<><b data-testid="simple-compare-value">{fmt(r.value)} {unit(r.unit)}</b>{doseGuard(mid)&&<small className="notice" data-testid="mechanic-compare-guard">Только учебная арифметика. Рабочий результат для текущих условий недоступен.</small>}<small>{r.formula} · {resultReason(r)}</small><small data-testid="simple-compare-substitution">{substitution(r)??[...Object.entries(r.input.shared),...Object.entries(r.input.params)].filter(([,v])=>v!=null).map(([k,v])=>`${traceLabels[k]??k}: ${typeof v==='number'?fmt(v):String(v)}`).join(' · ')}</small><small>{kind[r.kind]??r.kind} · {byId.get(mid)?.scope_info?.label??'Объект методики'} · {basisLabel(r.basis)}</small>{r.fill_balance&&<small>{r.fill_balance.status==='complete_balance'?'Баланс всех заданных зон (оценка)':'Заправка всего узла не определена; масса рассчитанных полостей'}</small>}{capacityConflict(r)&&<small className="notice">{capacityConflict(r)}</small>}</>:<><small>Требуется пересчёт{saved?': '+(mismatch(mid,saved)||'результат не подтверждён.'):' — сохранён только выбор методики.'}</small>{saved&&!saved.step&&<small>Устаревший результат: {fmt(saved.value)} {unit(saved.unit)} (не использовать)</small>}<button type="button" disabled={busy||!byId.get(mid)?.enabled} aria-label={'Пересчитать '+mid} onClick={()=>void calculate(mid)}>Пересчитать</button>{error&&<small className="field-error">{error}</small>}</>}</div><button type="button" aria-label={'Убрать из сравнения '+mid} onClick={()=>setMarked(old=>old.filter(x=>x!==mid))}>×</button></div>})}</div></section>;
 // Independent maintenance outcomes. No RPC, plan link, auto-approval or
 // averaging is performed by this read-only display. Reuse the live guards.
 const activePurpose=methodGroup(id);
 const pairedPurpose=activePurpose==='relube'?'interval':activePurpose==='interval'?'relube':null;
 const pairContextConfirmed=fitConditions.serviceable==='yes'&&fitConditions.route!=='unknown'&&fitConditions.construction!=='unknown'&&(!fixedRoute||fitConditions.route===fixedRoute);
 const companionRows=flat&&pairedPurpose&&pairContextConfirmed?rankMechanicMethods(cards,specs,pairedPurpose,fitContext,local).flatMap(({m,fit})=>{
  const r=resultFor(m.id);
  return (fit.state==='candidate'||fit.state==='clarify')&&r?.status==='arithmetic'&&r.value!=null&&!doseGuard(m.id)?[{m,r}]:[];
 }):[];
 const companion=flat&&pairedPurpose?<section className="dev9-companion" data-testid="dev9-companion" data-purpose={pairedPurpose} data-state={!pairContextConfirmed?'blocked':companionRows.length?'calculated':'missing'} aria-label={pairedPurpose==='relube'?'Сохранённые расчёты пополнения':'Сохранённые расчёты периодичности'}>
  <div data-testid={pairedPurpose==='relube'?'mechanic-existing-dose':'dev9-interval-outcome'}><h3>{pairedPurpose==='relube'?'Количество пополнения':'Периодичность'}</h3>
  {!pairContextConfirmed?<p>Не подтверждены обслуживание / путь подачи.</p>:companionRows.length?companionRows.map(({m,r})=><div className="dev9-companion-row" key={m.id} data-method-id={m.id}><b data-testid="dev9-companion-value">{fmt(r.value)} {unit(r.unit)}</b><small>{m.name} · {byId.get(m.id)?.scope_info?.label??'Объект методики'}</small><button type="button" className="quick-text-link" disabled={busy} onClick={()=>choose(m.id)}>К расчёту</button></div>):<p>Не рассчитано.</p>}</div>
  {companionRows.length>0?<small>Независимый расчёт; применимость проверить.</small>:<button type="button" className="quick-text-link" disabled={busy} onClick={()=>{setTask(pairedPurpose);setScopeFilter('');setScopeFilterOpen(false);setPane('calc');requestAnimationFrame(()=>reveal(calcPanelRef.current))}}>{pairedPurpose==='relube'?'К пополнению':'К периодичности'}</button>}
 </section>:null;
 const inlineReference=<div ref={inlineSourceRef} tabIndex={-1} className="dev7-inline-reference" data-testid="dev7-inline-reference">{needsSourceChart(id)&&<button type="button" className="quick-text-link" data-testid="dev7-open-source-library" onClick={()=>choosePane('method','source')}>Подготовить оригиналы для работы без сети →</button>}{methodGuide}</div>;
 const analysisBlock=<div ref={analysisPanelRef} tabIndex={-1} data-quick-pane="analysis" className="dev8-analysis">{result&&spec&&result.status==='arithmetic'?(unsafeDose?<div className="notice" data-testid="dev71-analysis-blocked"><h3>{blockedLabel(id)}</h3><p>{guardMessage} Рабочие графики и таблицы недоступны до подтверждения условий.</p></div>:analysisTools):<p className="muted">График чувствительности и расчётные таблицы появятся после расчёта.</p>}</div>;
 const inlineCalculatedEvidence=flat&&result?.status==='arithmetic'&&!unsafeDose;
 const resultPanel=method&&spec?<>   {result&&<section ref={resultRef} tabIndex={-1} aria-label="Результат текущего расчёта" className="simple-result" data-testid="simple-result" data-status={result.status} aria-live="polite">
    <div className={'dev9-result-head'+(companion?' dev9-result-paired':'')}><div className="dev9-active-outcome">
    {flat&&pairedPurpose&&<h3>{activePurpose==='relube'?'Количество пополнения':'Периодичность'}</h3>}
    <small data-testid="simple-result-status">{result.status==='arithmetic'?(unsafeDose?'Только учебная арифметика · рабочий результат недоступен':partialFill?'По указанным полостям · заправка всего узла не определена':volumeEstimate?'Баланс заданных полостей · инженерная оценка':oemDirect?(oemOrigin?'Табличная норма · источник указан':'Введённая норма · источник OEM не подтверждён'):'Расчёт по формуле · актуален'):statuses[result.status]??result.status}</small>
    <strong data-testid="simple-result-value">{unsafeDose&&result.status==='arithmetic'?blockedLabel(id):fmt(result.value)} {!unsafeDose&&result.value!==null?unit(result.unit):''}</strong>
    {flat&&<small data-testid="dev92-result-scope">{method.name} · {partialFill?'Рассчитанные полости':spec.scope_info?.label??'Объект не подтверждён'}</small>}</div>{companion}</div>
    
    {flat&&result.status==='arithmetic'&&!unsafeDose&&result.fill_balance?.detailed&&<section className="dev13-zone-balance" data-testid="dev13-zone-balance"><h3>Баланс отдельных полостей</h3><div className="quick-evidence-wrap"><table className="dev13-zone-table"><thead><tr><th scope="col">Полость</th><th scope="col">Объём, см³</th><th scope="col">Доля, %</th><th scope="col">Смазка, г</th><th scope="col">Остаток, см³</th></tr></thead><tbody>{result.fill_balance.zones.map(z=><tr key={z.id}><th scope="row">{z.label}</th><td>{fmt(z.capacity_cm3)}</td><td>{fmt(z.fraction_percent)}</td><td>{fmt(z.mass_g)}</td><td>{fmt(z.unfilled_cm3)}</td></tr>)}</tbody></table></div></section>}
    {result.status==='arithmetic'&&['Q-RENEW','Q-RENEW-ASSEMBLY'].includes(id)&&<p className="notice">Предварительная масса после полного удаления старой смазки. Подтвердите удаление в полном расчёте.</p>}
    {partialFill&&!unsafeDose&&<p className="notice" data-testid="dev12-partial-fill"><b>Заправка всего узла не определена.</b> Подтвердите все отдельные полости, включая уплотнения, или используйте точную норму изготовителя.</p>}
    {catalogueBalance&&<section className="gl-source" data-testid="dev12-oem-balance" style={{overflowX:'auto'}}><b>Сверка оценок с таблицей SKF</b><p>При ρ = 0,95 и 100% заполнения подшипника, отдельно от текущих долей.</p><table><thead><tr><th>Корпус</th><th>Таблица, г</th><th>Две оценки, г</th><th>Разница, г</th></tr></thead><tbody>{catalogueBalance.map(row=><tr key={row.fraction}><td>{row.fraction}%</td><td>{fmt(row.oem)}</td><td>{decimal(row.estimate,2)}</td><td>{decimal(row.estimate-row.oem,2)}</td></tr>)}</tbody></table><small>Норма SKF включает подшипник и стандартные уплотнения. Повторно их не прибавлять. Оценочные объёмы не гарантируют воспроизведение таблицы; при совпадающем исполнении применяйте норму OEM.</small></section>}
    {unsafeDose&&<p role="alert" className="notice" data-testid="mechanic-dose-blocked">{guardMessage} В план обслуживания результат не передаётся.</p>}
    {unsafeDose&&result.value!==null&&<details data-testid="mechanic-teaching-only"><summary>Учебная арифметика · {isDoseMethod(id)?'не использовать как дозу':'не использовать для обслуживания'}</summary><p>{fmt(result.value)} {unit(result.unit)}. Число получено формулой, но использовать его для смазывания нельзя без подтверждения конструкции и канала.</p></details>}
    {result.status==='arithmetic'&&result.notes.slice(1).map((note,i)=><p key={i} className="muted" data-testid="engineering-result-note">{note}</p>)}{result.status==='arithmetic'&&capacityConflict(result)&&<p className="notice" data-testid="capacity-conflict">{capacityConflict(result)}</p>}
    {result.status==='arithmetic'?<>{!unsafeDose&&substitution(result)&&<p className="simple-substitution" data-testid="simple-substitution">{substitution(result)}</p>}{flat&&!unsafeDose&&<div className="dev13-result-source" data-testid="dev13-source-summary"><b>{oemDirect?'Источник нормы OEM':'Первоисточник расчёта'}</b>{oemDirect?<span data-testid="dev131-oem-provenance">{oemOrigin||'Введено пользователем. Уточните оригинал, точную комплектацию, операцию и количество на одну точку или весь узел в полном паспорте.'}</span>:method.source_url?<a href={method.source_url} target="_blank" rel="noreferrer">{method.source_location||method.source_url}</a>:<span>{method.source_location||'Ссылка не указана в карточке методики'}</span>}</div>}<div className="simple-result-actions"><button type="button" data-testid="simple-compare-toggle" aria-label="Сравнить результат" aria-pressed={marked.includes(id)} onClick={()=>setMarked(old=>old.includes(id)?old.filter(x=>x!==id):[...old,id])}>{marked.includes(id)?'В сравнении · убрать':'В сравнение'}</button>{onOpenStand&&!unsafeDose&&<button type="button" data-testid="quick-open-stand" onClick={openResultStand}>Открыть на 3D-стенде</button>}{flat&&onTransfer&&!unsafeDose&&linkedPlanKeys(id).length===0&&<button type="button" onClick={()=>hasDraft?setTransferAsk(true):transfer()}>В полный расчёт и паспорт</button>}{linkedPlanKeys(id).length>0&&<small>Связанный расчёт действует в сеансе. Для полного паспорта подтвердите исходные значения и их источники отдельно.</small>}{marked.length>0&&<button type="button" className="simple-go-compare" onClick={goComparison}>К сравнению ({marked.length})</button>}</div>{flat?<>{!unsafeDose&&<ActualInputs result={result} spec={displaySpec??spec} originFor={originFor} afterTable={<>{needsSourceChart(id)&&inlineReference}{analysisBlock}</>}/>}</>:<ActualInputs result={result} spec={displaySpec??spec}/>}<p>Применимость к реальному узлу не подтверждена.</p>{!unsafeDose&&result.mass_equivalent_g!=null&&<p>Эквивалент массы: {fmt(result.mass_equivalent_g)} г</p>}
    
    {!flat&&analysisTools}
    </>:<p>{result.notes.at(-1)}</p>}
   </section>}
   {flat&&transferAsk&&<div className="notice"><p>Заменить текущий инженерный черновик? Сохранённые паспорта, A/B и каталог не изменятся.</p><button type="button" onClick={transfer}>Перенести и заменить черновик</button><button type="button" onClick={()=>setTransferAsk(false)}>Отмена</button></div>}
   {flat&&!unsafeDose&&changeHistory[id]&&result?.status==='arithmetic'&&<div className="notice" data-testid="quick-result-change"><b>Что изменилось</b><p>{changeHistory[id].reason}</p><p>{fmt(changeHistory[id].before)} → {fmt(changeHistory[id].after)} {unit(changeHistory[id].unit)}</p></div>}
   {flat&&!result&&savedResults[id]&&<section ref={staleRef} tabIndex={-1} className="notice quick-stale-focus" data-testid="quick-stale-result" aria-label="Устаревший результат"><b>Устаревший результат · не использовать.</b> {mismatch(id,savedResults[id])||'Требуется пересчёт.'}</section>}
 </>:null;
 const objectFields=<>
<section className="panel quick-primary" data-testid="quick-primary"><QuickNodePicker catalog={catalog} bearing={selectedBearing} housing={selectedHousing} disabled={busy||!spec} onCad={applyCadNode} onKit={applyKitNode} onBearing={applyStandalone} onHousing={applyObject} manual={{bearingName:manualName,housingName:node==='bare'?'':housingName,nodeLabel:nodeLabels[node],bore:dimension('bore_mm'),outer:dimension('outer_mm'),width:separateWidth?axialWidth:dimension('width_mm'),widthKind:shared.family==='tapered'?'T':shared.family==='thrust'?'H':'B'}} onManual={beginManual}/>
 {manualEntryOpen&&<section className="quick-manual-now" data-testid="mechanic-manual-entry"><div className="sectionhead"><h3>Ввод по размерам · без 3D-модели</h3><button type="button" onClick={()=>setManualEntryOpen(false)}>Свернуть</button></div><p>Не заменяйте отсутствующий суффикс похожим исполнением. Возьмите размеры подшипника из каталога точного исполнения, размеры и свободный объём корпуса — только из чертежа или подтверждённого измерения.</p><fieldset disabled={busy} className="simple-fields"><label className="field"><span>Тип объекта</span><select aria-label="Ручной объект узла" value={node} onChange={e=>chooseNode(e.target.value as QuickNodeKind)}>{Object.entries(nodeLabels).map(([k,v])=><option key={k} value={k}>{v}</option>)}</select></label><label className="field"><span>Обозначение и суффикс подшипника</span><input aria-label="Ручное обозначение подшипника" value={manualName} placeholder="Например, 6205-2RS (исполнение не подтверждено)" onChange={e=>{manualBearing();setManualName(e.target.value)}}/></label><label className="field"><span>Тип подшипника</span><select aria-label="Ручной тип подшипника" value={String(shared.family??'')} onChange={e=>changeShared('family',e.target.value||null)}><option value="">Неизвестен</option>{Object.entries(previewFamilies).filter(([k])=>k!=='insert').map(([k,v])=><option key={k} value={k}>{v}</option>)}</select></label><LocaleNumber label="Внутренний диаметр d, мм" min={.000001} value={dimension('bore_mm')} onChange={v=>changeShared('bore_mm',v)}/><LocaleNumber label="Наружный диаметр D, мм" min={.000001} value={dimension('outer_mm')} onChange={v=>changeShared('outer_mm',v)}/><LocaleNumber label="Ширина B по обозначению методики, мм" min={.000001} value={dimension('width_mm')} onChange={v=>changeShared('width_mm',v)}/>{separateWidth&&<LocaleNumber label={shared.family==='tapered'?'Полная ширина T, мм (не B)':'Полная высота H, мм (не B)'} min={.000001} value={axialWidth} onChange={changeAxialWidth}/>}{node!=='bare'&&<label className="field"><span>Корпус · точное обозначение</span><input aria-label="Ручное обозначение корпуса" value={housingName} placeholder="Нет в справочнике" onChange={e=>{manualHousing();setHousingName(e.target.value)}}/></label>}</fieldset><p className="muted">Пример 30205: B и T — разные величины. Для двух формул пополнения SKF используется T = 16,25 мм; для методик, требующих B, вводите B отдельно. Для неизвестного корпуса вместимость не рассчитывается из габаритов или 3D. Источник и канал подачи проверяются отдельно.</p></section>}{flat?<div className="quick-material-summary" data-testid="quick-material-summary"><span>Смазка</span><b>{material?.name??(dimension('density')!=null?'Ручная плотность '+fmt(dimension('density'))+' г/см³':'Не выбрана')}</b><button type="button" className="dev8-material-edit" disabled={busy} onClick={openMaterialEditor}>Выбрать / уточнить</button></div>:materialCard}{(catalogRestore||!selectedBearing&&selectedHousing?.id.startsWith('quick-cad:')||!selectedBearing&&selectedHousing?.id.startsWith('quick-kit:'))&&<div className="notice quick-catalog-manual" data-testid="quick-catalog-manual"><b>Ручной режим узла</b><p>Точная каталожная комплектация не подтверждена. Совпадение размеров не восстанавливает 3D, объёмы STEP или прежний расчёт.</p>{catalogRestore&&<p>Исходный выбор: {catalogRestore.label}</p>}{catalogRestore&&restoreAvailable?<button type="button" data-testid="quick-restore-catalog" disabled={busy||!spec} onClick={restoreCatalogue}>Восстановить каталожную комплектацию</button>:<p>Выберите точную комплектацию заново в каталоге: исходный выбор не сохранён в этом сеансе или его редакция недоступна.</p>}</div>}</section>
 </>;
 const serviceFields=<>
 <section ref={servicePanelRef} tabIndex={-1} className="panel mechanic-service" data-testid="mechanic-service-check"><h2>Условия обслуживания</h2><p className="muted">Подтвердите по OEM точного исполнения. Уплотнение само по себе не означает запрет.</p><div className="simple-fields"><label className="field"><span>Исполнение</span><select aria-label="Исполнение для обслуживания" value={fitConditions.construction} onChange={e=>updateFitConditions({...fitConditions,construction:e.target.value as QuickFit['construction']})}><option value="unknown">Неизвестно</option><option value="open">Открытый</option><option value="sealed">Уплотнённый</option><option value="shielded">Защитные шайбы</option></select></label><label className="field"><span>Обслуживаемость подтверждена OEM</span><select aria-label="Обслуживаемость для обслуживания" value={fitConditions.serviceable} onChange={e=>updateFitConditions({...fitConditions,serviceable:e.target.value as QuickFit['serviceable']})}><option value="unknown">Неизвестно</option><option value="yes">Да, подтверждена</option><option value="no">Нет, обслуживание запрещено</option></select></label><label className="field"><span>Подтверждённый путь подачи</span><select aria-label="Путь подачи для обслуживания" value={normalizeServiceFit(fitConditions,fixedRoute).route} onChange={e=>updateFitConditions({...fitConditions,route:e.target.value as QuickFit['route']})}><option value="unknown">Неизвестен</option>{!fixedRoute&&<option value="side">Сбоку</option>}<option value="ring">{fixedRoute?'Штатная пресс-маслёнка → наружное кольцо':'Через кольцо'}</option>{!fixedRoute&&<option value="other">Другой / OEM</option>}</select></label>{flat&&<div className="dev96-cage">{compactCage&&<div className="field dev96-cage-summary"><span>Сепаратор · необязателен для дозы</span><button type="button" className="dev96-cage-toggle" data-testid="dev96-cage-toggle" aria-expanded={cageEditorOpen} aria-controls="dev96-cage-field" onClick={()=>setCageEditorRevision(cageEditorOpen?null:objectRevision)}>{cageEditorOpen?'Свернуть':cageValue+' · уточнить'}</button></div>}<label id="dev96-cage-field" className="field dev96-cage-field" hidden={compactCage&&!cageEditorOpen}><span>Металлический сепаратор</span><select aria-label="Сепаратор для обслуживания" disabled={busy} value={fitConditions.metalCage} onChange={e=>updateFitConditions({...fitConditions,metalCage:e.target.value as QuickFit['metalCage']})}><option value="unknown">Неизвестно</option><option value="yes">Да</option><option value="no">Нет</option></select></label></div>}</div>{flat&&pane==='method'&&<button type="button" data-testid="method-return-to-picker" className="quick-text-link" onClick={()=>reveal(methodPanelRef.current)}>К результатам подбора</button>}{fitConditions.serviceable!=='yes'&&<p className="notice">{fitConditions.serviceable==='no'?'Обслуживание запрещено: дозу не назначать и в план не передавать.':'Проверьте OEM: обслуживаемость и точку подачи.'}</p>}</section>
 </>;
 const contextFields=<>{objectFields}{serviceFields}</>;
 const formulaAndScope=method&&spec?<><p className="simple-formula" data-testid="simple-formula">{method.formula}</p>
   {spec.scope_info&&<p className="method-scope" data-testid="method-scope" data-object={spec.scope_info.object}><b>{spec.scope_info.label}</b> · {spec.scope_info.description}</p>}
</>:null;
 const taskActions={task,onTask:(next:MechanicTask)=>{setTransferAsk(false);setTask(next);setScopeFilter('');setScopeFilterOpen(false);if(next==='replacement')choosePane('grease');else setPane('calc')},onAll:()=>{if(task!=='replacement')choosePane('method','picker',task)},disabled:busy};
 const taskContext=<MechanicTaskPanel {...taskActions} splitControls={flat} currentMethodId={task===methodGroup(id)?id:undefined} methods={methods} specs={specs} context={fitContext} local={local} onChoose={choose} onGrease={()=>choosePane('grease')} hasNode={!!(selectedBearing||selectedHousing||manualName||housingName)}>{flat?serviceFields:null}</MechanicTaskPanel>;
 return <QuickFlatContext.Provider value={flat}><section className={'simple-calculator'+(flat?' calculator-flat dev8-calculator dev9-calculator dev110-calculator dev13-calculator':'')} data-testid="simple-calculator">
 <section className={'draft-status '+(recovery.state==='error'?'notice':'')} data-testid="quick-draft-autosave" data-state={recovery.state}>
 {onGreaseLab&&<button type="button" className="gl-quick-entry" data-testid="quick-grease-lab" disabled={!connected||busy} onClick={openGreaseLab}>Лаборатория →</button>}
 <b>{recovery.state==='saved'?'Черновик сохранён локально':recovery.state==='saving'?'Сохранение черновика…':recovery.state==='error'?'Автосохранение быстрого черновика остановлено':'Быстрый черновик'}</b>
 {recovery.error&&<><p>{recovery.error}. Расчёт доступен, но ввод может не восстановиться.</p><div className="actions"><button type="button" disabled={!recovery.ready} onClick={recovery.retry}>Повторить сохранение</button><button type="button" disabled={busy} onClick={()=>{if(window.confirm('Заменить текущий быстрый ввод сохранённым черновиком? Паспорта не изменятся.'))void recovery.load(row=>{if(row)restoreQuick(row.draft)}).catch(()=>{})}}>Загрузить сохранённый быстрый черновик</button></div></>}
 </section>


 {!flat&&<>{taskContext}{contextFields}</>}
 {flat&&<nav className="quick-tabs" aria-label="Перейти к разделу на странице" data-testid="quick-tabs">{quickTabs.map(([key,label])=><button type="button" key={key} data-quick-tab={key} aria-pressed={pane===key} onClick={()=>choosePane(key)}>{label}{key==='compare'&&marked.length>0?' ('+marked.length+')':''}</button>)}</nav>}
 {flat&&<MechanicTaskBar {...taskActions}/>}
 {flat&&<div className="dev13-object-strip">{objectFields}</div>}
 <div className="quick-workbench" data-quick-pane="calc" data-dev131-zones={showZoneInputs&&!browsingOther?'true':undefined}>{flat&&<div className="dev8-task-context">{taskContext}</div>}<section ref={calcPanelRef} tabIndex={-1} className="panel simple-method">
  {flat&&<section className="dev7-method-filter" data-testid="dev7-method-filter" data-group={browseTask}><h2>Исходные данные</h2><div className="dev8-method-purpose"><b>{methodGroups[browseTask].name}</b><button type="button" className="dev8-scope-toggle" data-testid="dev8-scope-toggle" aria-expanded={scopeFilterOpen} aria-controls="dev8-scope-options" disabled={busy} onClick={()=>setScopeFilterOpen(v=>!v)}>{scopeFilterOpen?'Скрыть фильтр':scopeFilter?'Объект: '+(taskScopes.find(([k])=>k===scopeFilter)?.[1]??scopeFilter):'Уточнить объект'}</button></div>{showZoneInputs&&!browsingOther&&<button type="submit" form={calculatorFormId} className="primary simple-calculate dev131-zone-calculate" disabled={!connected||busy}>{busy?'Расчёт…':'Рассчитать'}</button>}<div id="dev8-scope-options" className="dev7-scope-buttons" role="group" aria-label="Объект расчёта" hidden={!scopeFilterOpen}><button type="button" data-scope="" aria-pressed={!scopeFilter} disabled={busy} onClick={()=>setScopeFilter('')}>Все объекты задачи</button>{taskScopes.map(([key,label])=><button type="button" key={key} data-scope={key} aria-pressed={scopeFilter===key} disabled={busy} onClick={()=>setScopeFilter(key)}>{label}</button>)}</div></section>}
  {flat&&browsingOther&&browseTask==='fill'&&!scopeFilterOpen&&<div className="dev131-scope-shortcuts" role="group" aria-label="Что заправляем"><button type="button" disabled={busy} aria-pressed={scopeFilter==='bearing'} onClick={()=>setScopeFilter('bearing')}>Подшипник</button><button type="button" disabled={busy} aria-pressed={scopeFilter==='assembly'} onClick={()=>setScopeFilter('assembly')}>Узел целиком</button><button type="button" disabled={busy} aria-pressed={scopeFilter==='machine'} onClick={()=>setScopeFilter('machine')}>Норма OEM</button></div>}
  <div className="simple-selector"><label className="field"><span>Методика для расчёта</span><select aria-label="Методика калькулятора" value={method?.id??''} disabled={!connected||busy||!cards.length} onChange={e=>choose(e.target.value)}>{!cards.length&&<option value="">Загрузка методик…</option>}{flat?<>{browsingOther&&method&&<optgroup label="Текущий расчёт · другая группа / объект"><option value={id}>Выберите методику новой задачи (прежняя сохранена)</option></optgroup>}{(Object.keys(selectorFitLabels) as (keyof typeof selectorFitLabels)[]).map(state=>{const rows=workingMethods.filter(x=>x.fit.state===state);return rows.length?<optgroup key={state} label={selectorFitLabels[state]}>{rows.map(({m})=><option key={m.id} value={m.id} data-fit={state}>{m.name} · {byId.get(m.id)?.scope_info?.label??'Объект не указан'}</option>)}</optgroup>:null})}</>:groups.map(g=><optgroup key={g} label={kind[g]??g}>{cards.filter(m=>m.kind===g).map(m=><option key={m.id} value={m.id}>{m.name}</option>)}</optgroup>)}</select></label></div>
  {flat&&browsingOther&&<p className="notice" data-testid="dev7-browse-notice">Выберите методику новой задачи. Прежний расчёт сохранён. <button type="button" className="quick-text-link" onClick={()=>{setTask(methodGroup(id));setScopeFilter('')}}>Вернуться к текущей методике</button></p>}

  {loadError&&<p className="notice">Калькулятор недоступен: {loadError}</p>}
  {method&&spec&&(!flat||!browsingOther)&&<>{!showZoneInputs&&<>{formulaAndScope}</>}
   {flat&&node!=='bare'&&spec.scope_info?.object==='bearing'&&['initial_mass','initial_volume'].includes(method.kind)&&<div className="notice" data-testid="partial-node-scope"><b>Только подшипник, не весь узел</b><p>Для полной заправки учитывайте полости корпуса и уплотнений без двойного счёта.</p><button type="button" disabled={busy} onClick={()=>selectFillMode(id==='Q-RENEW'?'Q-RENEW-ASSEMBLY':'Q-ASSEMBLY-FILL','zones')}>Рассчитать узел целиком по зонам</button></div>}
   {flat&&isRouteInitialFill(method)&&<p className={unsafeDose?'notice dev131-route-warning':'muted dev131-route-warning'} data-testid="dev131-fill-route" role={unsafeDose?'status':undefined}>{unsafeDose?guardMessage:'Будущий путь пополнения подтверждён: '+(fitConditions.route==='side'?'сбоку · 40% корпуса.':'через кольцо · 20% корпуса.')}</p>}{flat&&generalFill(id)&&<div className="notice" data-testid="fill-mode" data-mode={detailedZones?'zones':'aggregate'}><b>Узел целиком · режим заполнения</b>{!showZoneInputs&&<p>Пусто = неизвестно; ноль = подтверждённое отсутствие полости.</p>}<div className="actions"><button type="button" disabled={busy} aria-pressed={detailedZones} onClick={()=>selectFillMode(id,'zones')}>Раздельные зоны</button><button type="button" disabled={busy} aria-pressed={!detailedZones} onClick={()=>selectFillMode(id,'aggregate')}>Суммарные полости</button></div>{!showZoneInputs&&<small>Смена режима очищает несовместимые поля. Каталожные объёмы — оценка, зоны не делятся автоматически.</small>}</div>}
   {flat&&['L-NSK-GENERAL','L-NSK-WIDE'].includes(id)&&<div className="notice" data-testid="nsk-oil-guard"><b>Базовое масло должно соответствовать модели NSK</b><p>Требуется {id==='L-NSK-GENERAL'?'минеральная':'синтетическая'} основа. Выбрано: {greaseProfile?.base_oil||shared.base_oil||'не задано'}.</p>{greaseProfile?.base_oil?.trim()?<button type="button" onClick={()=>choosePane('grease')}>Проверить выбранную смазку</button>:<label className="field"><span>Подтверждённое базовое масло по TDS</span><select aria-label="Базовое масло для NSK" value={String(shared.base_oil??'')} onChange={e=>changeShared('base_oil',e.target.value||null)}><option value="">Не задано</option><option>Минеральное</option><option>Синтетическое</option></select></label>}</div>}
   {flat&&needsSourceChart(id)&&<button type="button" className="quick-text-link" data-testid="open-method-source" onClick={()=>reveal(inlineSourceRef.current)}>К оригинальным графикам и таблицам →</button>}
   {flat?<>{!showZoneInputs&&(bearingVolumeKey&&!separateWidth||housingVolumeKey)&&<button type="button" className="quick-text-link" onClick={()=>choosePane('node')}>Определить свободный объём ↓</button>}</>:volumeTools}
   {oemInitialTable&&exactCad&&<section className="dev131-oem-table" data-testid="dev131-oem-table"><h3>SKF · первоначальная заправка узла</h3><p>{exactCad.housing} · {exactCad.bearing} · вал Ø{exactCad.shaft_mm} мм · {exactCad.adapter??'без втулки'} · {exactCad.seal}</p><table><thead><tr><th>Будущий путь пополнения</th><th>Корпус</th><th>Весь узел</th></tr></thead><tbody><tr data-route-fit={fitConditions.route==='ring'}><td>Через кольцо</td><td>20%</td><td>{oemInitialTable.mass20} г</td></tr><tr data-route-fit={fitConditions.route==='side'}><td>Сбоку</td><td>40%</td><td>{oemInitialTable.mass40} г</td></tr></tbody></table><p>Только для точной открытой комплектации со стандартным уплотнением. Массы включают подшипник и стандартные уплотнения; это не объёмы полостей. Перед вводом подтвердите условия OEM.</p><a href={oemInitialTable.source} target="_blank" rel="noopener noreferrer">SKF 13186/1 EN · стр. 78, табл. 11 ↗</a></section>}
   {exactKoyo205&&id==='Q-OEM-RELUBE'&&<section className="gl-source" data-testid="dev12-koyo-dose"><b>JTEKT/Koyo UC205 · пополнение через штатную маслёнку</b><p>0,8 г по таблице 14.5 для стандартной вставки, стандартной смазки ρ = 0,9 г/см³. На малой скорости, при трёхкромочном уплотнении или другой плотности применяются условия каталога. Не использовать как заводскую начальную заправку.</p><a href={KOYO_205_SOURCE} target="_blank" rel="noopener noreferrer">Koyo · стр. 71, таблица 14.5 ↗</a><p><button type="button" disabled={busy||!!guardReason(id)||shared.density!==0.9||!greaseProfile?.name.trim()||fitConditions.construction!=='sealed'} onClick={()=>{changeLocal('value',0.8);setOrigins(old=>({...old,[id]:{...old[id],value:KOYO_205_ORIGIN}}))}}>Подтверждаю стандартные условия таблицы · взять 0,8 г</button></p><small>Для подстановки подтвердите обслуживание, штатный канал и точную смазку плотностью 0,9. Для иных условий введите проверенное значение OEM вручную.</small></section>}
   {Object.values(origins[id]??{}).length>0&&<details className="reference-applied" data-testid="reference-applied"><summary>Источник подставленных значений</summary>{[...new Set(Object.values(origins[id]??{}))].map(v=><p key={v}>{v}</p>)}</details>}
   {handoff}
   {nkeHelp}
   {skfAxial(id)&&<p className="notice" data-testid="skf-axial-width">Источник SKF B.4: для {shared.family==='tapered'?'конического подшипника берётся полная осевая ширина T':'упорного подшипника берётся полная осевая высота H'}. Ширина B отдельная и в этот расчёт не переносится. Это размер подшипника, не корпуса.</p>}
   {!flat&&<MechanicMissingFields id={id} spec={displaySpec??spec} shared={methodShared(id)} params={params}/>}
   <form id={calculatorFormId} onSubmit={e=>{e.preventDefault();void calculate()}}><fieldset disabled={busy} className="simple-fields">
    {!showZoneInputs&&mainFields.map(sharedField)}
    {!showZoneInputs&&shownLocal.map(f=>localField(f))}
    {showZoneInputs&&<div className="dev13-zone-inputs" data-testid="dev13-zone-inputs"><h3>Свободные полости узла</h3><div className="quick-evidence-wrap"><table className="dev13-zone-input-table"><thead><tr><th scope="col">Полость</th><th scope="col">Объём, см³</th><th scope="col">Заполнение, %</th></tr></thead><tbody>{zoneLabels.map(([key,label])=><tr key={key}><th scope="row">{label}</th><td>{localField(shownLocal.find(f=>f.key===key+'_volume')!,true)}</td><td>{localField(shownLocal.find(f=>f.key===key+'_fraction')!,true)}</td></tr>)}</tbody></table></div><small className="muted">Ввод пользователя. Объём ≥ 0, заполнение 0–100%; пусто = неизвестно, 0 = отсутствует.</small></div>}
    {showZoneInputs&&mainFields.map(sharedField)}
    {showZoneInputs&&shownLocal.filter(f=>!zoneFieldKeys.has(f.key)).map(f=>localField(f))}
   </fieldset>
   {primaryPlan&&<>{!flat&&<PlanningProgress spec={spec} params={params}/>}<h3>Дополнительные показатели</h3><p className="muted">Заполняйте по наличию данных. Для полного расчёта нужны все поля; отдельные результаты доступны и при пропусках.</p><fieldset disabled={busy} className="simple-fields">{spec.local.filter(f=>!primaryPlan.includes(f.key)).map(f=>localField(f))}</fieldset></>}
   {selectedNKE&&<p className="simple-coefficients" data-testid="simple-nke-coefficients">Таблица 9.5: a = {fmt(selectedNKE[0])}; b = {fmt(selectedNKE[1])}</p>}
   {optionalFields.length>0&&<QuickSection className="simple-optional" title={<>Дополнительно: пересчёт объёма в массу</>}><fieldset disabled={busy} className="simple-fields">{optionalFields.map(sharedField)}</fieldset></QuickSection>}
   {!showZoneInputs&&<button type="submit" className="primary simple-calculate" disabled={!connected||busy||(flat&&browsingOther)}>{busy?'Расчёт…':'Рассчитать'}</button>}
   </form>
   {showZoneInputs&&<>{formulaAndScope}<p className="muted dev131-zone-note">Смена режима очищает несовместимые поля. Каталожные объёмы — только оценка; левую и правую полости не делим автоматически.</p>{(bearingVolumeKey&&!separateWidth||housingVolumeKey)&&<button type="button" className="quick-text-link" onClick={()=>choosePane('node')}>Определить свободный объём ↓</button>}</>}
   {flat&&<MechanicMissingFields id={id} spec={displaySpec??spec} shared={methodShared(id)} params={params} onFocusField={focusMissingField} navigationDisabled={busy}/>}
   {error&&<p className="notice" data-testid="simple-error">{error}</p>}
   {!flat&&resultPanel}
   {!flat&&methodGuide}
  </>}

  {!flat&&<p className="simple-caution">Калькулятор вычисляет арифметику методики. Для производственной нормы нужны проверка условий и полный паспорт.</p>}
 </section>
 {!flat&&nodeSettings}
 {flat&&<section className="panel quick-visual" data-testid="dev8-evidence">
 <h2 className="dev8-heading">{task==='replacement'?'Последний расчёт (не A/B)':'Результаты'}</h2>{browsingOther?<p className="dev8-empty-result" data-testid="dev131-await-method">Выберите методику новой задачи. Прежние исходные данные и расчёт сохранены.</p>:<>{!result&&<div className={companion?'dev9-result-head dev9-result-paired':'dev9-result-head'}><div className="dev9-active-outcome">{pairedPurpose&&<h3>{activePurpose==='relube'?'Количество пополнения':'Периодичность'}</h3>}<p className="dev8-empty-result">{unsafeDose?blockedLabel(id)+'.':primaryPlan?(savedResults[id]?'Полный расчёт: нужен пересчёт.':'Полный расчёт ещё не выполнен.'):savedResults[id]?'Нужен пересчёт.':'Не рассчитано.'}</p></div>{companion}</div>}{primaryPlan&&spec&&<PlanningProgress spec={spec} params={params}/>}{resultPanel}
 {!inlineCalculatedEvidence&&<>{needsSourceChart(id)&&inlineReference}{analysisBlock}</>}
 {!needsSourceChart(id)&&inlineReference}</>}</section>}<section className={flat?'panel dev77-geometry-column':'panel quick-visual'} data-testid={flat?'dev77-geometry-column':undefined}><QuickScene active={active} compact={flat} stepCavity={flat&&stepApplied} values={previewValues} node={node} method={method} result={unsafeDose||browsingOther?undefined:result} dgbbModel={dgbbModel} cadContext={cadContext} density={dimension('density')} densityEditable={!fields.some(f=>f.key==='density')&&!busy} onDensity={v=>changeShared('density',v)}/>{flat&&<BearingCapacityCard selected={selectedBearing} references={catalog?.reference_library?.records??[]} fit={fitConditions} geometry={{bore_mm:dimension('bore_mm'),outer_mm:dimension('outer_mm'),width_mm:separateWidth?null:dimension('width_mm')}} disabled={!connected||busy} onApply={bearingVolumeKey&&!separateWidth?(v,source)=>applyVolume(bearingVolumeKey,v,source):undefined}/>}
 {flat&&node!=='bare'&&<HousingCapacityCard key={id+':'+objectRevision+':'+(exactCad?.key??'')+':'+fitConditions.construction} choice={exactCad} context={cadContext} disabled={!connected||busy} applied={!!housingVolumeKey&&!!origins[id]?.[housingVolumeKey]?.startsWith('Корпус: '+SKF_HOUSING_ORIGIN)} onApply={housingVolumeKey?(v,source)=>{changeLocal(housingVolumeKey,v);setOrigins(old=>({...old,[id]:{...old[id],[housingVolumeKey]:'Корпус: '+source}}))}:undefined} onInvalidate={()=>{if(housingVolumeKey&&origins[id]?.[housingVolumeKey]?.startsWith('Корпус: '+SKF_HOUSING_ORIGIN))changeLocal(housingVolumeKey,null)}}/>}
 </section></div>
 {flat&&<>
 <div ref={nodePanelRef} tabIndex={-1} className="quick-pane quick-node-pane" data-quick-pane="node" hidden={pane!=='node'}>{nodeSettings}<CavityReportCard key={objectRevision+':'+bindingKey(cavityBinding)} binding={cavityBinding} targets={cavityTargets} disabled={!connected||busy} applied={stepApplied} onApply={applyCavityValues} onRemove={clearStepValues}/>{(bearingVolumeKey&&!separateWidth||housingVolumeKey)&&<section className="panel"><h3>Свободные полости для выбранной методики</h3>{volumeTools}</section>}</div>
 <div ref={greasePanelRef} tabIndex={-1} className="quick-pane" data-quick-pane="grease" hidden={pane!=='grease'}><div className="dev8-ab" hidden={task!=='replacement'}><MechanicGreaseAB catalog={catalog} current={material} temperature={dimension('temperature_c')} rpm={dimension('rpm')} node={[selectedHousing?.designation??housingName,selectedBearing?.designation??manualName].filter(Boolean).join(' · ')} disabled={busy||!connected} onChooseA={openMaterialEditor}/></div><section ref={materialEditorRef} tabIndex={-1} className="panel dev93-material-editor" data-testid="dev93-material-editor" hidden={task==='replacement'&&!materialEditorOpen}>{task==='replacement'&&<button type="button" className="quick-text-link" data-testid="dev93-return-ab" onClick={()=>choosePane('grease')}>↑ К сравнению A/B</button>}{materialCard}</section></div>
 <div className="quick-pane quick-method-pane" data-quick-pane="method" hidden={pane!=='method'}><section ref={methodPanelRef} tabIndex={-1} className="panel quick-method-discovery" data-testid="quick-method-discovery">{methodSearch}</section><section className="panel quick-method-reference" data-testid="quick-method-reference">{sourceLibraryOpened&&<section ref={sourcePanelRef} tabIndex={-1} className="quick-source-inventory" data-testid="quick-source-inventory"><SourceLibrary active={active&&pane==='method'}/></section>}</section></div>

 </>}
 {flat?<div ref={comparePanelRef} tabIndex={-1} className="quick-pane" data-quick-pane="compare" hidden={pane!=='compare'&&!marked.length}>{comparison||<section className="panel"><h3>Сравнение методик</h3><p>Рассчитайте нужные методики и отметьте результаты кнопкой «В сравнение».</p></section>}</div>:comparison}
 {onTransfer&&onLab&&<section className="panel simple-advanced"><div><b>Подробный расчёт и 3D</b><p className="muted">Перенесите введённые значения в паспорт или откройте отдельную 3D-лабораторию. Существующие черновики — в разделе «Проекты».</p></div><div className="actions"><button type="button" disabled={busy||!method||unsafeDose||(flat&&browsingOther)} title={unsafeDose?guardMessage:undefined} onClick={()=>hasDraft?setTransferAsk(true):transfer()}>Перенести введённые данные</button><button type="button" disabled={busy} onClick={onLab}>3D-лаборатория</button></div>
 {transferAsk&&<div className="notice"><p>Заменить текущий рабочий черновик введёнными данными? Сохранённые паспорта и каталог не изменятся.</p><button type="button" onClick={transfer}>Перенести и заменить черновик</button> <button type="button" onClick={()=>setTransferAsk(false)}>Отмена</button></div>}
 </section>}
 </section></QuickFlatContext.Provider>
}
