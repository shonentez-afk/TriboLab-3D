"""Offline BL1.2 diagnostic UI. Loopback only; not a production web service."""
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from secrets import token_urlsafe, compare_digest
from urllib.parse import urlsplit
from uuid import UUID
import webbrowser
import sys
import re
from threading import Thread
from . import VERSION
from .protocol import canonical, parse
from .stand import APP_VERSION, StandInput, ProjectInput, ProjectStore, make_stand, check_stand
from .multicalc import REV, METHODS, MultiInput, make_report, verify_report
from .method_preview import method_preview
from .quick_methods import quick_specs, calculate_quick
from .nke_domain import suggest_series
from .engineering_store import EngineeringStore, SaveReport, SaveCatalog, CatalogBundle
from .desktop import RawImport
from .workspace import SweepRequest,CalendarRequest,sweep,calendar,StudyImport,import_study
from .export_xlsx import report_xlsx
from .export_pdf import report_pdf
from .project_bundle import ProjectPack,ProjectImport,pack_project,open_project
from .backup import BackupService,BackupImport,BackupMerge
from .draft_store import DraftStore
from .quick_draft_store import QuickDraftStore
from .source_charts import SourceChartStore
from .grease_observations import GreaseObservationStore
from .grease_fits import GreaseFitStore
from .grease_cycles import GreaseCycleStore
from .grease_l1_report import GreaseL1Store
from .grease_penetration import GreasePenStore

ASSETS = Path(__file__).with_name('static')
WORKSPACE = Path(__file__).with_name('workspace')
MIME = {'/':'text/html; charset=utf-8','/style.css':'text/css; charset=utf-8','/app.js':'text/javascript; charset=utf-8','/scene.js':'text/javascript; charset=utf-8'}
MAX_BODY = 1024*1024
CAD_ASSET_LIMIT = 16*1024*1024
CAD_ASSET_ROUTE = re.compile(r'/workspace/(mounted-cad|snl-range|open-dgbb/glb/(?:60|62|63))/([A-Za-z0-9_-]+\.glb)')

class LocalServer(ThreadingHTTPServer):
    daemon_threads = True
    # Chromium can open several concurrent loopback connections for reads,
    # draft writes and previews. Avoid the default backlog of five; this is
    # not a substitute for reconciling an interrupted write.
    request_queue_size = 32
    @property
    def drafts(self):
        return DraftStore(self.draft_path)
    @property
    def quick_drafts(self):
        return QuickDraftStore(self.quick_draft_path)
    def __init__(self, store, port=0):
        self.store = store
        self.engineering = EngineeringStore(store.path.with_name(store.path.stem+"-engineering.sqlite3"))
        self.backup = BackupService(self.engineering,self.store)
        self.draft_path = store.path.with_name(store.path.stem+'-drafts.sqlite3')
        self.quick_draft_path = store.path.with_name(store.path.stem+'-quick-drafts.sqlite3')
        self.source_charts=SourceChartStore(store.path.with_name(store.path.stem+'-source-charts'))
        self.token = token_urlsafe(32)
        super().__init__(('127.0.0.1',port), Handler)
        self.host = f'127.0.0.1:{self.server_port}'
        self.url = f'http://{self.host}'

class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass
    def response(self, status, payload, content_type='application/json; charset=utf-8'):
        body = canonical(payload) if isinstance(payload,(dict,list)) else payload
        self.send_response(status)
        self.send_header('Content-Type',content_type)
        self.send_header('Content-Length',str(len(body)))
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('X-Frame-Options','DENY')
        self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        self.end_headers(); self.wfile.write(body)
    def authorize(self, api=False):
        if self.headers.get('Host') != self.server.host or self.headers.get('Origin') not in (None,self.server.url):
            self.response(403,{'error':'Host or Origin not allowed'}); return False
        if api:
            token=self.headers.get('X-Tribolab-Token','')
            if not token.isascii() or not compare_digest(token,self.server.token):
                self.response(403,{'error':'Local session token required'}); return False
        return True
    def do_GET(self):
        path=urlsplit(self.path).path
        if not self.authorize(path.startswith('/api/')): return
        try:
            if path in ('/workspace','/workspace/'):
                if not (WORKSPACE/'index.html').is_file():
                    self.response(503,{'error':'Workspace frontend is not built'}); return
                self.response(200,(WORKSPACE/'index.html').read_bytes().replace(b'__LOCAL_TOKEN__',self.server.token.encode('ascii')),'text/html; charset=utf-8'); return
            if re.fullmatch(r'/workspace/assets/[A-Za-z0-9_.-]+\.(js|css)',path):
                file=WORKSPACE/'assets'/path.rsplit('/',1)[1]
                if not file.is_file(): self.response(404,{'error':'Asset not found'}); return
                self.response(200,file.read_bytes(),'text/javascript; charset=utf-8' if file.suffix=='.js' else 'text/css; charset=utf-8'); return
            cad = CAD_ASSET_ROUTE.fullmatch(path)
            if cad:
                # Read only packaged local assets. No request-derived directories,
                # traversal, symbolic links, network endpoints or arbitrary paths.
                directory=WORKSPACE/cad.group(1)
                file=directory/cad.group(2)
                if (directory.is_symlink() or file.is_symlink() or
                    not file.is_file() or file.resolve().parent!=directory.resolve() or
                    not file.resolve().is_relative_to(WORKSPACE.resolve()) or
                    not 0<file.stat().st_size<=CAD_ASSET_LIMIT):
                    self.response(404,{'error':'CAD asset not found'}); return
                self.response(200,file.read_bytes(),'model/gltf-binary'); return
            if path in MIME:
                file=ASSETS/('index.html' if path=='/' else path[1:]); body=file.read_bytes()
                if path=='/': body=body.replace(b'__LOCAL_TOKEN__',self.server.token.encode('ascii'))
                self.response(200,body,MIME[path]); return
            if path=='/api/draft-recovery': result=self.server.drafts.dispatch('draft.recovery.get',{})
            elif path=='/api/quick-draft-recovery': result=self.server.quick_drafts.dispatch('quick.draft.recovery.get',{})
            elif path=='/api/draft-list': result=self.server.drafts.dispatch('draft.list',{})
            elif path=='/api/grease-pen-list':result=GreasePenStore(self.server.engineering).dispatch('grease.pen.list',{})
            elif path=='/api/grease-l1-list':result=GreaseL1Store(self.server.engineering).dispatch('grease.l1.list',{})
            elif path=='/api/grease-cycle-list':result=GreaseCycleStore(self.server.engineering).dispatch('grease.cycle.list',{})
            elif path=='/api/grease-study-list':result=GreaseObservationStore(self.server.engineering).dispatch('grease.study.list',{})
            elif path=='/api/methods': result=list(METHODS.values())
            elif path=='/api/catalog': result=self.server.engineering.catalog()
            elif path=='/api/catalog-export': result=self.server.engineering.export_catalog()
            elif path=='/api/calculations': result=self.server.engineering.list()
            elif path.startswith('/api/calculations/'):
                result=self.server.engineering.load(str(UUID(path.split('/')[-1])))
            elif path=='/api/health': result={'app_version':APP_VERSION,'engine_version':VERSION,'level':'L1','geometry':'G1','offline':True}
            elif path=='/api/projects': result=self.server.store.list()
            elif path.startswith('/api/projects/'):
                pid=str(UUID(path.split('/')[-1])); result=self.server.store.load(pid)
            else: self.response(404,{'error':'Not found'}); return
            self.response(200,result)
        except KeyError:
            self.response(404,{'error':'Project not found'})
        except (ValueError,TypeError,OverflowError,UnicodeError,RecursionError) as e:
            self.response(400,{'error':str(e)[:800]})
        except Exception:
            self.response(500,{'error':'Local storage or server failure'})
    def do_POST(self):
        path=urlsplit(self.path).path
        if not self.authorize(True): return
        if path not in ('/api/run','/api/projects','/api/verify','/api/calculate','/api/calculations','/api/calc-verify','/api/catalog','/api/calc-import','/api/stand-import','/api/catalog-import','/api/report-sweep','/api/plan-calendar','/api/study-import','/api/report-xlsx','/api/project-pack','/api/project-import','/api/backup-export','/api/backup-preview','/api/backup-merge','/api/report-pdf','/api/draft-recovery','/api/draft-checkpoint','/api/draft-load','/api/draft-pack','/api/draft-import','/api/quick-draft-recovery','/api/quick-draft-pack','/api/quick-draft-planning-preview','/api/method-preview','/api/quick-specs','/api/quick-calculate','/api/nke-suggest','/api/source-chart-get','/api/source-chart-save','/api/source-chart-fetch','/api/source-chart-remove','/api/source-chart-status','/api/grease-study-save','/api/grease-study-load','/api/grease-study-inspect','/api/grease-fit-save','/api/grease-fit-find','/api/grease-fit-load','/api/grease-cycle-save','/api/grease-cycle-load','/api/grease-cycle-inspect','/api/grease-l1-prepare','/api/grease-l1-save','/api/grease-l1-load','/api/grease-l1-inspect','/api/grease-pen-save','/api/grease-pen-load','/api/grease-pen-inspect'):
            self.response(404,{'error':'Not found'}); return
        if self.headers.get_content_type()!='application/json' or self.headers.get('Transfer-Encoding'):
            self.response(415,{'error':'Expected application/json'}); return
        try:
            length=int(self.headers.get('Content-Length','-1'))
            limit=256*1024 if path in ('/api/run','/api/projects','/api/verify') else MAX_BODY
            if not 0<length<=limit:
                self.response(413,{'error':'Body exceeds limit or missing'}); return
            self.connection.settimeout(10)
            data=parse(self.rfile.read(length)); canonical(data)
            draft_routes={'/api/draft-recovery':'draft.recovery.put','/api/draft-checkpoint':'draft.checkpoint','/api/draft-load':'draft.load','/api/draft-pack':'draft.pack','/api/draft-import':'draft.import'}
            if path.startswith('/api/grease-pen-'):result=GreasePenStore(self.server.engineering).dispatch('grease.pen.'+path.rsplit('-',1)[1],data)
            elif path.startswith('/api/grease-l1-'):result=GreaseL1Store(self.server.engineering).dispatch('grease.l1.'+path.rsplit('-',1)[1],data)
            elif path.startswith('/api/grease-cycle-'):result=GreaseCycleStore(self.server.engineering).dispatch('grease.cycle.'+path.rsplit('-',1)[1],data)
            elif path.startswith('/api/grease-fit-'):result=GreaseFitStore(self.server.engineering).dispatch('grease.fit.'+path.rsplit('-',1)[1],data)
            elif path.startswith('/api/grease-study-'):result=GreaseObservationStore(self.server.engineering).dispatch('grease.study.'+path.rsplit('-',1)[1],data)
            elif path.startswith('/api/source-chart-'):result=self.server.source_charts.dispatch('source.chart.'+path.rsplit('-',1)[1],data)
            elif path in draft_routes:result=self.server.drafts.dispatch(draft_routes[path],data)
            elif path=='/api/quick-draft-recovery':result=self.server.quick_drafts.dispatch('quick.draft.recovery.put',data)
            elif path=='/api/quick-draft-pack':result=self.server.quick_drafts.dispatch('quick.draft.pack',data)
            elif path=='/api/quick-draft-planning-preview':result=self.server.quick_drafts.dispatch('quick.draft.planning.preview',data)
            elif path=='/api/run': result=make_stand(StandInput.model_validate(data))
            elif path=='/api/verify': result=check_stand(data)
            elif path=='/api/projects': result=self.server.store.save(ProjectInput.model_validate(data))
            elif path=='/api/method-preview': result=method_preview(data)
            elif path=='/api/quick-specs':
                if data:raise ValueError('This operation accepts no parameters')
                result=quick_specs()
            elif path=='/api/quick-calculate': result=calculate_quick(data)
            elif path=='/api/nke-suggest': result=suggest_series(data)
            elif path=='/api/calculate': result=make_report(MultiInput.model_validate(data))
            elif path=='/api/report-sweep': result=sweep(SweepRequest.model_validate(data))
            elif path=='/api/plan-calendar': result=calendar(CalendarRequest.model_validate(data))
            elif path=='/api/backup-export':
                if data:raise ValueError('Backup export accepts no parameters')
                result=self.server.backup.export()
            elif path=='/api/backup-preview': result=self.server.backup.preview(BackupImport.model_validate(data))
            elif path=='/api/backup-merge': result=self.server.backup.merge(BackupMerge.model_validate(data))
            elif path=='/api/project-pack': result=pack_project(ProjectPack.model_validate(data))
            elif path=='/api/project-import': result=open_project(ProjectImport.model_validate(data))
            elif path=='/api/study-import': result=import_study(StudyImport.model_validate(data))
            elif path=='/api/report-xlsx': result=report_xlsx(data)
            elif path=='/api/report-pdf': result=report_pdf(data)
            elif path=='/api/calc-verify': result=verify_report(data)
            elif path=='/api/calc-import': result=verify_report(parse(RawImport.model_validate(data).raw.encode('utf-8')))
            elif path=='/api/catalog-import': result=self.server.engineering.import_catalog(CatalogBundle.model_validate(parse(RawImport.model_validate(data).raw.encode('utf-8'))))
            elif path=='/api/stand-import': result=check_stand(parse(RawImport.model_validate(data).raw.encode('utf-8')))
            elif path=='/api/calculations': result=self.server.engineering.save(SaveReport.model_validate(data))
            else: result=self.server.engineering.save_catalog(SaveCatalog.model_validate(data))
            self.response(201 if path in ('/api/projects','/api/calculations','/api/catalog') else 200,result)
        except (ValueError,TypeError,OverflowError,UnicodeError,RecursionError,TimeoutError) as e:
            self.response(400,{'error':str(e)[:800]})
        except Exception:
            self.response(500,{'error':'Local storage or calculation failure'})

def main():
    # PyInstaller isolates interpreter options; PYTHONUTF8 in the parent does
    # not guarantee a UTF-8 redirected console on Windows.
    for stream in (sys.stdout, sys.stderr):
        if stream is not None and hasattr(stream, 'reconfigure'):
            stream.reconfigure(encoding='utf-8', errors='backslashreplace')
    p=argparse.ArgumentParser(description='TriboLab 3D local training stand (requires Python)')
    p.add_argument('--db',type=Path,default=Path.home()/'.tribolab3d'/'projects.sqlite3')
    p.add_argument('--port',type=int,default=0)
    p.add_argument('--no-browser',action='store_true')
    p.add_argument('--managed',action='store_true',help='Exit when the desktop parent closes stdin')
    p.add_argument('--workspace',action='store_true',help='Open the P2 frontend when built')
    args=p.parse_args()
    with LocalServer(ProjectStore(args.db),args.port) as server:
        print(f'TriboLab {APP_VERSION}: {server.url}',flush=True)
        print(f'Local DB: {server.store.path}',flush=True)
        if args.managed:
            # Parent lifetime is represented by its open stdin pipe. EOF stops the worker.
            def watch_parent():
                try:
                    while sys.stdin.read(4096): pass
                finally: server.shutdown()
            Thread(target=watch_parent,daemon=True).start()
        if not args.no_browser: webbrowser.open(server.url+('/workspace/' if args.workspace else '/'))
        try: server.serve_forever()
        except KeyboardInterrupt: pass

if __name__=='__main__': main()
