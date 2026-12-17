"""Private, explicitly requested original source pages, separate from calculations.

No OEM PDF or image is distributed in the public repository. No network
requests on startup, method selection, calculations or cache reads.
No caller-supplied download URL, executable, filesystem path or PDF page.
A downloaded page is not automatically an engineering approval.
"""
import base64
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from PIL import Image, ImageOps

# PDF page numbers are one-based; physical catalogue page numbers may differ.
# Expected counts, where independently checked, detect changed PDF editions.
SNR = 'https://diago.sk/katalogy/SNR/new/Industrial%20catalouge/Industry%20General%20Catalogue.pdf'
SOURCES = {
    'ntn-11-2': ('https://www.ntnglobal.com/en/products/catalog/pdf/2203E_a11.pdf', 5, 7),
    'ntn-9-factors': ('https://www.ntnglobal.com/en/products/catalog/pdf/2203E_a09.pdf', 1, 2),
    'jtekt-12-2': ('https://www.jtekt.co.jp/products/bearing/en/support/bearing-knowledge/pdf/catb2001-8_a.pdf', 65, 84),
    'nachi-8-37': ('https://www.nachi.de/media/2001-07-02_brg_bearings-technical-information_bro_en_web.pdf', 260, 326),
    'snr-fb': (SNR, 96, None),
    'snr-c': (SNR, 97, None),
    'skf-b4-2': ('https://cdn.skfmediahub.skf.com/api/public/0901d196802809de/pdf_preview_medium/Rolling_bearings_-_17000_1_EN_pdf_preview_medium.pdf', 114, None),
    'skf-b4-table1': ('https://cdn.skfmediahub.skf.com/api/public/0901d196802809de/pdf_preview_medium/Rolling_bearings_-_17000_1_EN_pdf_preview_medium.pdf', 115, None),
    'skf-b4-table2': ('https://cdn.skfmediahub.skf.com/api/public/0901d196802809de/pdf_preview_medium/Rolling_bearings_-_17000_1_EN_pdf_preview_medium.pdf', 117, None),
    'nsk-11-2': ('https://www.nsk.com/content/dam/nsk/common/catalogs/ctrgPdf/bearings/e1103c_parta.pdf', 116, None),
    'schaeffler-tpi176': ('https://www.schaeffler.de/remotemedien/media/_shared_media/08_media_library/01_publications/schaeffler_2/tpi/downloads_8/tpi_176_de_en.pdf', 99, 228),
}
# The identical English TPI 176 edition (PDF page 99, printed page 97)
# is indexed on these official regional Schaeffler hosts. Only this
# exact path is eligible for fallback. All other source URLs stay fixed.
MIRROR_URLS = {
    'schaeffler-tpi176': (
        'https://www.schaeffler.us/remotemedien/media/_shared_media/08_media_library/01_publications/schaeffler_2/tpi/downloads_8/tpi_176_de_en.pdf',
        'https://www.schaeffler.co.uk/remotemedien/media/_shared_media/08_media_library/01_publications/schaeffler_2/tpi/downloads_8/tpi_176_de_en.pdf',
    ),
}
# Historical exact URLs remain valid for previously downloaded local pages.
# No arbitrary cross-host redirects or caller-supplied URLs are accepted.
PREVIOUS_URLS = {
    'jtekt-12-2': 'https://koyo.jtekt.co.jp/en/support/bearing-knowledge/pdf/catb2001-8_a.pdf',
    'schaeffler-tpi176': 'https://www.schaeffler.com/remotemedien/media/_shared_media/08_media_library/01_publications/schaeffler_2/tpi/downloads_8/tpi_176_de_en.pdf',
}
KNOWN = frozenset(SOURCES) | {'kluber-f10','skf-gpf','skf-precision','skf-precision-interval','stle-7-8'}
MAX_PDF = 64 * 1024 * 1024
MAX_JPEG = 600 * 1024
MAX_PIXELS = 16_000_000

class SameHostRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        old, new = urlsplit(req.full_url), urlsplit(newurl)
        if new.scheme != 'https' or new.hostname != old.hostname or new.username or new.password or new.port not in (None,443):
            raise ValueError('Источник перенаправил на другой адрес; откройте оригинал вручную.')
        return super().redirect_request(req, fp, code, msg, headers, newurl)

def download_pdf(url, target, deadline=None):
    # Fixed source catalogue only; no cookies, credentials, uploads or redirects to another host.
    if deadline is None:
        deadline=time.monotonic()+9
    try:
        remaining=deadline-time.monotonic()
        if remaining<=0:raise TimeoutError('download deadline')
        req=Request(url,headers={'User-Agent':'TriboLab3D source-page reader','Accept':'application/pdf'})
        with build_opener(SameHostRedirect()).open(req,timeout=min(4,remaining)) as res, target.open('wb') as out:
            size=0
            while True:
                if time.monotonic()>deadline: raise TimeoutError('download deadline')
                chunk=res.read(128*1024)
                if time.monotonic()>deadline: raise TimeoutError('download deadline')
                if not chunk:break
                size+=len(chunk)
                if size>MAX_PDF:raise ValueError('PDF превышает 64 МБ; используйте локальную страницу.')
                out.write(chunk)
        with target.open('rb') as src:
            if not src.read(5)==b'%PDF-':raise ValueError('Источник не вернул PDF.')
    except ValueError:raise
    except Exception as exc:
        kind=type(exc).__name__+(' '+str(exc.code) if isinstance(exc,HTTPError) else '')
        raise ValueError('Не удалось получить PDF каталога ('+kind+'). Проверьте сеть, откройте каталог или добавьте точную локальную страницу вручную.') from exc

def catalogue_urls(id, include_previous=False):
    urls=(SOURCES[id][0],*MIRROR_URLS.get(id,()))
    if include_previous and id in PREVIOUS_URLS:
        urls+=(PREVIOUS_URLS[id],)
    return urls

def download_catalogue(id,target):
    urls=catalogue_urls(id)
    if len(urls)==1:
        download_pdf(urls[0],target)
        return urls[0]
    # The fallback is one bounded operation, not a new independent full
    # timeout per host. A failed transfer must never become a cached page.
    end=time.monotonic()+12
    failures=[]
    for url in urls:
        now=time.monotonic()
        if now>=end:break
        target.unlink(missing_ok=True)
        try:
            download_pdf(url,target,deadline=min(end,now+6))
            return url
        except ValueError as exc:
            failures.append(urlsplit(url).hostname+': '+str(exc).split('. Проверьте',1)[0])
    target.unlink(missing_ok=True)
    raise ValueError('Не удалось получить оригинал TPI 176: '+'; '.join(failures)+'. Откройте каталог или добавьте точную локальную страницу вручную.')

# Windows 10/11 built-in WinRT PDF rasterizer. The child receives only
# temporary paths created here and an allowlisted numeric page index.
# No execution of PDF JavaScript; no new runtime packages.
WIN_RENDER = r"""
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null=[Windows.Storage.StorageFile,Windows.Storage,ContentType=WindowsRuntime]
$null=[Windows.Storage.FileAccessMode,Windows.Storage,ContentType=WindowsRuntime]
$null=[Windows.Storage.Streams.IRandomAccessStream,Windows.Storage.Streams,ContentType=WindowsRuntime]
$null=[Windows.Data.Pdf.PdfDocument,Windows.Data.Pdf,ContentType=WindowsRuntime]
$null=[Windows.Data.Pdf.PdfPageRenderOptions,Windows.Data.Pdf,ContentType=WindowsRuntime]
$methods=[System.WindowsRuntimeSystemExtensions].GetMethods()
$resultMethod=$methods | Where-Object {$_.Name -eq 'AsTask' -and $_.IsGenericMethodDefinition -and $_.GetParameters().Length -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation' + [char]96 + '1'} | Select-Object -First 1
$actionMethod=$methods | Where-Object {$_.Name -eq 'AsTask' -and -not $_.IsGenericMethod -and $_.GetParameters().Length -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncAction'} | Select-Object -First 1
if ($null -eq $resultMethod -or $null -eq $actionMethod) {throw 'WinRT async bridge unavailable'}
function AwaitResult($op,[Type]$type) {
 $task=$resultMethod.MakeGenericMethod($type).Invoke($null,@($op))
 $task.GetAwaiter().GetResult()
}
$source=AwaitResult ([Windows.Storage.StorageFile]::GetFileFromPathAsync($env:TRIBOLAB_SOURCE_PDF)) ([Windows.Storage.StorageFile])
$doc=AwaitResult ([Windows.Data.Pdf.PdfDocument]::LoadFromFileAsync($source)) ([Windows.Data.Pdf.PdfDocument])
$index=[int]$env:TRIBOLAB_SOURCE_PAGE
if ($index -lt 0 -or $index -ge $doc.PageCount) {throw 'PDF page not found'}
if ([int]$env:TRIBOLAB_SOURCE_COUNT -gt 0 -and $doc.PageCount -ne [int]$env:TRIBOLAB_SOURCE_COUNT) {throw 'PDF edition page count changed'}
$page=$doc.GetPage([uint32]$index)
$output=AwaitResult ([Windows.Storage.StorageFile]::GetFileFromPathAsync($env:TRIBOLAB_SOURCE_IMAGE)) ([Windows.Storage.StorageFile])
$stream=AwaitResult ($output.OpenAsync([Windows.Storage.FileAccessMode]::ReadWrite)) ([Windows.Storage.Streams.IRandomAccessStream])
try {
 $options=New-Object Windows.Data.Pdf.PdfPageRenderOptions
 $long=[Math]::Max($page.Size.Width,$page.Size.Height)
 if ($long -le 0) {throw 'Invalid PDF dimensions'}
 $options.DestinationWidth=[uint32][Math]::Max(1,[Math]::Round(2600*$page.Size.Width/$long))
 $options.DestinationHeight=[uint32][Math]::Max(1,[Math]::Round(2600*$page.Size.Height/$long))
 $action=$page.RenderToStreamAsync($stream,$options)
 $task=$actionMethod.Invoke($null,@($action))
 $task.GetAwaiter().GetResult()
} finally { $stream.Dispose();$page.Dispose() }
Write-Output $doc.PageCount
"""

def render_pdf(pdf, page, expected_count, target):
    try:
        if sys.platform=='win32':
            system=Path(os.environ.get('SystemRoot',r'C:\Windows'))
            exe=system/'System32'/'WindowsPowerShell'/'v1.0'/'powershell.exe'
            target.touch()
            env={**os.environ,'TRIBOLAB_SOURCE_PDF':str(pdf.resolve()),'TRIBOLAB_SOURCE_IMAGE':str(target.resolve()),
                 'TRIBOLAB_SOURCE_PAGE':str(page-1),'TRIBOLAB_SOURCE_COUNT':str(expected_count or 0)}
            encoded=base64.b64encode(WIN_RENDER.encode('utf-16-le')).decode('ascii')
            result=subprocess.run([str(exe),'-NoLogo','-NoProfile','-NonInteractive','-EncodedCommand',encoded],
                                  env=env,capture_output=True,timeout=13,check=True,creationflags=0x08000000)
            count=int(result.stdout.decode('utf-8','replace').strip().splitlines()[-1])
        else:
            tool=shutil.which('pdftoppm')
            info=shutil.which('pdfinfo')
            if not tool or not info:raise ValueError('PDF-рендерер недоступен. Добавьте локальное изображение.')
            meta=subprocess.run([info,str(pdf)],capture_output=True,timeout=3,check=True,text=True,env={**os.environ,'LC_ALL':'C'}).stdout
            count=int(next(x.split(':',1)[1] for x in meta.splitlines() if x.startswith('Pages:')))
            if not 1<=page<=count or (expected_count and count!=expected_count):
                raise ValueError('Номер страницы или редакция PDF не совпадает.')
            prefix=target.with_suffix('')
            subprocess.run([tool,'-f',str(page),'-l',str(page),'-scale-to','2600','-png','-singlefile',str(pdf),str(prefix)],
                           capture_output=True,timeout=10,check=True)
            generated=prefix.with_suffix('.png')
            if generated!=target:generated.replace(target)
        if not 1<=page<=count or (expected_count and count!=expected_count):raise ValueError('Номер страницы или редакция PDF не совпадает.')
        return count
    except ValueError:raise
    except Exception as exc:raise ValueError('Не удалось отобразить страницу PDF. Проверьте документ или добавьте локальное изображение.') from exc

def jpeg_image(raw):
    try:
        with Image.open(io.BytesIO(raw)) as im:
            if im.format not in ('JPEG','PNG','WEBP','BMP','TIFF') or im.width*im.height>MAX_PIXELS or min(im.size)<2:
                raise ValueError('Недопустимый формат или размер изображения.')
            im=ImageOps.exif_transpose(im).convert('RGB')
            im.thumbnail((2600,2600))
            for q in (92,86,78,68,55):
                out=io.BytesIO();im.save(out,format='JPEG',quality=q,subsampling=0,optimize=True)
                if out.tell()<=MAX_JPEG:return out.getvalue(),im.size
        raise ValueError('Страница превышает допустимый размер изображения.')
    except ValueError:raise
    except Exception as exc:raise ValueError('Не удалось прочитать изображение страницы.') from exc

class SourceChartStore:
    def __init__(self,root,seed=None):
        self.root=Path(root)
        self.seed=Path(seed) if seed is not None else None
    def path(self,id):
        if not isinstance(id,str) or id not in KNOWN:raise ValueError('Неизвестная диаграмма.')
        return self.root/(id+'.json')
    def get(self,id):
        path=self.path(id);src=SOURCES.get(id)
        base={'id':id,'can_fetch':src is not None,'source_url':src[0] if src else None,'page':src[1] if src else None}
        bundled=False
        if not path.is_file():
            if self.seed is None or not (self.seed/path.name).is_file():
                return {**base,'available':False,'bundled':False}
            path=self.seed/path.name;bundled=True
        try:
            if path.stat().st_size>MAX_JPEG*2:raise ValueError('Cache too large')
            row=json.loads(path.read_text(encoding='utf-8'))
            raw=base64.b64decode(row['image'],validate=True)
            if row['id']!=id or len(raw)>MAX_JPEG or hashlib.sha256(raw).hexdigest()!=row['image_sha256']:
                raise ValueError('Cache mismatch')
            if row.get('origin')=='catalog_download' and (not src or row.get('pdf_url') not in catalogue_urls(id,include_previous=True) or row.get('pdf_page')!=src[1] or (src[2] is not None and row.get('pdf_pages')!=src[2])):
                raise ValueError('Source catalogue changed')
            if bundled and row.get('origin')!='local_catalog':
                raise ValueError('Unapproved seed record')
            return {**base,**row,'available':True,'bundled':bundled}
        except (OSError,ValueError,TypeError,KeyError):
            return {**base,'available':False,'bundled':False,'warning':'Локальная страница повреждена или источник изменён; загрузите её повторно.'}
    def status(self):
        # No image bytes in aggregate RPC; never touches the network.
        order=list(SOURCES)+sorted(KNOWN-set(SOURCES))
        return [{k:v for k,v in self.get(id).items() if k!='image'} for id in order]
    def store(self,id,raw,origin,name,**extra):
        path=self.path(id);jpeg,size=jpeg_image(raw)
        row={'id':id,'image':base64.b64encode(jpeg).decode('ascii'),'image_sha256':hashlib.sha256(jpeg).hexdigest(),
             'width':size[0],'height':size[1],'origin':origin,'name':name[:200],**extra}
        self.root.mkdir(parents=True,exist_ok=True)
        with tempfile.NamedTemporaryFile(mode='w',encoding='utf-8',dir=self.root,delete=False) as tmp:
            tmp_path=Path(tmp.name)
            json.dump(row,tmp,ensure_ascii=False,separators=(',',':'))
        try:os.replace(tmp_path,path)
        finally:tmp_path.unlink(missing_ok=True)
        return self.get(id)
    def fetch(self,id):
        self.path(id)
        src=SOURCES.get(id)
        if not src:raise ValueError('Для этой кривой нужен оригинал точного изделия или смазки.')
        url,page,count=src
        with tempfile.TemporaryDirectory(prefix='tribolab-source-') as tmp:
            pdf=Path(tmp)/'source.pdf';png=Path(tmp)/'page.png'
            url=download_catalogue(id,pdf)
            actual_count=render_pdf(pdf,page,count,png)
            with pdf.open('rb') as source:sha=hashlib.file_digest(source,'sha256').hexdigest()
            return self.store(id,png.read_bytes(),'catalog_download','PDF, страница '+str(page),
                              pdf_url=url,pdf_page=page,pdf_pages=actual_count,pdf_sha256=sha)
    def dispatch(self,method,params):
        if not isinstance(params,dict):raise ValueError('Неверные параметры.')
        if method=='source.chart.status':
            if params:raise ValueError('Операция не принимает параметры.')
            return self.status()
        id=params.get('id');path=self.path(id)
        if method=='source.chart.save':
            if set(params)!={'id','image','name'} or not isinstance(params['name'],str) or not isinstance(params['image'],str) or len(params['image'])>MAX_JPEG*4//3+8:
                raise ValueError('Некорректная локальная страница.')
            try:raw=base64.b64decode(params['image'],validate=True)
            except Exception as exc:raise ValueError('Некорректное изображение.') from exc
            return self.store(id,raw,'user_page',params['name'])
        if set(params)!={'id'}:raise ValueError('Только идентификатор диаграммы.')
        if method=='source.chart.get':return self.get(id)
        if method=='source.chart.fetch':return self.fetch(id)
        if method=='source.chart.remove':
            path.unlink(missing_ok=True);return self.get(id)
        raise ValueError('Неизвестная операция.')
