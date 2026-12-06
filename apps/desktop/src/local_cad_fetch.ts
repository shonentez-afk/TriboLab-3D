// Retry only a temporary transport failure, never an HTTP error, invalid
// length, hash, parser result or cancelled selection. No network fallback.
export async function fetchLocalCad(url:string,signal:AbortSignal,fetcher:typeof fetch=fetch):Promise<Response>{
 for(let attempt=0;;attempt++){
  signal.throwIfAborted();
  try{return await fetcher(url,{signal,credentials:'same-origin',redirect:'error'});}
  catch(e){
   if(signal.aborted||!(e instanceof TypeError)||attempt>=2)throw e;
   await new Promise<void>((resolve,reject)=>{
    const stop=()=>{clearTimeout(timer);signal.removeEventListener('abort',stop);reject(signal.reason)};
    const timer=setTimeout(()=>{signal.removeEventListener('abort',stop);resolve()},150*(attempt+1));
    signal.addEventListener('abort',stop,{once:true});
    if(signal.aborted)stop();
   });
  }
 }
}
