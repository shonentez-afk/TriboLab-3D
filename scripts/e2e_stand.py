"""Exercise the local stand in Chromium; works against source or portable EXE."""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from queue import Queue, Empty
from threading import Thread
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
from io import BytesIO
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]

def run(exe=None, output=ROOT/'artifacts'/'browser', chromium=None):
    output=output.resolve(); output.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='tribolab-e2e-') as tmp:
        db=Path(tmp)/'кириллица'/'projects.sqlite3'
        command=[str(exe.resolve())] if exe else [sys.executable,'-m','tribolab.local_app']
        env=os.environ.copy(); env['PYTHONUTF8']='1'
        if exe: env.pop('PYTHONPATH',None); env.pop('PYTHONHOME',None)
        else: env['PYTHONPATH']=str(ROOT/'engine')
        proc=subprocess.Popen(command+['--db',str(db),'--no-browser'],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf-8',env=env)
        errors=[]
        try:
            queue=Queue(); log=[]
            def collect():
                for line in proc.stdout:
                    log.append(line); queue.put(line)
            reader=Thread(target=collect,daemon=True);reader.start()
            try: line=queue.get(timeout=60)
            except Empty: raise RuntimeError(f'Startup timed out, exit={proc.poll()}')
            m=re.search(r'http://127\.0\.0\.1:\d+',line)
            if not m: raise RuntimeError(f'No startup URL: {line}')
            with sync_playwright() as p:
                browser=p.chromium.launch(headless=True,executable_path=chromium,args=['--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-dev-shm-usage'])
                ctx=browser.new_context(viewport={'width':1600,'height':1000},accept_downloads=True)
                page=ctx.new_page(); page.on('pageerror',lambda e: errors.append(str(e))); page.on('console',lambda m: errors.append(m.text) if m.type=='error' and 'Failed to load resource' not in m.text else None)
                page.goto(m.group());expect(page.locator('#dose-side')).to_have_text('41,40 г');expect(page.locator('#dose-ring')).to_have_text('16,56 г')
                expect(page.locator('#fill-side')).to_have_text('56,3%');expect(page.locator('#fill-ring')).to_have_text('42,5%');expect(page.locator('#difference')).to_have_text('Δ 24,84 г')
                assert page.locator('#scene-side').evaluate("c => !!c.getContext('webgl2')")
                assert page.locator('#scene-ring').evaluate("c => !!c.getContext('webgl2')")
                page.wait_for_timeout(250)
                # Compare the real rendered image, not just existence of a WebGL context.
                for canvas in ('#scene-side','#scene-ring'):
                    pixels=Image.open(BytesIO(page.locator(canvas).screenshot())).convert('RGB')
                    assert sum(1 for r,g,b in pixels.getdata() if r>75 and g>75 and b>65)>100,'Canvas appears blank'
                page.screenshot(path=str(output/'01-initial.png'),full_page=True)
                # Validate actual visual change, not simply button attributes.
                view=page.locator('#scene-side');before=view.screenshot();page.locator('#outer').click();page.wait_for_timeout(160);after=view.screenshot();assert before!=after,'Outer ring toggle did not change render'
                page.locator('#outer').click();page.locator('#cut').click();page.wait_for_timeout(160);assert view.screenshot()!=before,'Cut toggle did not change render';page.locator('#cut').click()
                page.locator('#play').click();expect(page.locator('#play')).to_have_attribute('aria-pressed','true');img1=view.screenshot();page.wait_for_timeout(400);assert view.screenshot()!=img1,'No kinematic motion';page.locator('#play').click()
                bounds=view.bounding_box();page.mouse.move(bounds['x']+bounds['width']/2,bounds['y']+bounds['height']/2);page.mouse.down();page.mouse.move(bounds['x']+bounds['width']/2+65,bounds['y']+bounds['height']/2+30,steps=6);page.mouse.up();page.locator('#camera').click()
                page.locator('[name=capacity_cm3]').fill('50');expect(page.locator('#save')).to_be_disabled();page.locator('#calculate').click();expect(page.locator('#warning-side')).to_contain_text('Переполнение');page.screenshot(path=str(output/'02-overflow.png'),full_page=True)
                page.locator('[name=ring_possible]').uncheck();page.locator('#calculate').click();expect(page.locator('#status-ring')).to_have_text('Не применим');expect(page.locator('#dose-ring')).to_have_text('—')
                page.locator('#reset').click();expect(page.locator('#dose-ring')).to_have_text('16,56 г');page.locator('#save').click();expect(page.locator('#message')).to_contain_text('Снимок сохранён');expect(page.locator('#project-count')).to_have_text('1')
                with page.expect_download() as di: page.locator('#export').click()
                download=di.value; dst=output/'experiment.json';download.save_as(str(dst));obj=json.loads(dst.read_text(encoding='utf-8'));assert abs(obj['cases']['side']['result']['dose']['value']-41.4)<1e-8
                page.locator('[name=temperature_c]').fill('95');page.locator('#calculate').click();expect(page.locator('#snapshot-state')).to_contain_text('95 °C')
                page.locator('#nav-projects').click();expect(page.locator('.project-row')).to_have_count(1);page.screenshot(path=str(output/'03-projects.png'),full_page=True);page.get_by_role('button',name='Открыть').click();expect(page.locator('[name=temperature_c]')).to_have_value('70')
                page.locator('#import').set_input_files(str(dst));expect(page.locator('#message')).to_contain_text('Импорт проверен')
                obj['cases']['side']['result']['dose']['value']=0;bad=Path(tmp)/'bad.json';bad.write_text(json.dumps(obj),encoding='utf-8');page.locator('#import').set_input_files(str(bad));expect(page.locator('#message')).to_contain_text('Импорт отклонён')
                # No external requests (including fonts/CDNs); source UI same-origin only.
                external=[];page.on('request',lambda r: external.append(r.url) if not r.url.startswith(m.group()+'/') else None)
                page.reload();expect(page.locator('#dose-side')).to_have_text('41,40 г');assert not external,external
                # Narrow layout must remain usable without horizontal page overflow.
                page.set_viewport_size({'width':980,'height':900});page.wait_for_timeout(100);assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+2');page.screenshot(path=str(output/'04-narrow.png'),full_page=True)
                assert not errors,errors
                ctx.close();browser.close()
            (output/'result.json').write_text(json.dumps({'status':'passed','mode':'packaged-exe' if exe else 'source','checks':['actual WebGL2 rendering','A/B','cut','outer ring','rotation','camera','overflow','path guard','dirty state','save/load','export/import','tamper reject','narrow layout','same-origin'], 'browser':'Chromium software renderer (not Radeon acceptance)'},ensure_ascii=False,indent=2),encoding='utf-8')
            print('E2E passed:',output)
        finally:
            proc.terminate()
            try: proc.wait(timeout=10)
            except subprocess.TimeoutExpired: proc.kill();proc.wait()
            if 'reader' in locals(): reader.join(timeout=3)
            if 'log' in locals(): (output/'server.log').write_text(''.join(log),encoding='utf-8')

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--exe',type=Path);a.add_argument('--output',type=Path,default=ROOT/'artifacts'/'browser');a.add_argument('--chromium');x=a.parse_args();run(x.exe,x.output,x.chromium)
