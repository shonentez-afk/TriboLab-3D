import {useEffect,useRef,useState} from 'react';
import {rpc,quickStartupRead} from './api';
import {LocalTransportError,writeRecovery} from './draft_recovery_write';
import type {CalcInput} from './types';
import {operations} from './workspace_ux';

export type DraftPayload={version:1;name:string;operation:string;input:CalcInput;comparison_ids?:string[]};
export type DraftPackage<T=DraftPayload>={schema:T extends DraftPayload?'tribolab-draft/1':'tribolab-quick-draft/1';draft:T;sha256:string};
export type DraftEntry<T=DraftPayload>=DraftPackage<T>&{id:string;updated:string};
export type DraftSummary={id:string;name:string;operation:string;updated:string;sha256:string};
type Pending<T>={key:string;draft:T};
type RecoveryState='loading'|'idle'|'saving'|'saved'|'error';

// A recovery file is deliberately not a passport. JSON null represents an
// incomplete numeric field, never an inferred zero. Keep a separate copy.
export function makeDraft(input:CalcInput,name:string,operation:string,comparisonIds:string[]=[]):DraftPayload{
  const copy=JSON.parse(JSON.stringify(input)) as CalcInput;
  copy.same_grease=null;copy.grease_compatible=null;
  copy.methods=copy.methods.map(s=>({...s,conditions_confirmed:false}));
  return {version:1,name,operation,input:copy,...(comparisonIds.length?{comparison_ids:[...comparisonIds]}:{})};
}
export function useDraftRecovery<T extends object=DraftPayload>(candidate:T|null,connected:boolean,namespace='draft'){
  const [ready,setReady]=useState(false),[state,setState]=useState<RecoveryState>('loading'),[error,setError]=useState(''),[current,setCurrent]=useState<T|null>(null),[entry,setEntry]=useState<DraftEntry<T>|null>(null);
  const base=useRef<string|null>(null),ack=useRef<string|null>(null),pending=useRef<Pending<T>|null>(null),uncertain=useRef<Pending<T>|null>(null),writing=useRef(false),paused=useRef(true);
  async function load(apply?:(row:DraftEntry<T>|null)=>void){
    if(writing.current)throw Error('Дождитесь завершения записи черновика');
    paused.current=true;setReady(false);setState('loading');setError('');
    try{
      const data=await (namespace==='quick.draft'?quickStartupRead<{entry:DraftEntry<T>|null}>('quick.draft.recovery.get'):rpc<{entry:DraftEntry<T>|null}>(namespace+'.recovery.get'));
      const row=data.entry;
      base.current=row?.sha256??null;ack.current=row?JSON.stringify(row.draft):null;pending.current=null;uncertain.current=null;
      // Hydrate the editable form before enabling the write effect, including
      // explicit reload after a CAS conflict. Never send the pre-load draft.
      setEntry(row);setCurrent(row?.draft??null);apply?.(row);paused.current=false;setReady(true);setState(row?'saved':'idle');
      return row;
    }catch(e){setError(String(e instanceof Error?e.message:e));setState('error');throw e;}
  }
  async function drain(){
    if(writing.current||paused.current)return;
    writing.current=true;let attempted:Pending<T>|null=null;
    try{
      while(uncertain.current||pending.current){
        const recovering=uncertain.current!==null;
        attempted=uncertain.current??pending.current;
        if(!attempted)break;
        if(!recovering)pending.current=null;
        if(attempted.key===ack.current){uncertain.current=null;continue;}
        setState('saving');
        const row=await writeRecovery(rpc,{expected_sha256:base.current,draft:attempted.draft},recovering,namespace);
        base.current=row.sha256;ack.current=attempted.key;uncertain.current=null;setEntry(row);
      }
      setError('');setState('saved');
    }catch(e){
      // Remember the exact ambiguous write before later edits. Manual retry
      // reconciles this original request first; never skip to a newer CAS.
      if(e instanceof LocalTransportError&&attempted)uncertain.current=attempted;
      else{uncertain.current=null;if(!pending.current&&attempted)pending.current=attempted;}
      paused.current=true;setError(String(e instanceof Error?e.message:e));setState('error');
    }finally{writing.current=false;}
  }
  // Serialize writes and coalesce the latest state. An earlier response never
  // overwrites a newer edit in React. CAS detects a second app instance.
  // Keep the last editable draft while an immutable passport is being viewed.
  useEffect(()=>{
    if(!connected||!candidate)return;
    setCurrent(candidate);
    if(!ready)return;
    const key=JSON.stringify(candidate);
    if(!writing.current&&!uncertain.current&&key===ack.current){pending.current=null;if(!paused.current)setState('saved');return;}
    pending.current={key,draft:candidate};
    if(!paused.current){setState('saving');void drain();}
  },[candidate,connected,ready]);
  function retry(){if(!ready||writing.current)return;paused.current=false;void drain();}
  // A render immediately after a new edit may precede the effect; do not
  // display an old successful write as acknowledgment of the latest input.
  const displayed:RecoveryState=ready&&!paused.current&&candidate&&JSON.stringify(candidate)!==ack.current?'saving':state;
  return {ready,state:displayed,error,current,entry,load,retry};
}
export function DraftStatus({recovery,onReload}:{recovery:ReturnType<typeof useDraftRecovery<DraftPayload>>;onReload:()=>void}){
  const labels:Record<RecoveryState,string>={loading:'Проверяется локальное восстановление…',idle:'Сохранённого черновика нет',saving:'Черновик записывается — дождитесь подтверждения',saved:'Черновик сохранён локально',error:'Автосохранение остановлено'};
  return <section className={'draft-status '+(recovery.state==='error'?'notice':'')} data-testid="draft-autosave" data-state={recovery.state}>
    <b>{labels[recovery.state]}</b>{recovery.entry&&<small> · {recovery.entry.updated.replace('T',' ').slice(0,19)} UTC · SHA-256 {recovery.entry.sha256.slice(0,12)}…</small>}
    {recovery.error&&<><p>{recovery.error}. Не закрывайте приложение до сохранения копии.</p><div className="actions"><button type="button" disabled={!recovery.ready} onClick={recovery.retry}>Повторить автосохранение</button><button type="button" onClick={onReload}>Загрузить сохранённое восстановление</button></div></>}
  </section>;
}
export function DraftProjects({name,onName,entries,snapshotView,replaceAllowed,canSave,onCheckpoint,onLoad,onExport,onExportSaved,onImport,onRefresh}:{name:string;onName:(s:string)=>void;entries:DraftSummary[];snapshotView:boolean;replaceAllowed:boolean;canSave:boolean;onCheckpoint:()=>void;onLoad:(id:string)=>void;onExport:()=>void;onExportSaved:(id:string)=>void;onImport:(file:File)=>void;onRefresh:()=>void}){
 return <section className="panel" data-testid="draft-projects"><h2>Рабочие черновики</h2><p className="muted">Автовосстановление хранит текущие исходные данные, выбор операции и галочки сравнения. После восстановления сравнение ожидает нового расчёта; старые паспорта открываются отдельно. Контрольная копия — отдельная неизменяемая версия черновика, без результата расчёта. При восстановлении подтверждения методик и совместимости снимаются.</p><label className="field"><span>Название рабочего черновика</span><input aria-label="Название рабочего черновика" maxLength={200} disabled={snapshotView} value={name} onChange={e=>onName(e.target.value)}/></label>
 <div className="actions"><button type="button" disabled={!canSave||snapshotView||!name.trim()} onClick={onCheckpoint}>Сохранить контрольную копию</button><button type="button" disabled={!canSave||snapshotView} onClick={onExport}>Экспорт черновика JSON</button><label className="filebutton">Импорт черновика JSON<input aria-label="Импорт черновика JSON" type="file" accept=".json,application/json" disabled={!replaceAllowed} onChange={e=>{const f=e.target.files?.[0];e.target.value='';if(f)onImport(f)}}/></label><button type="button" onClick={onRefresh}>Обновить список черновиков</button></div>
 <p className="muted">До 100 сохранённых контрольных копий, 256 КиБ на файл. Новая копия не перезаписывает прежнюю. Паспорта, A/B, стенд и исследования сохраняются отдельно существующими командами. Резервная копия архивов v1 не содержит черновики; экспортируйте нужные черновики отдельно.</p>
 <h3>Контрольные копии · {entries.length}</h3>{!entries.length?<p className="note">Нет сохранённых контрольных копий.</p>:<div className="draft-list">{entries.map(row=><div key={row.id} className="archive draft-checkpoint" data-testid="draft-checkpoint" data-draft-id={row.id}><div><b>{row.name}</b><small>{operations[row.operation]?.name??'Все операции'} · {row.updated} · {row.sha256.slice(0,16)}</small></div><div className="actions"><button type="button" disabled={!replaceAllowed} onClick={()=>onLoad(row.id)}>Открыть черновик</button><button type="button" onClick={()=>onExportSaved(row.id)}>Экспорт копии JSON</button></div></div>)}</div>}
 </section>
}
