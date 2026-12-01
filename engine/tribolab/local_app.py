"""Offline BL1.2 diagnostic UI. Loopback only; not a production web service."""
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from secrets import token_urlsafe, compare_digest
from urllib.parse import urlsplit
from uuid import UUID
import webbrowser
import sys
from . import VERSION
from .protocol import canonical, parse
from .stand import APP_VERSION, StandInput, ProjectInput, ProjectStore, make_stand, check_stand

ASSETS = Path(__file__).with_name('static')
MIME = {'/':'text/html; charset=utf-8','/style.css':'text/css; charset=utf-8','/app.js':'text/javascript; charset=utf-8','/scene.js':'text/javascript; charset=utf-8'}
MAX_BODY = 256*1024

class LocalServer(ThreadingHTTPServer):
    daemon_threads = True
    def __init__(self, store, port=0):
        self.store = store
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
            if path in MIME:
                file=ASSETS/('index.html' if path=='/' else path[1:]); body=file.read_bytes()
                if path=='/': body=body.replace(b'__LOCAL_TOKEN__',self.server.token.encode('ascii'))
                self.response(200,body,MIME[path]); return
            if path=='/api/health': result={'app_version':APP_VERSION,'engine_version':VERSION,'level':'L1','geometry':'G1','offline':True}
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
        if path not in ('/api/run','/api/projects','/api/verify'):
            self.response(404,{'error':'Not found'}); return
        if self.headers.get_content_type()!='application/json' or self.headers.get('Transfer-Encoding'):
            self.response(415,{'error':'Expected application/json'}); return
        try:
            length=int(self.headers.get('Content-Length','-1'))
            if not 0<length<=MAX_BODY:
                self.response(413,{'error':'Body exceeds limit or missing'}); return
            self.connection.settimeout(10)
            data=parse(self.rfile.read(length)); canonical(data)
            if path=='/api/run': result=make_stand(StandInput.model_validate(data))
            elif path=='/api/verify': result=check_stand(data)
            else: result=self.server.store.save(ProjectInput.model_validate(data))
            self.response(201 if path=='/api/projects' else 200,result)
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
    args=p.parse_args()
    with LocalServer(ProjectStore(args.db),args.port) as server:
        print(f'TriboLab {APP_VERSION}: {server.url}',flush=True)
        print(f'Local DB: {server.store.path}',flush=True)
        if not args.no_browser: webbrowser.open(server.url)
        try: server.serve_forever()
        except KeyboardInterrupt: pass

if __name__=='__main__': main()
