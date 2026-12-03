"""Source-browser local CAD transport, not an engineering geometry check."""
from http.client import HTTPConnection
from threading import Thread
from pathlib import Path
import pytest
from tribolab import local_app
from tribolab.stand import ProjectStore

@pytest.fixture
def local_cad_server(tmp_path,monkeypatch):
    root=tmp_path/'workspace'
    for name in ('mounted-cad','snl-range','other','open-dgbb/glb/60','open-dgbb/glb/62','open-dgbb/glb/63'):
        folder=root/name;folder.mkdir(parents=True)
        (folder/'A.glb').write_bytes(b'local test asset')
        (folder/'secret.txt').write_text('not a CAD asset')
    with (root/'snl-range'/'large.glb').open('wb') as f:
        f.truncate(local_app.CAD_ASSET_LIMIT+1)
    monkeypatch.setattr(local_app,'WORKSPACE',root)
    server=local_app.LocalServer(ProjectStore(tmp_path/'projects.sqlite3'))
    t=Thread(target=server.serve_forever,daemon=True);t.start()
    try:
        yield server
    finally:
        server.shutdown();server.server_close();t.join(timeout=5)

def get(server,path,headers=None):
    con=HTTPConnection('127.0.0.1',server.server_port,timeout=10)
    try:
        con.request('GET',path,headers=headers or {})
        r=con.getresponse()
        return r.status,r.getheader('Content-Type'),r.read()
    finally:con.close()

@pytest.mark.parametrize('folder',['mounted-cad','snl-range','open-dgbb/glb/60','open-dgbb/glb/62','open-dgbb/glb/63'])
def test_local_binary_only(local_cad_server,folder):
    status,mime,data=get(local_cad_server,f'/workspace/{folder}/A.glb')
    assert (status,mime,data)==(200,'model/gltf-binary',b'local test asset')

@pytest.mark.parametrize('path',[
    '/workspace/other/A.glb','/workspace/snl-range/no.glb',
    '/workspace/snl-range/secret.txt','/workspace/mounted-cad/../other/A.glb',
    '/workspace/mounted-cad/%2e%2e%2fother%2fA.glb',
    '/workspace/mounted-cad/sub/A.glb','/workspace/snl-range/large.glb',
    '/workspace/open-dgbb/glb/64/A.glb','/workspace/open-dgbb/glb/60/../62/A.glb','/workspace/open-dgbb/glb/60/secret.txt'])
def test_no_arbitrary_file(local_cad_server,path):
    assert get(local_cad_server,path)[0]==404

def test_local_origin_guard_kept(local_cad_server):
    assert get(local_cad_server,'/workspace/snl-range/A.glb',{'Origin':'https://example.invalid'})[0]==403
