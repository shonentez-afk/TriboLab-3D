"""Mandatory installed Windows EXE gate via Microsoft Edge WebDriver launch.
Source Playwright scenario remains mandatory. No production debug port,
registry policy, external browser or successful fallback on failure.
"""
import argparse
import ctypes
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time

from selenium import webdriver
from selenium.webdriver.edge.options import Options
from selenium.webdriver.edge.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select, WebDriverWait
from selenium.common.exceptions import NoSuchElementException, StaleElementReferenceException

ROOT=Path(__file__).resolve().parents[1]
STATUS='[role="status"]'

def processes(exe):
    script=r"""[Console]::OutputEncoding=[Text.Encoding]::UTF8; Get-CimInstance Win32_Process | Where-Object {$_.Name -in @('tribolab3d.exe','tribolab-engine.exe')} | Select-Object ProcessId,ParentProcessId,ExecutablePath,Name | ConvertTo-Json -Compress"""
    p=subprocess.run(['powershell','-NoProfile','-Command',script],capture_output=True,encoding='utf-8',timeout=30,check=True)
    data=json.loads(p.stdout or 'null')
    entries=data if isinstance(data,list) else [data] if data else []
    prefix=str(exe.parent.resolve()).casefold()+os.sep
    return [x for x in entries if (x.get('ExecutablePath') or '').casefold().startswith(prefix)]

def graceful_close(pid):
    from ctypes import wintypes
    user32=ctypes.WinDLL('user32',use_last_error=True)
    cb=ctypes.WINFUNCTYPE(wintypes.BOOL,wintypes.HWND,wintypes.LPARAM)
    user32.GetWindowThreadProcessId.argtypes=[wintypes.HWND,ctypes.POINTER(wintypes.DWORD)]
    user32.GetWindowThreadProcessId.restype=wintypes.DWORD
    user32.IsWindowVisible.argtypes=[wintypes.HWND]
    user32.IsWindowVisible.restype=wintypes.BOOL
    user32.EnumWindows.argtypes=[cb,wintypes.LPARAM]
    user32.EnumWindows.restype=wintypes.BOOL
    user32.PostMessageW.argtypes=[wintypes.HWND,wintypes.UINT,wintypes.WPARAM,wintypes.LPARAM]
    user32.PostMessageW.restype=wintypes.BOOL
    windows=[]
    @cb
    def collect(hwnd,_):
        p=wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd,ctypes.byref(p))
        if p.value==pid and user32.IsWindowVisible(hwnd):windows.append(hwnd)
        return True
    user32.EnumWindows(collect,0)
    if not windows:raise AssertionError('No visible native application window')
    for hwnd in windows:
        if not user32.PostMessageW(hwnd,0x0010,0,0):raise ctypes.WinError(ctypes.get_last_error())

def wait_exit(exe,timeout=30):
    end=time.monotonic()+timeout
    while time.monotonic()<end:
        remaining=processes(exe)
        if not remaining:return
        time.sleep(1)
    raise AssertionError('Application/engine still running after WM_CLOSE: '+str(remaining))

class UI:
    def __init__(self,driver,output):
        self.d=driver;self.out=output
        self.wait=WebDriverWait(driver,45,poll_frequency=.25,ignored_exceptions=(NoSuchElementException,StaleElementReferenceException))
        self.checks=[]
    def find(self,css,root=None):
        return (root or self.d).find_element(By.CSS_SELECTOR,css)
    def button(self,name):
        return self.d.find_element(By.XPATH,"//button[normalize-space(.)="+json.dumps(name,ensure_ascii=False)+"]")
    def click(self,name):
        b=self.wait.until(lambda _: (v if (v:=self.button(name)).is_displayed() and v.is_enabled() else False))
        self.d.execute_script("arguments[0].scrollIntoView({block:'center'})",b);b.click()
    def status(self,part):
        self.wait.until(lambda _:part in self.find(STATUS).text)
        self.wait.until(lambda _:self.find('fieldset.workspace').is_enabled())
    def contains(self,css,value):
        self.wait.until(lambda _:str(value) in self.find(css).text)
    def label(self,label,root=None):
        return (root or self.d).find_element(By.XPATH,('.//' if root else '//')+'*[@aria-label='+json.dumps(label,ensure_ascii=False)+']')
    def fill(self,label,value):
        e=self.label(label);self.d.execute_script("arguments[0].scrollIntoView({block:'center'})",e);e.clear();e.send_keys(str(value))
    def select(self,label,value):
        e=self.label(label);self.d.execute_script("arguments[0].scrollIntoView({block:'center'})",e);Select(e).select_by_value(value)
    def check(self,mid,confirm=False):
        card=self.wait.until(lambda _:self.d.find_element(By.XPATH,"//article[contains(concat(' ',normalize-space(@class),' '),' method ')][.//small[starts-with(normalize-space(.),"+json.dumps(mid+' ·',ensure_ascii=False)+")]]"))
        e=card.find_element(By.CSS_SELECTOR,'.confirm input' if confirm else '.methodlabel input')
        self.d.execute_script("arguments[0].scrollIntoView({block:'center'})",e)
        if not e.is_selected():e.click()
    def file(self,label,path):
        self.wait.until(lambda _:self.find('fieldset.workspace').is_enabled())
        self.label(label).send_keys(str(path.resolve()))
    def snap(self,name):
        self.d.save_screenshot(str(self.out/name))
    def done(self,name):
        self.checks.append(name)
        (self.out/'checks.json').write_text(json.dumps(self.checks,ensure_ascii=False,indent=2),encoding='utf-8')

def scenario(ui,downloads):
    ui.status('stdio');ui.done('actual installed WebView2 / Python stdio')
    for mid in ['Q-SKF-SIDE','Q-SKF-RING']:ui.check(mid,True)
    ui.click('Рассчитать выбранные методы')
    ui.contains('[data-method="Q-SKF-SIDE"] h3','41,4');ui.contains('[data-method="Q-SKF-RING"] h3','16,56')
    ui.click('Зафиксировать сценарий A');ui.done('SKF side and ring')
    ui.click('Сохранить паспорт');ui.status('Паспорт сохранён')
    ui.click('Архив расчётов');ui.status('Архив расчётов загружен')
    ui.click('Открыть паспорт');ui.contains('[data-method="Q-SKF-SIDE"] h3','41,4')
    ui.done('archive save/reopen')
    roots=[downloads,Path.home()/'Downloads']
    before={str(p) for root in roots for p in root.glob('tribolab-*.json')}
    ui.click('Экспорт JSON')
    def exported(_):
        for root in roots:
            for p in root.glob('tribolab-*.json'):
                if str(p) not in before:
                    try:return p,json.loads(p.read_text(encoding='utf-8'))
                    except (OSError,ValueError):pass
        return False
    p,report=ui.wait.until(exported);assert report['approved'] is False
    copy=ui.out/'native-report.json';copy.write_bytes(p.read_bytes())
    ui.click('Архив расчётов');ui.status('Архив расчётов загружен');ui.file('Импорт паспорта JSON',copy);ui.status('Паспорт проверен')
    ui.contains('[data-method="Q-SKF-SIDE"] h3','41,4')
    report['results'][0]['value']=999;bad=ui.out/'tampered.json';bad.write_text(json.dumps(report,ensure_ascii=False),encoding='utf-8')
    ui.click('Архив расчётов');ui.status('Архив расчётов загружен');ui.file('Импорт паспорта JSON',bad);ui.status('Ошибка')
    ui.done('actual JSON export, import, tamper rejection')
    for rev in ['p2_dev1_ci_report.json','p2_dev2_reference.json','p2_dev3_reference.json']:
        ui.file('Импорт паспорта JSON',ROOT/'tests/fixtures'/rev);ui.status('Паспорт проверен')
        ui.click('Архив расчётов');ui.status('Архив расчётов загружен')
    ui.done('legacy dev1/dev2/dev3 passport import')
    ui.click('Сценарии A/B');ui.click('Открыть паспорт A')
    ui.click('Снять выбор');ui.fill('Поиск метода','Q-HOUSING-RING')
    ui.select('Применима норма корпуса SKF','true')
    ui.select('Конструкция узла','split');ui.fill('Корпус / точное исполнение','QA split 22220')
    ui.select('Происхождение данных узла','assumed');ui.fill('Источник узла / допущение','Synthetic WebDriver fixture')
    ui.click('Подтвердить связь с текущим подшипником')
    ui.select('Уплотнения корпуса','labyrinth')
    ui.select('Предпочтительный маршрут к подшипнику','ring')
    ui.fill('Свободный объём подшипника, см³',200);ui.fill('Полость корпуса слева, см³',40);ui.fill('Полость корпуса справа, см³',60)
    ui.fill('Источник: Через кольцо','Synthetic confirmed path');ui.select('Состояние: Через кольцо','installed')
    ui.check('Q-HOUSING-RING');ui.click('Подставить известные объёмы в выбранные методы');ui.check('Q-HOUSING-RING',True)
    ui.click('Рассчитать выбранные методы');ui.contains('[data-method="Q-HOUSING-RING"] h3','198')
    ui.click('Зафиксировать сценарий B');ui.click('Сценарии A/B')
    ui.select('Метод сценария A','Q-SKF-SIDE');ui.select('Метод сценария B','Q-HOUSING-RING')
    ui.contains('[data-testid="scenario-result-A"]','41,4');ui.contains('[data-testid="scenario-result-B"]','198')
    ui.wait.until(lambda _:len(ui.d.find_elements(By.CSS_SELECTOR,'.scenario-pair canvas'))==2)
    ui.snap('native-independent-assemblies.png');ui.done('two independent A/B assemblies and G1 canvases')
    ui.click('3D-стенд')
    ui.contains('[data-dose=side]','41,4');ui.contains('[data-dose=ring]','16,56')
    ui.wait.until(lambda _:len(ui.d.find_elements(By.CSS_SELECTOR,'.scene canvas'))==2)
    ui.click('Убрать разрез');ui.click('Пуск');ui.click('Пауза')
    ui.click('Сохранить эксперимент');ui.status('Снимок сохранён')
    ui.click('Архив расчётов');ui.status('Архив расчётов загружен');ui.click('Открыть стенд');ui.contains('[data-dose=side]','41,4')
    ui.snap('native-stand-reopened.png');ui.done('stand A/B, controls and archive replay')
    ui.click('Каталоги');ui.done('catalog page')
    ui.click('Реестр методов');ui.contains('main','Q-NACHI-INIT');ui.done('method registry')

def launch(exe,driver,output,profile,downloads):
    opts=Options();opts.use_webview=True;opts.binary_location=str(exe.resolve())
    opts.add_experimental_option('webviewOptions',{'userDataFolder':str(profile),'additionalBrowserArguments':['--use-angle=swiftshader','--enable-unsafe-swiftshader']})
    opts.add_experimental_option('prefs',{'download.default_directory':str(downloads),'download.prompt_for_download':False})
    service=Service(executable_path=str(driver.resolve()),service_args=['--verbose'],log_output=str(output/('msedgedriver-'+profile.name+'.log')))
    return webdriver.Edge(service=service,options=opts)

def main(exe,driver,output):
    if os.name!='nt' or os.environ.get('GITHUB_ACTIONS')!='true':raise RuntimeError('Native automation is CI-only')
    exe=exe.resolve();output=output.resolve();output.mkdir(parents=True,exist_ok=True)
    assert exe.is_file() and driver.is_file() and not processes(exe)
    with tempfile.TemporaryDirectory(prefix='tribolab-native-') as tmp:
        tmp=Path(tmp);downloads=tmp/'downloads';downloads.mkdir()
        d=None
        try:
            d=launch(exe,driver,output,tmp/'profile',downloads)
            caps=d.capabilities
            (output/'capabilities.json').write_text(json.dumps(caps,ensure_ascii=False,indent=2),encoding='utf-8')
            assert caps.get('browserName','').lower()=='webview2',caps
            ui=UI(d,output);ui.status('stdio')
            initial=processes(exe)
            assert any(x['Name']=='tribolab3d.exe' for x in initial) and any(x['Name']=='tribolab-engine.exe' for x in initial),initial
            (output/'installed-processes.json').write_text(json.dumps(initial,ensure_ascii=False,indent=2),encoding='utf-8')
            scenario(ui,downloads)
            app=next(x for x in initial if x['Name']=='tribolab3d.exe')
            graceful_close(app['ProcessId']);wait_exit(exe)
            ui.done('normal WM_CLOSE: application and sidecar both exit')
            try:d.quit()
            except Exception:pass
            d=launch(exe,driver,output,tmp/'profile-restart',downloads)
            ui=UI(d,output);ui.status('stdio');ui.click('Архив расчётов');ui.status('Архив расчётов загружен');ui.click('Открыть стенд');ui.contains('[data-dose=side]','41,4')
            ui.snap('native-restart.png')
            app=next(x for x in processes(exe) if x['Name']=='tribolab3d.exe')
            graceful_close(app['ProcessId']);wait_exit(exe)
            (output/'result.json').write_text(json.dumps({'status':'success','restart':True,'graceful_exit':True,'runtime':caps.get('browserVersion'),'software_renderer_requested':True,'physical_offline_amd_test':False},ensure_ascii=False,indent=2),encoding='utf-8')
        except Exception:
            if d:
                try:d.save_screenshot(str(output/'failure.png'));(output/'failure.html').write_text(d.page_source,encoding='utf-8')
                except Exception:pass
            raise
        finally:
            if d:
                try:d.quit()
                except Exception:pass
            for x in processes(exe):
                subprocess.run(['taskkill','/PID',str(x['ProcessId']),'/T','/F'],capture_output=True,timeout=20,check=False)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--exe',type=Path,required=True);p.add_argument('--driver',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    main(a.exe,a.driver,a.output)
