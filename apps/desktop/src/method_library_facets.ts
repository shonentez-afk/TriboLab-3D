import type {Method} from './types';
import {matchesOperation} from './calc_workspace';
import {operations} from './workspace_ux';

// Navigation metadata audited against the 100 dev5 registry cards, their names
// and recorded locators. A family is a search facet, NOT authorship, OEM
// approval, redistribution clearance or evidence of applicability.
// Explicit IDs handle multi-source and legacy cards without guessing from URLs.
export const sourceFamilies=[
  {id:'skf',label:'SKF',ids:'L-SKF-GPF L-SKF-GPF-L1 PLAN-SKF-RENEW Q-AUTO-OEM Q-HOUSING-RING Q-HOUSING-SIDE Q-SKF-CONTINUOUS Q-SKF-PRECISION-MANUAL Q-SKF-RING Q-SKF-SEALED-SRB Q-SKF-SIDE Q-SKF-VOL Q-SNL-LOW Q-T-PRECISION T-DUTY T-DUTY-4 T-SKF T-SKF-CHECKED T-SKF-PRECISION-MANUAL'},
  {id:'fag',label:'Schaeffler / FAG',ids:'Q-AUTO-OEM Q-FAG Q-FAG-CONTINUOUS Q-FAG-LIMITED Q-FAG-STANDSTILL Q-GL1 Q-PURGE Q-SCHAEFFLER-HOT-FEED Q-SNV-FILL T-FAG-LEGACY T-SCHAEFFLER T-SCHAEFFLER-LIFE'},
  {id:'nsk',label:'NSK',ids:'L-NSK-GENERAL L-NSK-WIDE Q-NSK-INIT Q-NSK-SAF T-NSK T-NSK-SELF-LUBE'},
  {id:'nke',label:'NKE',ids:'Q-NKE-M Q-NKE-W Q-NKE-Y T-NKE-INITIAL T-NKE-LIFE'},
  {id:'ntn',label:'NTN',ids:'Q-NTN-INIT Q-NTN-VOL Q-SNCD-FILL T-NTN T-NTN-MANUAL'},
  {id:'snr',label:'SNR / NTN-SNR',ids:'PLAN-SNR-PAIR Q-SNCD-FILL Q-SNR Q-SNR-FILL Q-SNR-HOUSING-FILL Q-SNR-INIT Q-SNR-INIT-VOLUME T-SNR'},
  {id:'nachi',label:'NACHI',ids:'L-NACHI Q-NACHI-FILL Q-NACHI-INIT Q-NACHI-INIT-CONVERT Q-NACHI-RELUB T-NACHI'},
  {id:'jtekt',label:'JTEKT / Koyo',ids:'L-JTEKT Q-JTEKT-FILL Q-JTEKT-FILL-LOW Q-KOYO-INSERT-FACTORY T-JTEKT T-JTEKT-MANUAL T-KOYO-INSERT'},
  {id:'kluber',label:'Klüber / GfT',ids:'Q-KLUBER Q-KLUBER-CONTINUOUS Q-KLUBER-PURGE-VOLUME Q-KLUBER-STANDSTILL Q-PURGE T-GFT-INTERVAL T-GFT-KLUBER T-KLUBER-F10Q T-KLUBER-F10Q-INTERVAL'},
  {id:'stle',label:'STLE',ids:'Q-SKF-VOL Q-STLE-M Q-STLE-W Q-STLE-Y T-STLE T-STLE-CATEGORIES'},
  {id:'abb',label:'ABB',ids:'Q-ABB-DAILY Q-AUTO-OEM'},
  {id:'timken',label:'Timken',ids:'Q-TIMKEN-RESULT'},
  {id:'oem',label:'OEM — точное руководство вручную',ids:'OEM Q-AUTO-OEM Q-OEM-INITIAL Q-OEM-RELUBE Q-OEM-SEAL T-OEM-RELUBE'},
  {id:'engineering',label:'Инженерные модели / исследования',ids:'CONTACT L-FATIGUE-BASE OIL-GEAR-JOURNAL-SEAL PLAN-AUTO PLAN-EQUIVALENT-LOAD PLAN-FEED-DAILY PLAN-STROKE PLAN-VOLUME-RATE PLAN-WORK Q-ASSEMBLY-FILL Q-FILL Q-RENEW Q-RENEW-ASSEMBLY Q-SEAL-FILL T-DUTY'},
].map(({id,label,ids})=>({id,label,ids:new Set(ids.split(' '))}));
export function methodFamilies(m:Method):string[]{
  const groups=sourceFamilies.filter(g=>g.ids.has(m.id)).map(g=>g.id);
  return groups.length?groups:['other'];
}
export function familyName(id:string):string{return sourceFamilies.find(g=>g.id===id)?.label??'Не классифицировано'}
export const evidenceLabels:Record<string,string>={none:'Отдельная запись не добавлена',text_only:'Текст оригинала',page_reviewed:'Страница оригинала',conflict_blocked:'Конфликт / блокировка'};
export function evidenceLevel(m:Method):string{return m.source_evidence?.level||'none'}
export const reviewLabels:Record<string,string>={methodology_draft:'Черновик методички',manual_source:'Ручное считывание',analytical:'Аналитика',text_reviewed:'Текст источника сверен',page_reviewed:'Страница источника сверена',blocked_source:'Нет проверенного источника'};
export function methodOperations(m:Method):string[]{return Object.keys(operations).filter(id=>matchesOperation(m,id))}
export type LibraryFilter={query:string;family:string;operation:string;review:string;evidence:string;kind:string;section:string};
export const emptyLibraryFilter:LibraryFilter={query:'',family:'',operation:'',review:'',evidence:'',kind:'',section:''};
const search=(s:string)=>s.normalize('NFKD').toLocaleLowerCase('ru-RU').replace(/\p{M}/gu,'').replace(/[‐‑‒–—−]/g,'-');
export function filterLibrary(methods:Method[],f:LibraryFilter):Method[]{
  const tokens=search(f.query).trim().split(/\s+/u).filter(Boolean);
  return methods.filter(m=>{
    if(f.family&&!methodFamilies(m).includes(f.family))return false;
    if(f.operation&&!matchesOperation(m,f.operation))return false;
    if(f.review&&m.review!==f.review)return false;
    if(f.evidence&&evidenceLevel(m)!==f.evidence)return false;
    if(f.kind&&m.kind!==f.kind)return false;
    if(f.section&&!(m.handbook_sections??[]).some(n=>String(n)===f.section))return false;
    const hay=search([m.id,m.name,m.formula,m.source_location,m.source_url,m.notes,m.basis,m.unit,
      ...methodFamilies(m).map(familyName),...m.fields.map(x=>x.label),...(m.handbook_sections??[]).map(n=>'§ '+n),
      m.source_evidence?.edition,m.source_evidence?.locator,m.source_evidence?.url].filter(Boolean).join(' '));
    return tokens.every(t=>hay.includes(t));
  }).sort((a,b)=>a.id<b.id?-1:a.id>b.id?1:0);
}
