// Recover only an ambiguous local HTTP transport failure. Never advance the
// CAS base to a different writer, retry arbitrary POST operations, or grant
// a success acknowledgment without the actual saved entry.
import type {DraftEntry,DraftPackage,DraftPayload} from './draft_workspace';
export class LocalTransportError extends Error{
 constructor(){super('Прервана связь с локальным ядром');this.name='LocalTransportError'}
}
type Call=<T>(method:string,params?:object)=>Promise<T>;
type Write={expected_sha256:string|null;draft:DraftPayload};
const CONFLICT='Черновик изменён другим экземпляром. Сначала сохраните отдельную копию и загрузите восстановление.';
export async function writeRecovery(call:Call,request:Write,reconcileFirst=false):Promise<DraftEntry>{
 if(!reconcileFirst){
  try{return await call<DraftEntry>('draft.recovery.put',request)}
  catch(e){if(!(e instanceof LocalTransportError))throw e}
 }
 const target=await call<DraftPackage>('draft.pack',request.draft);
 const read=async()=> (await call<{entry:DraftEntry|null}>('draft.recovery.get')).entry;
 const observed=await read();
 // The response may have been lost after the transaction was committed.
 if(observed?.sha256===target.sha256)return observed;
 if((observed?.sha256??null)!==request.expected_sha256)throw Error(CONFLICT);
 // At most one replay, with the ORIGINAL CAS value. Never overwrite another
 // writer. A delayed original commit may race this replay; read back rather
 // than treating a rejected second write as permission to use a newer base.
 try{return await call<DraftEntry>('draft.recovery.put',request)}
 catch(e){
  const final=await read();
  if(final?.sha256===target.sha256)return final;
  if((final?.sha256??null)!==request.expected_sha256)throw Error(CONFLICT);
  throw e;
 }
}
