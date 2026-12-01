"""Functional pass 1: stand, persistence and loopback HTTP guards."""
import json
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from threading import Thread
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from http.client import HTTPConnection
import pytest
from tribolab.protocol import canonical
from tribolab.stand import StandInput, ProjectInput, ProjectStore, make_stand, check_stand
from tribolab.local_app import LocalServer

@pytest.mark.parametrize('D,B,d,side,ring',[(180.,46.,100.,41.4,16.56),(62.,16.,30.,4.96,1.984),(110.,28.,60.,15.4,6.16),(90.,20.,50.,9.,3.6)])
def test_reference_doses(D,B,d,side,ring):
    s=make_stand(StandInput(outer_mm=D,width_mm=B,bore_mm=d))
    assert s['cases']['side']['result']['dose']['value']==pytest.approx(side)
    assert s['cases']['ring']['result']['dose']['value']==pytest.approx(ring)
    assert check_stand(s)==s


def test_training_fill_and_temperature():
    a=make_stand(StandInput()); b=make_stand(StandInput(temperature_c=95.,rpm=1200.))
    assert a['cases']==b['cases'] and a['sha256']!=b['sha256']
    assert a['cases']['side']['result']['fill']['requested_fill_percent']==pytest.approx(56.3333333333)
    assert a['cases']['ring']['result']['fill']['requested_fill_percent']==pytest.approx(42.5333333333)
    assert a['geometry_level']=='G1_schematic'


def test_overflow_is_recorded():
    a=make_stand(StandInput(capacity_cm3=50.))['cases']['side']['result']['fill']
    assert a['total_mass_g']==pytest.approx(101.4)
    assert a['overflow_cm3']==pytest.approx(101.4/.9-50)
    assert a['requested_fill_percent']>100

@pytest.mark.parametrize('kwargs', [{'serviceable':False},{'open_bearing':False}])
def test_not_serviceable(kwargs):
    s=make_stand(StandInput(**kwargs))
    assert all(v['result']['status']=='out_of_domain' and v['result']['dose'] is None for v in s['cases'].values())


def test_disabled_path():
    s=make_stand(StandInput(ring_possible=False)); assert s['cases']['ring']['result']['dose'] is None
    assert s['cases']['side']['result']['status']=='conditional'

@pytest.mark.parametrize('kwargs',[{'bore_mm':180.},{'width_mm':0.},{'density_g_cm3':0.},{'capacity_cm3':0.},{'temperature_c':float('nan')},{'rpm':-1.},{'rpm':True}])
def test_invalid_inputs(kwargs):
    with pytest.raises(ValueError): StandInput(**kwargs)


def test_recomputed_hash_tamper():
    s=make_stand(StandInput()); s['cases']['side']['result']['dose']['value']=1.
    s['sha256']=sha256(canonical({k:v for k,v in s.items() if k!='sha256'})).hexdigest()
    with pytest.raises(ValueError): check_stand(s)


def test_persistent_store(tmp_path):
    path=tmp_path/'кириллица'/'db.sqlite3'; store=ProjectStore(path); s=make_stand(StandInput())
    p=store.save(ProjectInput(name='Испытание 22220',stand=s))
    again=ProjectStore(path); assert again.load(p['id'])['stand']==s
    assert again.list()[0]['digest']==s['sha256']
    with pytest.raises(KeyError): again.load('does-not-exist')
    with pytest.raises(ValueError): again.save(ProjectInput(name='   ',stand=s))
    with ThreadPoolExecutor(max_workers=4) as e:
        rows=list(e.map(lambda i: again.save(ProjectInput(name=f'run {i}',stand=s)),range(8)))
    assert len({x['id'] for x in rows})==8 and len(again.list())==9
    with again.connect() as c: c.execute('UPDATE projects SET digest=? WHERE id=?',('bad',p['id']))
    with pytest.raises(ValueError): again.load(p['id'])


@pytest.fixture
def server(tmp_path):
    with LocalServer(ProjectStore(tmp_path/'db.sqlite3')) as s:
        t=Thread(target=s.serve_forever,daemon=True);t.start()
        yield s
        s.shutdown();t.join(timeout=3)


def http(s,path,data=None,headers=None,raw=None):
    h={'X-Tribolab-Token':s.token,'Content-Type':'application/json'}
    if headers: h.update(headers)
    b=raw if raw is not None else (json.dumps(data).encode() if data is not None else None)
    try:
        with urlopen(Request(s.url+path,data=b,headers=h),timeout=10) as r:
            return r.status,r.read(),r.headers
    except HTTPError as e: return e.code,e.read(),e.headers


def test_http_full_roundtrip(server):
    c,b,h=http(server,'/');assert c==200 and server.token.encode() in b
    assert 'no-store'==h['Cache-Control'] and 'frame-ancestors' in h['Content-Security-Policy']
    assert http(server,'/scene.js')[0]==200
    c,b,_=http(server,'/api/run',{});assert c==200; s=json.loads(b)
    c,b,_=http(server,'/api/projects',{'name':'AB','stand':s});assert c==201; row=json.loads(b)
    assert json.loads(http(server,'/api/projects/'+row['id'])[1])['stand']==s
    assert http(server,'/api/verify',s)[0]==200
    assert len(json.loads(http(server,'/api/projects')[1]))==1
    assert http(server,'/api/run',{'outer_mm':1})[0]==400


def test_http_guards(server):
    assert http(server,'/api/health',headers={'X-Tribolab-Token':'wrong'})[0]==403
    assert http(server,'/api/health',headers={'Origin':'https://example.com'})[0]==403
    assert http(server,'/',headers={'Host':'evil.example'})[0]==403
    assert http(server,'/api/run',raw=b'{"rpm":1,"rpm":2}')[0]==400
    assert http(server,'/api/run',raw=b'{"rpm":NaN}')[0]==400
    # Oversized declared length must be rejected before the body is read.
    # Do not race a large send against the deliberate early TCP close
    # (Windows may reset unread data instead of delivering the response).
    c=HTTPConnection('127.0.0.1',server.server_port,timeout=5)
    try:
        c.putrequest('POST','/api/run')
        c.putheader('X-Tribolab-Token',server.token)
        c.putheader('Content-Type','application/json')
        c.putheader('Content-Length',str(256*1024+1))
        c.endheaders()  # headers only, no oversized body
        r=c.getresponse()
        assert r.status==413 and b'Body exceeds limit' in r.read()
    finally:c.close()
    assert http(server,'/api/run',{},headers={'Content-Type':'text/plain'})[0]==415
    assert http(server,'/not-found')[0]==404

@pytest.mark.parametrize('path,limit',[('/api/run',256*1024),('/api/calculate',1024*1024)])
def test_http_size_limit_before_body_and_recovery(server,path,limit):
    for length in (limit+1,0,10**20):
        c=HTTPConnection('127.0.0.1',server.server_port,timeout=5)
        try:
            c.putrequest('POST',path)
            c.putheader('X-Tribolab-Token',server.token)
            c.putheader('Content-Type','application/json')
            c.putheader('Content-Length',str(length))
            c.endheaders()
            r=c.getresponse()
            assert r.status==413 and b'Body exceeds limit' in r.read()
        finally:c.close()
    # Exact legacy limit, with valid JSON followed by legal whitespace.
    # This proves the guard still accepts permitted bytes, not just errors.
    assert http(server,'/api/run',raw=b'{}'+b' '*(256*1024-2))[0]==200
    assert http(server,'/api/health')[0]==200


def javascript_numbers(v):
    """JSON.stringify emits 60 rather than 60.0 for integer-valued numbers."""
    if isinstance(v, dict):
        return {k: javascript_numbers(x) for k, x in v.items()}
    if isinstance(v, list):
        return [javascript_numbers(x) for x in v]
    if type(v) is float and v.is_integer():
        return int(v)
    return v


def test_js_roundtrip_snapshot_and_http(server):
    original = make_stand(StandInput())
    transported = javascript_numbers(original)
    assert canonical(transported) != canonical(original)
    assert check_stand(transported) == original
    assert http(server, '/api/verify', transported)[0] == 200
    code, body, _ = http(server, '/api/projects', {'name': 'JS roundtrip', 'stand': transported})
    assert code == 201
    assert json.loads(http(server, '/api/projects/' + json.loads(body)['id'])[1])['stand'] == original


def test_js_numeric_equivalence_does_not_allow_boolean_or_modified_hash():
    s = javascript_numbers(make_stand(StandInput()))
    s['cases']['side']['result']['fill']['initial_mass_g'] = True
    with pytest.raises(ValueError):
        check_stand(s)
    s = javascript_numbers(make_stand(StandInput()))
    s['sha256'] = '0' * 64
    with pytest.raises(ValueError):
        check_stand(s)


def test_console_legacy_encoding_cyrillic_path(tmp_path):
    import os
    import re
    import subprocess
    import sys
    from queue import Queue
    db = tmp_path / 'кириллица' / 'db.sqlite3'
    env = os.environ.copy()
    env.update(PYTHONUTF8='0', PYTHONIOENCODING='cp1252:strict', PYTHONPATH=str(__import__('pathlib').Path(__file__).resolve().parents[1] / 'engine'))
    proc = subprocess.Popen([sys.executable, '-m', 'tribolab.local_app', '--db', str(db), '--no-browser'],
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', env=env)
    q = Queue()
    def collect():
        for line in proc.stdout:
            q.put(line)
    reader = Thread(target=collect, daemon=True); reader.start()
    try:
        line = q.get(timeout=15)
        url = re.search(r'http://127\.0\.0\.1:\d+', line).group(0)
        assert 'кириллица' in q.get(timeout=15)
        with urlopen(url, timeout=5) as r:
            assert r.status == 200 and b'TriboLab' in r.read()
        assert proc.poll() is None
    finally:
        proc.terminate()
        try: proc.wait(timeout=5)
        except subprocess.TimeoutExpired: proc.kill(); proc.wait()
        reader.join(timeout=3)
