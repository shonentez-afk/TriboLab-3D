import {useEffect,useRef,useState} from 'react';
import {rpc} from './api';
import {SimpleCalculator} from './simple_calculator';
import type {Catalog,Method,SaveQuickReference,CatalogRevision} from './types';

// User entry point: only the accepted quick calculator. Do not initialize
// or modify the old engineering workspace, reports, archives or A/B drafts.
export function CalculatorApp(){
 const [methods,setMethods]=useState<Method[]>([]),[catalog,setCatalog]=useState<Catalog|null>(null);
 const [connected,setConnected]=useState(false),[busy,setBusy]=useState(false),[message,setMessage]=useState('Соединение с ядром…');
 const lock=useRef(false);
 useEffect(()=>{
  let live=true;
  void (async()=>{try{
   const h=await rpc<{transport:string}>('desktop.hello');
   const [m,c]=await Promise.all([rpc<Method[]>('method.list'),rpc<Catalog>('catalog.list')]);
   if(!live)return;setMethods(m);setCatalog(c);setConnected(true);setMessage(h.transport==='stdio'?'Локальное ядро подключено · stdio':'Диагностический режим · HTTP');
  }catch(e){if(live)setMessage('Ядро недоступно: '+String(e));}})();
  return()=>{live=false};
 },[]);
 const saveQuickReference:SaveQuickReference=async(kind,data)=>{
  if(lock.current)throw Error('Другая операция уже выполняется');
  lock.current=true;setBusy(true);
  try{
   const row=await rpc<CatalogRevision>('catalog.save',{kind,data});
   setCatalog(old=>old?{...old,revisions:[row,...old.revisions.filter(r=>r.id!==row.id)]}:old);
   return row;
  }finally{lock.current=false;setBusy(false)}
 };
 return <div className="shell calculator-only" data-testid="calculator-only"><main>
  <header><div><div className="eyebrow">TRIBOLAB 3D</div><h1>Калькулятор смазки</h1></div><span className={'connection '+(connected?'online':'')}>{connected?'● Ядро подключено':'○ Нет связи'}</span></header>
  <div role="status" className={connected?'calculator-connection':'banner'}>{message}</div>
  <fieldset disabled={busy} className="workspace"><SimpleCalculator methods={methods} catalog={catalog} onSaveReference={saveQuickReference} active connected={connected} flat/></fieldset>
 </main></div>
}
