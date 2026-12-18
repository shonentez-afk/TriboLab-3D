"""Mandatory installed Windows EXE gate (hosted runner only).

Runtime >=150 intentionally ignores user-level debug flags on elevated hosts.
Use Microsoft's documented per-executable HKLM policy during the disposable
runner test, restore it in finally. No debug feature in the shipped app.
Edge WebDriver attaches to the actual process; the same full Playwright
scenario runs over that WebView2 CDP endpoint. No external browser fallback.
"""
import argparse
import ctypes
import hashlib
from contextlib import contextmanager
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time
import winreg

from selenium import webdriver
from selenium.webdriver.edge.options import Options
from selenium.webdriver.edge.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.common.by import By
from playwright.sync_api import sync_playwright,expect
from native_process_inventory import installed_processes
from e2e_workspace import (scenario,free_port,diagnostic_endpoint,capture_failure,prepare_quick_restart,
                           verify_quick_restart,assert_calculator_entry,enter_legacy_qa,calculator_only_acceptance,
                           prepare_p2_comparison,verify_p2_comparison,verify_grease_backup_restart,
                           engineer_4g_quick_scenario,verify_persistent_planning_handoff,alternative_planning_scenario,mechanic_clean_start)

ROOT=Path(__file__).resolve().parents[1]
STATUS='[role="status"]'

def processes(exe):
    return installed_processes(exe.parent,('tribolab3d.exe','tribolab-engine.exe'))

def native_rpc(page,method,params,rid,timeout=15000):
    # No test-only RPC is shipped. Exercise the real WebView2 bridge.
    return page.evaluate("""async ({method,params,rid,timeout})=>{
      const request={protocol:1,request_id:rid,method,params};
      const response=await Promise.race([
        window.__TAURI_INTERNALS__.invoke('desktop_rpc',{requestJson:JSON.stringify(request)}),
        new Promise((_,reject)=>setTimeout(()=>reject(Error('QA RPC deadline: '+method)),timeout))
      ]);
      const row=JSON.parse(response);
      if(row.protocol!==1||row.request_id!==rid)throw Error('wrong QA RPC response');
      return row;
    }""",arg={'method':method,'params':params,'rid':rid,'timeout':timeout})


def source_worker_entries(exe,host_pid):
    # The exact installed child processes are first resolved by executable
    # path and parent PID. Query only these two command lines to distinguish
    # the fixed --source-only mode; no global process mutation.
    workers=[x for x in processes(exe) if x['Name']=='tribolab-engine.exe']
    assert len(workers)==2 and all(x['ParentProcessId']==host_pid for x in workers),workers
    ids=sorted(x['ProcessId'] for x in workers)
    condition=' OR '.join(f'ProcessId={int(pid)}' for pid in ids)
    cmd=("[Console]::OutputEncoding=[Text.Encoding]::UTF8; $ErrorActionPreference='Stop'; "
         f"@(Get-CimInstance Win32_Process -Filter '{condition}' | Select-Object ProcessId,CommandLine) | ConvertTo-Json -Compress")
    result=subprocess.run(['powershell','-NoProfile','-Command',cmd],capture_output=True,encoding='utf-8',timeout=20,check=True)
    records=json.loads(result.stdout)
    assert sorted(x['ProcessId'] for x in records)==ids,records
    sources=[x for x in records if (x.get('CommandLine') or '').rstrip().endswith('--source-only')]
    assert len(sources)==1,records
    source_pid=sources[0]['ProcessId']
    return {'source_pid':source_pid,'core_pid':next(pid for pid in ids if pid!=source_pid)}


@contextmanager
def suspended_source_worker(exe,host_pid,source_pid):
    # QA-only deterministic stall of our own source-only process, on the
    # disposable hosted Windows runner. The app has no suspension/test hook.
    # This avoids relying on external OEM latency for the concurrency gate.
    if os.name!='nt' or os.environ.get('GITHUB_ACTIONS')!='true' or os.environ.get('RUNNER_ENVIRONMENT')!='github-hosted':
        raise RuntimeError('Source isolation fault injection is hosted Windows CI-only')
    assert exe.is_relative_to(Path(os.environ['RUNNER_TEMP']).resolve()) and exe.name.lower()=='tribolab3d.exe'
    identity=source_worker_entries(exe,host_pid)
    assert identity['source_pid']==source_pid and identity['core_pid']!=source_pid
    from ctypes import wintypes
    k=ctypes.WinDLL('kernel32',use_last_error=True)
    n=ctypes.WinDLL('ntdll')
    k.OpenProcess.argtypes=[wintypes.DWORD,wintypes.BOOL,wintypes.DWORD]
    k.OpenProcess.restype=wintypes.HANDLE
    k.QueryFullProcessImageNameW.argtypes=[wintypes.HANDLE,wintypes.DWORD,wintypes.LPWSTR,ctypes.POINTER(wintypes.DWORD)]
    k.QueryFullProcessImageNameW.restype=wintypes.BOOL
    k.CloseHandle.argtypes=[wintypes.HANDLE];k.CloseHandle.restype=wintypes.BOOL
    for func in (n.NtSuspendProcess,n.NtResumeProcess):
        func.argtypes=[wintypes.HANDLE];func.restype=ctypes.c_long
    h=k.OpenProcess(0x0800|0x1000,False,source_pid) # SUSPEND_RESUME | QUERY_LIMITED_INFORMATION
    if not h:raise ctypes.WinError(ctypes.get_last_error())
    suspended=False
    try:
        # Match the opened handle as well as the earlier inventory.
        path=ctypes.create_unicode_buffer(32768);size=wintypes.DWORD(len(path))
        if not k.QueryFullProcessImageNameW(h,0,path,ctypes.byref(size)):raise ctypes.WinError(ctypes.get_last_error())
        assert Path(path.value).resolve()==(exe.parent/'sidecar'/'tribolab-engine'/'tribolab-engine.exe').resolve()
        status=n.NtSuspendProcess(h)
        assert status==0,('Source suspension failed',status)
        suspended=True
        yield
    finally:
        try:
            if suspended:
                status=n.NtResumeProcess(h)
                assert status==0,('Source resume failed',status)
        finally:
            k.CloseHandle(h)


def verify_source_isolation(page,exe,host_pid,output):
    # Real installed WebView2 -> Tauri -> two packaged sidecar queues.
    ready=native_rpc(page,'source.chart.status',{},'qa74-sources-before')
    assert ready['ok'] and len(ready['result'])==16
    identity=source_worker_entries(exe,host_pid)
    old=json.loads((ROOT/'tests/fixtures/p2_dev1_ci_report.json').read_text(encoding='utf-8'))
    baseline=native_rpc(page,'report.calculate',old['input'],'qa74-calc-before')
    assert baseline['ok']
    with suspended_source_worker(exe,host_pid,identity['source_pid']):
        # A manual-only fetch must eventually return the usual validation
        # error. While the source process is stopped it cannot respond.
        page.evaluate("""()=>{
          const state={done:false};
          window.__qa74Source=state;
          const request={protocol:1,request_id:'qa74-delayed-fetch',method:'source.chart.fetch',params:{id:'kluber-f10'}};
          window.__TAURI_INTERNALS__.invoke('desktop_rpc',{requestJson:JSON.stringify(request)})
            .then(raw=>{state.row=JSON.parse(raw);state.done=true;},e=>{state.transportError=String(e);state.done=true;});
        }""")
        page.wait_for_timeout(300)
        assert page.evaluate('window.__qa74Source.done') is False,'Fetch did not wait for source worker'
        started=time.monotonic()
        result=native_rpc(page,'report.calculate',old['input'],'qa74-calc-during',timeout=8000)
        elapsed=time.monotonic()-started
        assert result['ok'] and result['result']==baseline['result']
        assert page.evaluate('window.__qa74Source.done') is False,'Source finished before the calculation'
        values={x['method_id']:x['value'] for x in result['result']['results']}
        assert abs(values['Q-SKF-SIDE']-41.4)<1e-8 and abs(values['Q-SKF-RING']-16.56)<1e-8
    # The source worker has been resumed in finally, even on assertion failure.
    page.wait_for_function('window.__qa74Source.done',timeout=10000)
    delayed=page.evaluate('window.__qa74Source')
    row=delayed.get('row',{})
    assert row.get('protocol')==1 and row.get('request_id')=='qa74-delayed-fetch' and row.get('ok') is False
    assert row['error']['code']=='invalid_request',delayed
    after=native_rpc(page,'source.chart.status',{},'qa74-sources-after')
    assert after['ok'] and after['result']==ready['result']
    assert source_worker_entries(exe,host_pid)==identity
    page.evaluate('delete window.__qa74Source')
    (output/'source-queue-isolation.json').write_text(json.dumps({
        'status':'success','transport':'installed WebView2 / native stdio',
        'fault':'QA-suspended source-only process; manual-only fetch, no external network',
        **identity,'fetch_pending_during_calculation':True,'calculation_seconds':round(elapsed,3),
        'same_calculation_passport':True,'snl_side_g':values['Q-SKF-SIDE'],'snl_ring_g':values['Q-SKF-RING'],
        'source_resumed':True,'source_cache_status_unchanged':True
    },ensure_ascii=False,indent=2),encoding='utf-8')


def windows_for(pid):
    from ctypes import wintypes
    user32=ctypes.WinDLL('user32',use_last_error=True)
    cb=ctypes.WINFUNCTYPE(wintypes.BOOL,wintypes.HWND,wintypes.LPARAM)
    user32.GetWindowThreadProcessId.argtypes=[wintypes.HWND,ctypes.POINTER(wintypes.DWORD)]
    user32.GetWindowThreadProcessId.restype=wintypes.DWORD
    user32.IsWindowVisible.argtypes=[wintypes.HWND];user32.IsWindowVisible.restype=wintypes.BOOL
    user32.IsHungAppWindow.argtypes=[wintypes.HWND];user32.IsHungAppWindow.restype=wintypes.BOOL
    user32.GetWindowTextW.argtypes=[wintypes.HWND,wintypes.LPWSTR,ctypes.c_int]
    user32.GetClassNameW.argtypes=[wintypes.HWND,wintypes.LPWSTR,ctypes.c_int]
    user32.EnumWindows.argtypes=[cb,wintypes.LPARAM];user32.EnumWindows.restype=wintypes.BOOL
    windows=[]
    @cb
    def collect(hwnd,_):
        p=wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd,ctypes.byref(p))
        if p.value==pid:
            title=ctypes.create_unicode_buffer(512);cls=ctypes.create_unicode_buffer(256)
            user32.GetWindowTextW(hwnd,title,len(title));user32.GetClassNameW(hwnd,cls,len(cls))
            windows.append(dict(hwnd=int(hwnd),title=title.value,window_class=cls.value,visible=bool(user32.IsWindowVisible(hwnd)),hung=bool(user32.IsHungAppWindow(hwnd))))
        return True
    if not user32.EnumWindows(collect,0):raise ctypes.WinError(ctypes.get_last_error())
    return windows

def graceful_close(pid,output):
    from ctypes import wintypes
    user32=ctypes.WinDLL('user32',use_last_error=True)
    user32.PostMessageW.argtypes=[wintypes.HWND,wintypes.UINT,wintypes.WPARAM,wintypes.LPARAM]
    user32.PostMessageW.restype=wintypes.BOOL
    windows=windows_for(pid)
    (output/'windows-before-close.json').write_text(json.dumps(windows,ensure_ascii=False,indent=2),encoding='utf-8')
    main=[w for w in windows if w['visible'] and w['title']=='TriboLab 3D | Engineering Lab']
    assert len(main)==1,windows
    if not user32.PostMessageW(main[0]['hwnd'],0x0010,0,0):raise ctypes.WinError(ctypes.get_last_error())
    (output/'close-request.json').write_text(json.dumps({'message':'WM_CLOSE','window':main[0],'pid':pid}),encoding='utf-8')

@contextmanager
def worker_exit_handles(entries):
    from ctypes import wintypes
    k=ctypes.WinDLL('kernel32',use_last_error=True)
    k.OpenProcess.argtypes=[wintypes.DWORD,wintypes.BOOL,wintypes.DWORD];k.OpenProcess.restype=wintypes.HANDLE
    k.GetExitCodeProcess.argtypes=[wintypes.HANDLE,ctypes.POINTER(wintypes.DWORD)];k.GetExitCodeProcess.restype=wintypes.BOOL
    k.WaitForSingleObject.argtypes=[wintypes.HANDLE,wintypes.DWORD];k.WaitForSingleObject.restype=wintypes.DWORD
    k.CloseHandle.argtypes=[wintypes.HANDLE];k.CloseHandle.restype=wintypes.BOOL
    handles={}
    try:
        for e in entries:
            if e['Name']!='tribolab-engine.exe':continue
            pid=e['ProcessId'];h=k.OpenProcess(0x00100000|0x1000,False,pid)
            if not h:raise ctypes.WinError(ctypes.get_last_error())
            handles[pid]=h
        assert handles,'No installed worker before close'
        def exit_codes():
            codes={}
            for pid,h in handles.items():
                assert k.WaitForSingleObject(h,10000)==0,('Worker did not exit',pid)
                code=wintypes.DWORD()
                if not k.GetExitCodeProcess(h,ctypes.byref(code)):raise ctypes.WinError(ctypes.get_last_error())
                codes[str(pid)]=code.value
            return codes
        yield exit_codes
    finally:
        for h in handles.values():k.CloseHandle(h)

def wait_exit(exe,timeout=30):
    end=time.monotonic()+timeout
    while time.monotonic()<end:
        remaining=processes(exe)
        if not remaining:return
        time.sleep(1)
    raise AssertionError('Application/engine still running after WM_CLOSE: '+str(remaining))

@contextmanager
def machine_policy(exe,port,output):
    # No operation on a developer/production machine or self-hosted runner.
    if os.name!='nt' or os.environ.get('GITHUB_ACTIONS')!='true' or os.environ.get('RUNNER_ENVIRONMENT')!='github-hosted':
        raise RuntimeError('Temporary machine policy permitted only on disposable GitHub-hosted CI')
    if not exe.is_relative_to(Path(os.environ['RUNNER_TEMP']).resolve()) or exe.name.lower()!='tribolab3d.exe':
        raise RuntimeError('Only the CI installed TriboLab executable is permitted')
    if not ctypes.windll.shell32.IsUserAnAdmin():
        raise RuntimeError('Expected elevated disposable Windows runner')
    path=r'Software\Policies\Microsoft\Edge\WebView2\AdditionalBrowserArguments'
    flags=f'--remote-debugging-port={port} --remote-debugging-address=127.0.0.1 --use-angle=swiftshader --enable-unsafe-swiftshader'
    access=winreg.KEY_QUERY_VALUE|winreg.KEY_SET_VALUE|winreg.KEY_WOW64_64KEY
    with winreg.CreateKeyEx(winreg.HKEY_LOCAL_MACHINE,path,0,access) as key:
        try:old=winreg.QueryValueEx(key,exe.name)
        except FileNotFoundError:old=None
        winreg.SetValueEx(key,exe.name,0,winreg.REG_SZ,flags)
        assert winreg.QueryValueEx(key,exe.name)[0]==flags
        try:
            yield
        finally:
            if old is None:
                winreg.DeleteValue(key,exe.name)
                try:winreg.QueryValueEx(key,exe.name)
                except FileNotFoundError:pass
                else:raise AssertionError('Temporary machine policy remains')
            else:
                winreg.SetValueEx(key,exe.name,0,old[1],old[0])
                assert winreg.QueryValueEx(key,exe.name)==old
            (output/'policy-restored.json').write_text(json.dumps({'restored':True,'exact_exe':exe.name,'port':port,'runner':'github-hosted'}),encoding='utf-8')

def evidence_for_port(port,output):
    cmd=f"""[Console]::OutputEncoding=[Text.Encoding]::UTF8; $ErrorActionPreference='Stop';
    $ls=@(Get-NetTCPConnection -LocalPort {port} -State Listen | Select-Object LocalAddress,LocalPort,OwningProcess);
    $p=@(Get-CimInstance Win32_Process -Filter "Name='msedgewebview2.exe'" | Where-Object {{$_.CommandLine -like '*--webview-exe-name=tribolab3d.exe*' -and $_.CommandLine -like '*--remote-debugging-port={port}*'}} | Select-Object ProcessId,ParentProcessId,CommandLine);
    @{{listeners=$ls;webview=$p;identity=(whoami);groups=(whoami /groups | Out-String)}} | ConvertTo-Json -Depth 5 -Compress"""
    result=subprocess.run(['powershell','-NoProfile','-Command',cmd],capture_output=True,encoding='utf-8',timeout=40,check=True)
    data=json.loads(result.stdout)
    (output/'port-process-evidence.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
    listeners=data['listeners'];webviews=data['webview']
    assert listeners and webviews and all(x['LocalAddress'] in ('127.0.0.1','::1') for x in listeners),data
    assert {x['OwningProcess'] for x in listeners}<={x['ProcessId'] for x in webviews},data


@contextmanager
def isolated_quick_draft(exe,output):
    """Only on the disposable hosted CI runner, after a graceful app exit.

    Preserve the existing QA draft and any SQLite companion files. Do not
    move or copy any project, archive, material or laboratory databases.
    A failure leaves the held files available on the runner; no deletion
    or replacement of a live SQLite database is attempted.
    """
    if os.name!='nt' or os.environ.get('GITHUB_ACTIONS')!='true' or os.environ.get('RUNNER_ENVIRONMENT')!='github-hosted':
        raise RuntimeError('Quick draft isolation is hosted Windows CI-only')
    if not exe.is_relative_to(Path(os.environ['RUNNER_TEMP']).resolve()) or exe.name.lower()!='tribolab3d.exe':
        raise RuntimeError('Only the CI installed TriboLab executable is permitted')
    assert not processes(exe),'Cannot isolate a live database'
    root=Path.home()/'.tribolab3d'
    assert root.is_dir() and not root.is_symlink() and not root.is_junction(),root
    assert (root/'projects.sqlite3').is_file() and (root/'projects-engineering.sqlite3').is_file(),root
    names=('quick-drafts.sqlite3','quick-drafts.sqlite3-wal','quick-drafts.sqlite3-shm','quick-drafts.sqlite3-journal')
    def present():
        files=[]
        for name in names:
            p=root/name
            assert not p.is_symlink() and not p.is_junction(),p
            if p.exists():
                assert p.is_file(),p
                files.append(p)
        return files
    def hashes(files):
        return {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    existing=present()
    assert any(p.name==names[0] for p in existing),'Existing QA quick draft not found'
    before=hashes(existing)
    # Same volume and parent as the data folder; rename rather than copy.
    # No automatic recursive deletion: on restoration failure keep the hold.
    hold=Path(tempfile.mkdtemp(prefix='tribolab-ci-4g-',dir=root.parent))
    original=hold/'original';temporary=hold/'scenario'
    original.mkdir();temporary.mkdir();output.mkdir(parents=True,exist_ok=True)
    moved=[];isolated=False;completed=False;test_hashes={}
    try:
        for p in existing:
            p.rename(original/p.name)
            moved.append(p.name)
        assert not present()
        isolated=True
        yield
        completed=True
    finally:
        # Never touch the files while the installed sidecar is running.
        wait_exit(exe)
        if isolated:
            fresh=present()
            test_hashes=hashes(fresh)
            for p in fresh:p.rename(temporary/p.name)
        for name in moved:
            target=root/name
            assert not target.exists() and not target.is_symlink(),target
            (original/name).rename(target)
        after=hashes(present())
        assert before==after,('Original QA quick draft not restored',hold,before,after)
        if completed:assert names[0] in test_hashes,'Scenario did not create an isolated quick draft'
        (output/'quick-draft-isolation.json').write_text(json.dumps({
            'status':'success' if completed else 'scenario_failed',
            'hosted_ci_only':True,'fresh_quick_draft':isolated,
            'original_before':before,'original_after':after,
            'scenario_files':test_hashes,'original_restored':True,
            'archive_files_moved':False
        },ensure_ascii=False,indent=2),encoding='utf-8')


def attach(exe,driver,output,profile,full,viewport=None):
    output.mkdir(parents=True,exist_ok=True)
    port=free_port();child=None;d=None
    with machine_policy(exe,port,output), (output/'process.log').open('wb') as log:
        env=os.environ.copy()
        env.pop('WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS',None)
        env['WEBVIEW2_USER_DATA_FOLDER']=str(profile)
        try:
            child=subprocess.Popen([str(exe)],cwd=exe.parent,env=env,stdout=log,stderr=subprocess.STDOUT)
            deadline=time.monotonic()+80;last_error='No endpoint'
            while time.monotonic()<deadline:
                if child.poll() is not None:raise RuntimeError('Installed EXE exited early: '+str(child.returncode))
                try:
                    endpoint=diagnostic_endpoint(port);break
                except Exception as e:last_error=str(e);time.sleep(.5)
            else:
                (output/'cdp-failure.json').write_text(json.dumps({'last_error':last_error,'port':port}),encoding='utf-8')
                evidence_for_port(port,output)
                raise RuntimeError('Installed WebView2 endpoint unavailable: '+last_error)
            (output/'endpoint.json').write_text(json.dumps(endpoint,ensure_ascii=False,indent=2),encoding='utf-8')
            evidence_for_port(port,output)
            opts=Options();opts.use_webview=True;opts.debugger_address=f'127.0.0.1:{port}'
            service=Service(executable_path=str(driver),service_args=['--verbose'],log_output=str(output/'msedgedriver.log'))
            d=webdriver.Edge(service=service,options=opts)
            caps=d.capabilities
            (output/'capabilities.json').write_text(json.dumps(caps,ensure_ascii=False,indent=2),encoding='utf-8')
            assert caps.get('browserName','').lower()=='webview2',caps
            WebDriverWait(d,45).until(lambda dr:'stdio' in dr.find_element(By.CSS_SELECTOR,STATUS).text)
            initial=processes(exe)
            assert any(x['ProcessId']==child.pid and x['Name']=='tribolab3d.exe' for x in initial) and any(x['Name']=='tribolab-engine.exe' for x in initial),initial
            (output/'installed-processes.json').write_text(json.dumps(initial,ensure_ascii=False,indent=2),encoding='utf-8')
            with sync_playwright() as pw:
                browser=pw.chromium.connect_over_cdp(f'http://127.0.0.1:{port}',timeout=10000)
                assert len(browser.contexts)==1
                ctx=browser.contexts[0];page=ctx.pages[0] if ctx.pages else ctx.wait_for_event('page',timeout=20000)
                expect(page.get_by_role('status')).to_contain_text('stdio',timeout=45000)
                # Same full UI test as source; actual installed WebView2 is the target.
                page.set_viewport_size(viewport or {'width':1440,'height':1000})
                try:
                    # Both genuine process launches must start in the normal
                    # calculator. Legacy transfer is exercised only via QA hash.
                    assert_calculator_entry(page)
                    page.screenshot(path=str(output/'normal-entry.png'))
                    if full is True:
                        verify_source_isolation(page,exe,child.pid,output)
                    if full=='comparison':
                        verify_p2_comparison(page,output)
                    elif full=='mechanic-clean-start':
                        assert viewport is not None
                        mechanic_clean_start(page,output,viewport['width'],viewport['height'])
                        evidence=json.loads((output/'mechanic-clean-start.json').read_text(encoding='utf-8'))
                        assert evidence['renderer_transport']=='installed_stdio' and evidence['archive_backup_equal'],evidence
                    elif full=='engineer-4g-ui':
                        assert viewport is not None
                        assert page.evaluate("'__TAURI_INTERNALS__' in window")
                        q=page.get_by_test_id('simple-calculator')
                        expect(q.get_by_label('Методика калькулятора',exact=True)).to_have_value('Q-SKF-SIDE')
                        expect(q.get_by_test_id('quick-node-current')).to_have_count(0)
                        engineer_4g_quick_scenario(page,output,viewport['width'],viewport['height'])
                        evidence=json.loads((output/'engineer-4g-ui.json').read_text(encoding='utf-8'))
                        assert evidence['renderer_transport']=='installed_stdio' and evidence['archive_backup_equal'],evidence
                    elif full in ('planning-prepare','planning-resume','planning-final'):
                        assert viewport is not None
                        q=page.get_by_test_id('simple-calculator')
                        verify_persistent_planning_handoff(page,q,output,viewport['width'],full.removeprefix('planning-'))
                    elif full in ('planning-alt-prepare','planning-alt-resume','planning-alt-final'):
                        assert viewport is not None
                        alternative_planning_scenario(page,output,viewport['width'],viewport['height'],full.removeprefix('planning-alt-'))
                    elif full=='grease-persistence':
                        verify_grease_backup_restart(page,output,output.parent/'comparison-restart')
                    elif full:
                        enter_legacy_qa(page)
                        scenario(page,output)
                        prepare_quick_restart(page,output)
                    else:
                        # New WebView2 profile must not lose Python/SQLite draft recovery.
                        verify_quick_restart(page,output)
                        calculator_only_acceptance(page,output)
                        expect(page.get_by_test_id('quick-draft-autosave')).to_have_attribute('data-state','saved',timeout=45000)
                        # Reopen the legacy workspace explicitly for its independent
                        # full draft, archive and stand persistence assertions.
                        enter_legacy_qa(page)
                        page.get_by_role('button',name='Проекты',exact=True).click()
                        expect(page.get_by_label('Название рабочего черновика',exact=True)).to_have_value('QA неполный черновик',timeout=45000)
                        expect(page.get_by_test_id('draft-autosave')).to_have_attribute('data-state','saved',timeout=45000)
                        page.get_by_test_id('continue-calculation').click()
                        expect(page.get_by_label('Обозначение',exact=True)).to_have_value('QA-DRAFT-RECOVERY')
                        expect(page.get_by_label('B, мм',exact=True)).to_have_value('')
                        page.get_by_role('button',name='К расчёту',exact=True).click()
                        expect(page.get_by_label('Операция смазывания',exact=True)).to_have_value('life')
                        expect(page.locator('#results')).to_have_count(0)
                        page.screenshot(path=str(output/'restart-persisted-draft.png'))
                        page.get_by_role('button',name='Архив расчётов',exact=True).click()
                        expect(page.get_by_role('status')).to_contain_text('Архив расчётов загружен')
                        page.get_by_role('button',name='Открыть стенд').first.click()
                        expect(page.locator('[data-dose=side]')).to_contain_text('41,4')
                        page.get_by_role('button',name='Архив расчётов',exact=True).click()
                        expect(page.get_by_role('status')).to_contain_text('Архив расчётов загружен')
                        page.get_by_role('button',name='Открыть паспорт').first.click()
                        expect(page.locator('[data-method="Q-SKF-SIDE"] h3')).to_contain_text('41,4')
                        page.screenshot(path=str(output/'restart-persisted-passport.png'))
                        page.evaluate("location.hash=''")
                        expect(page.get_by_test_id('calculator-only')).to_be_visible(timeout=45000)
                        prepare_p2_comparison(page,output)
                except Exception:
                    capture_failure(page,output)
                    raise
            # Disconnect only Playwright's automation transport by leaving
            # its context, not browser.close/driver.quit. The real host and
            # worker must still be running before the user's WM_CLOSE.
            before=processes(exe)
            assert child.poll() is None and any(x['ProcessId']==child.pid for x in before),before
            (output/'processes-before-close.json').write_text(json.dumps(before,ensure_ascii=False,indent=2),encoding='utf-8')
            with worker_exit_handles(before) as worker_codes:
                graceful_close(child.pid,output)
                try:
                    child.wait(timeout=60);wait_exit(exe)
                    codes=worker_codes()
                    assert child.returncode==0 and all(v==0 for v in codes.values()),(child.returncode,codes)
                except Exception:
                    (output/'close-failure.json').write_text(json.dumps({'host_exit':child.poll(),'processes':processes(exe),'windows':windows_for(child.pid)},ensure_ascii=False,indent=2),encoding='utf-8')
                    raise
            (output/'normal-exit.json').write_text(json.dumps({'status':'success','host_exit':child.returncode,'worker_exit_codes':codes,'sidecar_remaining':False,'runtime':caps.get('browserVersion'),'close':'WM_CLOSE main window'},ensure_ascii=False,indent=2),encoding='utf-8')
        finally:
            if d:
                try:d.quit()
                except Exception:pass
            for x in processes(exe):
                subprocess.run(['taskkill','/PID',str(x['ProcessId']),'/T','/F'],capture_output=True,timeout=20,check=False)
            if child and child.poll() is None:child.kill();child.wait(timeout=10)

def main(exe,driver,output):
    if os.name!='nt' or os.environ.get('GITHUB_ACTIONS')!='true' or os.environ.get('RUNNER_ENVIRONMENT')!='github-hosted':
        raise RuntimeError('Native automation is hosted CI-only')
    exe=exe.resolve();driver=driver.resolve();output=output.resolve();output.mkdir(parents=True,exist_ok=True)
    assert exe.is_file() and driver.is_file() and not processes(exe)
    with tempfile.TemporaryDirectory(prefix='tribolab-native-',ignore_cleanup_errors=True) as tmp:
        tmp=Path(tmp)
        attach(exe,driver,output/'first-launch',tmp/'profile',True)
        attach(exe,driver,output/'restart',tmp/'profile-restart',False)
        attach(exe,driver,output/'comparison-restart',tmp/'profile-comparison', 'comparison')
        attach(exe,driver,output/'grease-restart',tmp/'profile-grease-restart','grease-persistence')
        for width,height in ((1366,768),(390,844)):
            label=f'{width}x{height}'
            target=output/'mechanic-clean-start'/label
            with isolated_quick_draft(exe,target):
                attach(exe,driver,target,tmp/('profile-mechanic-'+label),'mechanic-clean-start',
                       viewport={'width':width,'height':height})
        # Preserve the already-proven archive/restart state. Run identical
        # GUI cases in two independent quick drafts on the installed EXE.
        for width,height in ((1366,768),(390,844)):
            label=f'{width}x{height}'
            target=output/'engineer-4g-ui'/label
            with isolated_quick_draft(exe,target):
                attach(exe,driver,target,tmp/('profile-engineer-4g-'+label),'engineer-4g-ui',
                       viewport={'width':width,'height':height})
        # Real EXE restart, not merely reload: the same isolated quick SQLite
        # draft survives three independent hosts, workers and WebView profiles.
        # All existing project/archive/laboratory data stay in place.
        for width,height in ((1366,768),(390,844)):
            label=f'{width}x{height}'
            target=output/'planning-persistence'/label
            with isolated_quick_draft(exe,target):
                launch_evidence={}
                for phase in ('prepare','resume','final'):
                    folder=target/phase
                    assert not processes(exe)
                    attach(exe,driver,folder,tmp/('profile-planning-'+label+'-'+phase),'planning-'+phase,
                           viewport={'width':width,'height':height})
                    assert not processes(exe)
                    close=json.loads((folder/'normal-exit.json').read_text(encoding='utf-8'))
                    policy=json.loads((folder/'policy-restored.json').read_text(encoding='utf-8'))
                    request=json.loads((folder/'close-request.json').read_text(encoding='utf-8'))
                    assert close['host_exit']==0 and close['worker_exit_codes'] and all(v==0 for v in close['worker_exit_codes'].values())
                    assert close['sidecar_remaining'] is False and policy['restored'] is True and request['message']=='WM_CLOSE'
                    launch_evidence[phase]={'pid':request['pid'],'close':close,'policy_restored':True}
                prepared=json.loads((target/'prepare'/'planning-prepared.json').read_text(encoding='utf-8'))
                restored=json.loads((target/'resume'/'planning-persistence.json').read_text(encoding='utf-8'))
                final=json.loads((target/'final'/'planning-final.json').read_text(encoding='utf-8'))
                consumers=json.loads((target/'resume'/'planning-consumers.json').read_text(encoding='utf-8'))
                assert all(x['status']=='success' and x['renderer_transport']=='installed_stdio' and x['archive_backup_equal'] for x in (prepared,restored,final))
                assert prepared['archive_sha256']==restored['archive_sha256']==final['archive_sha256']
                assert prepared['entry_sha256']==restored['initial_intents_sha256']
                assert restored['actual_restart'] and restored['reloaded_without_active_links'] and restored['explicit_replay']
                assert restored['manual_priority'] and restored['interval_retired_independently'] and restored['forget_persisted'] and restored['common_mode_revocation_no_revive']
                assert final['actual_restart'] and final['forgotten_and_revoked_absent'] and final['empty_slot_title_separate']
                assert restored['all_planning_consumers'] and consumers['status']=='success' and consumers['renderer_transport']=='installed_stdio'
                assert consumers['archive_backup_equal'] and consumers['other_planning_results_not_sources'] and consumers['production_approved'] is False
                assert set(consumers['checks'])=={'PLAN-FEED-DAILY','PLAN-WORK','PLAN-STROKE'}
                assert all(x['status']=='success' and x['explicit_after_reload'] and x['passport_transfer_absent'] for x in consumers['checks'].values())
            isolation=json.loads((target/'quick-draft-isolation.json').read_text(encoding='utf-8'))
            assert isolation['status']=='success' and isolation['original_restored'] and not isolation['archive_files_moved']
            assert isolation['original_before']==isolation['original_after']
            (target/'native-planning-restart.json').write_text(json.dumps({
                'status':'success','viewport':[width,height],'actual_process_launches':3,
                'same_isolated_quick_draft':True,'fresh_webview_profiles':True,'launches':launch_evidence,
                'archive_sha256':prepared['archive_sha256'],'archive_backup_equal':True,
                'intents_exact_after_restart':True,'original_quick_draft_restored':True,
                'explicit_recovery':True,'manual_priority':True,'revoked_sources_absent_after_restart':True,
                'all_planning_consumers':True,'empty_slot_title_separate':True,
                'physical_offline_amd_test':False
            },ensure_ascii=False,indent=2),encoding='utf-8')
        # Independent alternative SKF pair: keep the previous accepted
        # side/manual scenario intact. Only the hosted QA quick draft is
        # isolated, and all three real process launches share that draft.
        for width,height in ((1366,768),(390,844)):
            label=f'{width}x{height}'
            target=output/'planning-alternative'/label
            with isolated_quick_draft(exe,target):
                launch_evidence={}
                for phase in ('prepare','resume','final'):
                    folder=target/phase
                    assert not processes(exe)
                    attach(exe,driver,folder,tmp/('profile-planning-alt-'+label+'-'+phase),'planning-alt-'+phase,
                           viewport={'width':width,'height':height})
                    assert not processes(exe)
                    close=json.loads((folder/'normal-exit.json').read_text(encoding='utf-8'))
                    policy=json.loads((folder/'policy-restored.json').read_text(encoding='utf-8'))
                    request=json.loads((folder/'close-request.json').read_text(encoding='utf-8'))
                    assert close['host_exit']==0 and close['worker_exit_codes'] and all(v==0 for v in close['worker_exit_codes'].values())
                    assert close['sidecar_remaining'] is False and policy['restored'] is True and request['message']=='WM_CLOSE'
                    launch_evidence[phase]={'pid':request['pid'],'close':close,'policy_restored':True}
                prepared=json.loads((target/'prepare'/'alternative-prepared.json').read_text(encoding='utf-8'))
                restored=json.loads((target/'resume'/'alternative-resumed.json').read_text(encoding='utf-8'))
                final=json.loads((target/'final'/'alternative-final.json').read_text(encoding='utf-8'))
                assert all(x['status']=='success' and x['renderer_transport']=='installed_stdio' and x['archive_backup_equal'] and x['production_approved'] is False for x in (prepared,restored,final))
                assert prepared['archive_sha256']==restored['archive_sha256']==final['archive_sha256']
                assert prepared['entry_sha256']==restored['initial_entry_sha256']
                assert prepared['intents']['dose']['mid']=='Q-SKF-RING' and prepared['intents']['interval']['mid']=='T-SKF-CHECKED'
                assert prepared['missing_load_blocked']
                assert all(restored[key] for key in ('actual_restart','exact_intents_after_restart','explicit_replay',
                    'manual_priority','load_revokes_interval_only','load_restore_does_not_revive','route_revokes_both',
                    'incompatible_ring_formula_not_linkable','return_to_ring_no_revive','passport_transfer_absent'))
                assert final['actual_restart'] and final['revoked_intents_absent']
            isolation=json.loads((target/'quick-draft-isolation.json').read_text(encoding='utf-8'))
            assert isolation['status']=='success' and isolation['original_restored'] and not isolation['archive_files_moved']
            assert isolation['original_before']==isolation['original_after']
            (target/'native-alternative-restart.json').write_text(json.dumps({
                'status':'success','viewport':[width,height],'actual_process_launches':3,
                'same_isolated_quick_draft':True,'fresh_webview_profiles':True,'launches':launch_evidence,
                'source_ids':['Q-SKF-RING','T-SKF-CHECKED'],
                'archive_sha256':prepared['archive_sha256'],'archive_backup_equal':True,
                'original_quick_draft_restored':True,'explicit_recovery':True,
                'load_revokes_interval_only':True,'incompatible_route_rejected':True,
                'revoked_intents_absent_after_restart':True,'physical_offline_amd_test':False
            },ensure_ascii=False,indent=2),encoding='utf-8')
    (output/'result.json').write_text(json.dumps({'status':'success','transport':'official matching WebDriver attach + same installed WebView2 CDP','restart':True,'graceful_exit':True,'calculator_only':True,'source_queue_isolation':True,'legacy_qa_regression':True,'grease_archive_restart':True,'engineer_4g_ui_installed':True,'engineer_4g_viewports':[[1366,768],[390,844]],'quick_draft_isolation_restored':True,'planning_persistence_installed':True,'planning_persistence_viewports':[[1366,768],[390,844]],'planning_persistence_process_launches':6,'planning_alternative_installed':True,'planning_alternative_process_launches':6,'physical_offline_amd_test':False},ensure_ascii=False,indent=2),encoding='utf-8')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--exe',type=Path,required=True);p.add_argument('--driver',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    main(a.exe,a.driver,a.output)
