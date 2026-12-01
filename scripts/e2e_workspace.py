"""Exercise the same built UI via loopback QA or the actual installed WebView2.
The debug port is enabled only for this test process, never in the app config.
"""
import argparse,json,os,re,socket,subprocess,sys,time,tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1]

def free_port():
    with socket.socket() as s:s.bind(('127.0.0.1',0));return s.getsockname()[1]

def scenario(page,output):
    page.set_default_timeout(20000)
    expect(page.get_by_text('Ядро подключено',exact=False).first).to_be_visible(timeout=45000)
    expect(page.get_by_text('Инженерный мультикалькулятор',exact=True)).to_be_visible()
    page.locator('.method').filter(has_text='Q-SKF-SIDE').get_by_label('Условия и источник применимы к этому сценарию').check()
    page.locator('.method').filter(has_text='Q-SKF-RING').get_by_label('Условия и источник применимы к этому сценарию').check()
    page.get_by_role('button',name='Рассчитать выбранные методы').click()
    expect(page.locator('[data-method="Q-SKF-SIDE"] h3')).to_contain_text('41,4')
    expect(page.locator('[data-method="Q-SKF-RING"] h3')).to_contain_text('16,56')
    page.screenshot(path=str(output/'01-calculator.png'),full_page=False)
    page.get_by_role('button',name='Сохранить паспорт',exact=True).click()
    expect(page.get_by_role('status')).to_contain_text('Паспорт сохранён')
    page.get_by_role('button',name='Архив расчётов',exact=True).click()
    page.get_by_role('button',name='Открыть паспорт').first.click()
    expect(page.locator('[data-method="Q-SKF-SIDE"] h3')).to_contain_text('41,4')
    # Export and verified import, including raw JSON tamper test.
    with page.expect_download() as dl:page.get_by_role('button',name='Экспорт JSON',exact=True).click()
    path=output/'report.json';dl.value.save_as(str(path));payload=json.loads(path.read_text(encoding='utf-8'));assert payload['approved'] is False
    page.get_by_role('button',name='Архив расчётов',exact=True).click()
    # set_input_files bypasses the enabled actionability check. Wait for the archive load.
    expect(page.locator('fieldset.workspace')).to_be_enabled(timeout=30000)
    expect(page.locator('input[type=file]').first).to_be_enabled()
    page.locator('input[type=file]').first.set_input_files(str(path))
    expect(page.get_by_role('status')).to_contain_text('Паспорт проверен')
    payload['results'][0]['value']=999;bad=output/'tampered.json';bad.write_text(json.dumps(payload,ensure_ascii=False),encoding='utf-8')
    page.get_by_role('button',name='Архив расчётов',exact=True).click()
    # set_input_files bypasses the enabled actionability check. Wait for the archive load.
    expect(page.locator('fieldset.workspace')).to_be_enabled(timeout=30000)
    expect(page.locator('input[type=file]').first).to_be_enabled()
    page.locator('input[type=file]').first.set_input_files(str(bad))
    expect(page.get_by_role('status')).to_contain_text('Ошибка')
    page.get_by_role('button',name='Каталоги',exact=True).click();grease=page.locator('.panel').filter(has_text='Смазочные материалы')
    grease.get_by_label('Марка',exact=True).fill('QA NLGI 2');grease.get_by_label('Пенетрация 60 ходов, 0,1 мм',exact=True).fill('280');grease.get_by_role('button',name='Сохранить ревизию').click()
    expect(page.get_by_role('status')).to_contain_text('Ревизия материала сохранена')
    expect(grease.get_by_role('button',name='QA NLGI 2',exact=True)).to_be_visible()
    page.get_by_role('button',name='3D-стенд',exact=True).click()
    expect(page.locator('[data-dose=side]')).to_contain_text('41,4');expect(page.locator('[data-dose=ring]')).to_contain_text('16,56')
    expect(page.locator('.scene canvas')).to_have_count(2);page.wait_for_timeout(500)
    first=page.locator('.scene canvas').first;before=first.screenshot();page.get_by_role('button',name='Убрать разрез',exact=True).click();page.wait_for_timeout(500);after=first.screenshot();assert before!=after,'Cutaway did not change rendered scene'
    page.get_by_role('button',name='Пуск',exact=True).click();expect(page.get_by_role('button',name='Пауза',exact=True)).to_be_visible();page.wait_for_timeout(500);page.get_by_role('button',name='Пауза',exact=True).click()
    page.screenshot(path=str(output/'02-stand.png'))
    page.get_by_role('button',name='Сохранить эксперимент',exact=True).click();expect(page.get_by_role('status')).to_contain_text('Снимок сохранён')
    page.get_by_role('button',name='Архив расчётов',exact=True).click();expect(page.get_by_role('button',name='Открыть стенд')).not_to_have_count(0)
    page.get_by_role('button',name='Открыть стенд').first.click();expect(page.locator('[data-dose=side]')).to_contain_text('41,4')
    page.screenshot(path=str(output/'03-reloaded.png'))
    page.get_by_role('button',name='Реестр методов',exact=True).click();expect(page.get_by_text('Q-NACHI-INIT',exact=True)).to_be_visible();page.screenshot(path=str(output/'04-registry.png'))
    (output/'result.json').write_text(json.dumps({'status':'success','checks':['startup','SKF side/ring','report persistence','JSON export/import','tamper reject','catalog revision','Three.js scenes','cutaway change','play/pause','stand persistence','registry']},ensure_ascii=False,indent=2),encoding='utf-8')


def run(exe,output):
    output=output.resolve();output.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='tribolab-qa-') as temp:
        env=os.environ.copy();env['PYTHONPATH']=str(ROOT/'engine');env['PYTHONUTF8']='1';log=(output/'process.log').open('wb')
        if exe:
            # User profile of hosted runner is disposable. Override only WebView2 test configuration.
            port=free_port();env['WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS']=f'--remote-debugging-port={port} --use-angle=swiftshader --enable-unsafe-swiftshader';env['WEBVIEW2_USER_DATA_FOLDER']=str(Path(temp)/'webview')
            args=[str(exe.resolve())]
        else:
            port=free_port();args=[sys.executable,'-m','tribolab.local_app','--no-browser','--db',str(Path(temp)/'кириллица'/'projects.sqlite3'),'--port',str(port)]
        child=subprocess.Popen(args,cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT)
        try:
            with sync_playwright() as pw:
                if exe:
                    deadline=time.monotonic()+80;browser=None
                    while time.monotonic()<deadline:
                        if child.poll() is not None:raise RuntimeError('Native app exited early')
                        try:browser=pw.chromium.connect_over_cdp(f'http://127.0.0.1:{port}',timeout=2000);break
                        except Exception:time.sleep(1)
                    if browser is None:raise RuntimeError('WebView2 debug endpoint did not become available')
                    ctx=browser.contexts[0];page=ctx.pages[0] if ctx.pages else ctx.wait_for_event('page',timeout=20000)
                    expect(page.get_by_role('status')).to_contain_text('stdio',timeout=45000)
                else:
                    deadline=time.monotonic()+15
                    while time.monotonic()<deadline:
                        try:
                            with socket.create_connection(('127.0.0.1',port),timeout=.5):break
                        except OSError:time.sleep(.2)
                    browser=pw.chromium.launch(headless=True,args=['--use-angle=swiftshader','--enable-unsafe-swiftshader','--no-sandbox']);page=browser.new_page(viewport={'width':1440,'height':1000},accept_downloads=True);page.goto(f'http://127.0.0.1:{port}/workspace/');expect(page.get_by_role('status')).to_contain_text('HTTP',timeout=30000)
                try:scenario(page,output)
                except Exception:
                    page.screenshot(path=str(output/'failure.png'));(output/'failure.html').write_text(page.content(),encoding='utf-8');raise
                finally:browser.close()
        finally:
            if child.poll() is None:child.terminate()
            try:child.wait(timeout=10)
            except subprocess.TimeoutExpired:child.kill();child.wait()
            log.close()

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--exe',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();run(a.exe,a.output)
