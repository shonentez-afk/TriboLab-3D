import {QuickSection} from './quick_sections';
import {useEffect,useState} from 'react';
import type {Bearing,Assembly,SaveQuickReference} from './types';
import {bearingReference} from './node_context';
export function QuickSaveReference({bearing,assembly,onSave,disabled}:{bearing:Bearing|null;assembly:Assembly|null;onSave:SaveQuickReference;disabled:boolean}){
 const [reference,setReference]=useState(''),[saving,setSaving]=useState(false),[message,setMessage]=useState(''),[error,setError]=useState('');
 const validBearing=bearing&&bearingReference(bearing),validAssembly=assembly&&assembly.designation.trim()&&assembly.family!=='bare'&&assembly.family!=='unknown';
 const contextKey=JSON.stringify([bearing?.designation,bearing?.family,bearing?.bore_mm,bearing?.outer_mm,bearing?.width_mm,bearing?.width_kind,assembly?.designation,assembly?.family]);
 useEffect(()=>{setReference('');setMessage('');setError('')},[contextKey]);
 async function save(kind:'bearing'|'assembly'){
  const v=kind==='bearing'&&validBearing?bearing:kind==='assembly'&&validAssembly?assembly:null;
  if(!v||!reference.trim()||saving||disabled)return;
  setSaving(true);setError('');setMessage('');
  try{const r=await onSave(kind,{...v,reference:reference.trim()});setMessage('Ревизия сохранена: '+(r.data as Bearing|Assembly).designation+'. Доступна в поиске моего справочника.');}
  catch(e){setError(String(e instanceof Error?e.message:e)+' Перед повтором проверьте каталог.')}finally{setSaving(false)}
 }
 return <QuickSection className="reference-help" data-testid="quick-save-reference" title={<>Сохранить подшипник / узел в мой справочник</>}><p className="muted">Создаётся новая ревизия. Для подшипника нужны название, тип и полные размеры. Для узла сохраняются обозначение, типовая конструкция и, если задана, связь с выбранным подшипником. Это не подтверждение совместимости. Полости и реальные точки подачи пока редактируются в подробной карточке узла.</p>
 <fieldset disabled={disabled||saving} className="quick-object-fields"><label className="field"><span>Источник / собственные измерения / допущение</span><input aria-label="Источник собственной карточки" maxLength={1000} value={reference} onChange={e=>{setReference(e.target.value);setMessage('');setError('')}}/></label>
 <div className="actions"><button type="button" disabled={!validBearing||!reference.trim()} onClick={()=>void save('bearing')}>Сохранить подшипник</button><button type="button" disabled={!validAssembly||!reference.trim()} onClick={()=>void save('assembly')}>Сохранить узел</button></div><small>{validBearing?'Подшипник: '+bearing!.designation:'Для подшипника заполните название, тип и размеры в ручном вводе.'}{validAssembly?' · Узел: '+assembly!.designation:''}</small></fieldset>
 {message&&<p role="status">{message}</p>}{error&&<p className="notice" role="alert">{error}</p>}</QuickSection>
}
