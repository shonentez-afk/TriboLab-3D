#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]
use std::{io::{BufRead,BufReader,Read,Write},path::PathBuf,process::{Child,Command,Stdio},sync::{Arc,Mutex,atomic::{AtomicBool,Ordering},mpsc::{self,Receiver,SyncSender}},thread,time::{Duration,Instant}};
use serde_json::{json,Value};
use tauri::{Manager,AppHandle,State};
const MAX: usize=1024*1024;
struct Worker { child:Child, input:Option<SyncSender<Vec<u8>>>, output:Receiver<Result<Vec<u8>,String>> }
impl Worker {
    fn start(exe:PathBuf,db:PathBuf,source_only:bool)->Result<Self,String>{
        let mut command=Command::new(exe);
        command.arg("--db-root").arg(db);
        if source_only{command.arg("--source-only");}
        command.stdin(Stdio::piped()).stdout(Stdio::piped()).stderr(Stdio::null());
        #[cfg(windows)] {use std::os::windows::process::CommandExt;command.creation_flags(0x08000000);}
        let mut child=command.spawn().map_err(|e|format!("Cannot start local engine: {e}"))?;
        let mut stdin=child.stdin.take().ok_or("Missing child stdin")?;
        let stdout=child.stdout.take().ok_or("Missing child stdout")?;
        let (input,requests)=mpsc::sync_channel::<Vec<u8>>(1);
        let (responses,output)=mpsc::sync_channel(2);
        thread::spawn(move||{while let Ok(data)=requests.recv(){if stdin.write_all(&data).and_then(|_|stdin.flush()).is_err(){break;}}});
        thread::spawn(move||{let mut buf=BufReader::new(stdout);loop{let mut data=Vec::new();let read=(&mut buf).take((MAX+2) as u64).read_until(b'\n',&mut data);match read{Ok(n) if n>0&&n<=MAX+1&&data.last()==Some(&b'\n')=>{if responses.send(Ok(data)).is_err(){break;}},_=>{let _=responses.send(Err("Engine closed or invalid response length".to_owned()));break;}}}});
        Ok(Self{child,input:Some(input),output})
    }
    fn request(&mut self,raw:String,req:&Value)->Result<String,String>{
        // Keep the original JSON numeric lexemes. serde_json's default float
        // parser can move a number by one ULP, invalidating immutable passports.
        let mut data=raw.into_bytes();if data.len()>MAX{return Err("Request exceeds 1 MiB".into());}data.push(b'\n');
        self.input.as_ref().ok_or("Engine is shutting down")?.try_send(data).map_err(|_|"Engine input unavailable".to_owned())?;
        let data=self.output.recv_timeout(Duration::from_secs(30)).map_err(|_|"Engine response timeout".to_owned())??;
        let res:Value=serde_json::from_slice(&data).map_err(|_|"Invalid engine JSON response".to_owned())?;
        if res.get("request_id")!=req.get("request_id")||res.get("protocol")!=Some(&json!(1)) {return Err("Engine response correlation mismatch".into());}
        // Parsed response is used only for correlation, never reserialized.
        String::from_utf8(data).map_err(|_|"Engine response is not UTF-8".to_owned())
    }
    fn shutdown(&mut self)->bool{
        // Dropping the sole sender closes the writer thread's stdin handle.
        // Python serves EOF and closes its database connections normally.
        self.input.take();
        let deadline=Instant::now()+Duration::from_secs(8);
        loop {
            match self.child.try_wait(){
                Ok(Some(status))=>return status.success(),
                Ok(None) if Instant::now()<deadline=>thread::sleep(Duration::from_millis(50)),
                _=>break,
            }
        }
        // Emergency cleanup only. A forced shutdown is not a successful close.
        let _=self.child.kill();let _=self.child.wait();false
    }
}
impl Drop for Worker{fn drop(&mut self){let _=self.shutdown();}}
#[derive(Default)] struct Bridge{
    worker:Arc<Mutex<Option<Worker>>>,
    source_worker:Arc<Mutex<Option<Worker>>>,
    closing:Arc<AtomicBool>,
}
fn close_slot(inner:&Arc<Mutex<Option<Worker>>>)->bool{
    match inner.lock(){
        Ok(mut slot)=>slot.take().map(|mut w|w.shutdown()).unwrap_or(true),
        Err(_)=>false,
    }
}
fn process_request(inner:Arc<Mutex<Option<Worker>>>,source_inner:Arc<Mutex<Option<Worker>>>,closing:Arc<AtomicBool>,exe:PathBuf,db:PathBuf,request_json:String)->Result<String,String>{
    if closing.load(Ordering::Acquire){return Err("Application is closing".into());}
    // Header only is inspected; JSON bytes go unchanged to the strict Python
    // decoder. Reject physical newlines to preserve the one-line framing.
    if request_json.len()>MAX||request_json.contains('\n')||request_json.contains('\r'){return Err("Invalid JSONL request framing".into());}
    let request:Value=serde_json::from_str(&request_json).map_err(|_|"Invalid request JSON".to_owned())?;
    if request.get("protocol")!=Some(&json!(1))||request.get("request_id").and_then(Value::as_str).filter(|s|!s.is_empty()&&s.len()<=128).is_none(){return Err("Invalid protocol header".into());}
    // Renderer cannot choose a program, argument, path or network endpoint.
    let method=request.get("method").and_then(Value::as_str).ok_or("Invalid method")?;
    if !matches!(method,"desktop.hello"|"method.list"|"method.preview"|"method.quick.specs"|"method.quick.calculate"|"method.nke.suggest"|"grease.pen.list"|"grease.pen.save"|"grease.pen.load"|"grease.pen.inspect"|"grease.l1.list"|"grease.l1.prepare"|"grease.l1.save"|"grease.l1.load"|"grease.l1.inspect"|"grease.cycle.list"|"grease.cycle.save"|"grease.cycle.load"|"grease.cycle.inspect"|"grease.fit.save"|"grease.fit.find"|"grease.fit.load"|"grease.study.list"|"grease.study.save"|"grease.study.load"|"grease.study.inspect"|"source.chart.status"|"source.chart.get"|"source.chart.save"|"source.chart.fetch"|"source.chart.remove"|"catalog.list"|"catalog.save"|"catalog.import"|"catalog.export"|"report.list"|"report.calculate"|"report.sweep"|"plan.calendar"|"study.import"|"report.xlsx"|"report.pdf"|"project.pack"|"project.import"|"backup.export"|"backup.preview"|"backup.merge"|"report.verify"|"report.import"|"report.save"|"report.load"|"stand.list"|"stand.calculate"|"stand.verify"|"stand.import"|"stand.save"|"stand.load"|"draft.recovery.get"|"draft.recovery.put"|"draft.list"|"draft.checkpoint"|"draft.load"|"draft.pack"|"draft.import"|"quick.draft.recovery.get"|"quick.draft.recovery.put"|"quick.draft.pack"|"quick.draft.planning.preview"){return Err("Method not permitted".into());}
    let source_only=matches!(method,"source.chart.status"|"source.chart.get"|"source.chart.save"|"source.chart.fetch"|"source.chart.remove");
    // Independent serialization: a network request holds only the source
    // slot. All source reads/writes share that slot to keep cache ordering.
    let selected=if source_only{source_inner}else{inner};
    let mut slot=selected.lock().map_err(|_|"Engine state unavailable")?;
    if closing.load(Ordering::Acquire){return Err("Application is closing".into());}
    if slot.is_none(){*slot=Some(Worker::start(exe,db,source_only)?);}
    let res=slot.as_mut().unwrap().request(request_json,&request);if res.is_err(){*slot=None;}res
}
#[tauri::command]
async fn desktop_rpc(app:AppHandle,state:State<'_,Bridge>,request_json:String)->Result<String,String>{
    let exe=app.path().resource_dir().map_err(|e|e.to_string())?.join("sidecar").join("tribolab-engine").join(if cfg!(windows){"tribolab-engine.exe"}else{"tribolab-engine"});
    // Same database location as the previously tested portable application.
    let db=app.path().home_dir().map_err(|e|e.to_string())?.join(".tribolab3d");
    let inner=state.worker.clone();let source_inner=state.source_worker.clone();let closing=state.closing.clone();
    tauri::async_runtime::spawn_blocking(move||process_request(inner,source_inner,closing,exe,db,request_json)).await.map_err(|e|e.to_string())?
}
fn main(){
    let app=tauri::Builder::default().manage(Bridge::default())
        .on_window_event(|window,event|{
            if window.label()!="main"{return;}
            if let tauri::WindowEvent::CloseRequested{api,..}=event {
                // Single-window application. Finish the active RPC off the
                // UI thread, close both workers, then explicitly request exit.
                // No new worker may start while close is pending.
                api.prevent_close();
                let state=window.state::<Bridge>();
                if state.closing.swap(true,Ordering::AcqRel){return;}
                let inner=state.worker.clone();
                let source_inner=state.source_worker.clone();
                let app=window.app_handle().clone();
                thread::spawn(move||{
                    let core_ok=close_slot(&inner);
                    let source_ok=close_slot(&source_inner);
                    app.exit(if core_ok&&source_ok{0}else{1});
                });
            }
        })
        .invoke_handler(tauri::generate_handler![desktop_rpc]).build(tauri::generate_context!()).expect("TriboLab desktop startup failed");
    app.run(|app,event|{
        if let tauri::RunEvent::Exit=event {
            let state=app.state::<Bridge>();
            state.closing.store(true,Ordering::Release);
            let _=close_slot(&state.worker);
            let _=close_slot(&state.source_worker);
        }
    });
}
