from copy import deepcopy
from datetime import datetime,timezone
from hashlib import sha256
from pathlib import Path
from base64 import b64encode
import gzip
import json
from uuid import uuid4
import pytest
from tribolab.desktop import DesktopService
from tribolab.multicalc import BEARINGS
from tribolab.protocol import canonical
from tribolab.stand import StandInput,make_stand
from tribolab.backup import SCHEMA,unpack
from test_workspace import report

def filled(root):
    svc=DesktopService(root)
    old=json.loads((Path(__file__).parent/'fixtures/p2_dev3_reference.json').read_text(encoding='utf-8'))
    svc.dispatch('report.save',{'name':'Исторический паспорт','report':old})
    svc.dispatch('report.save',{'name':'Новая оценка','report':report('T-NKE-LIFE',{'series':'spherical:222'})})
    svc.dispatch('stand.save',{'name':'Стенд','stand':make_stand(StandInput())})
    svc.dispatch('catalog.save',{'kind':'bearing','data':BEARINGS[0]})
    return svc

def raw(v):return canonical(v).decode('utf-8')
def merge(svc,v,confirmed=True,digest=None):
    return svc.dispatch('backup.merge',dict(raw=raw(v),expected_sha256=digest or v['sha256'],confirmed=confirmed))

def repack(rows):
    body=canonical(dict(schema=SCHEMA,tables=rows))
    return dict(schema=SCHEMA,codec='gzip+base64',sha256=sha256(body).hexdigest(),counts={k:len(v) for k,v in rows.items()},content_base64=b64encode(gzip.compress(body,mtime=0)).decode())

def test_backup_full_roundtrip_identity_and_no_duplicate(tmp_path):
    a=filled(tmp_path/'источник');b=DesktopService(tmp_path/'приёмник')
    out=a.dispatch('backup.export',{})
    assert out['counts']=={'calculations':2,'catalog':1,'projects':1}
    p=b.dispatch('backup.preview',{'raw':raw(out)})
    assert p['plan']['calculations']=={'add':2,'skip':0} and not b.engineering.list() and not b.stand.list()
    with pytest.raises(ValueError):merge(b,out,False)
    with pytest.raises(ValueError):merge(b,out,digest='0'*64)
    assert not b.engineering.list()
    assert merge(b,out)['plan']==p['plan']
    assert b.dispatch('backup.export',{})==out
    assert b.engineering.list()==a.engineering.list() and b.stand.list()==a.stand.list()
    assert merge(b,out)['plan']['calculations']=={'add':0,'skip':2}
    assert b.dispatch('backup.export',{})==out
    for r in a.engineering.list():assert a.engineering.load(r['id'])==b.engineering.load(r['id'])

def test_backup_tamper_conflict_and_atomic_failure(tmp_path):
    a=filled(tmp_path/'source');b=filled(tmp_path/'target')
    out=a.dispatch('backup.export',{});before=b.dispatch('backup.export',{})
    bad=deepcopy(out);bad['sha256']='0'*64
    with pytest.raises(ValueError):merge(b,bad)
    _,rows,_=unpack(raw(out))
    rows['calculations'][0]['digest']='0'*64
    with pytest.raises(ValueError):merge(b,repack(rows))
    _,rows,_=unpack(raw(out))
    _,existing,_=unpack(raw(before))
    rows['projects'][0]['id']=existing['projects'][0]['id']
    rows['projects'][0]['name']='Конфликт'
    with pytest.raises(ValueError,match='Конфликт UUID'):merge(b,repack(rows))
    assert b.dispatch('backup.export',{})==before
    # A real SQLite error late in the last table must roll back earlier
    # inserts to the other database; a trusted local trigger simulates it.
    with b.stand.connect() as c:c.execute("CREATE TRIGGER reject_restore BEFORE INSERT ON projects BEGIN SELECT RAISE(ABORT,'test rollback'); END")
    import sqlite3
    with pytest.raises(sqlite3.IntegrityError):merge(b,out)
    assert b.dispatch('backup.export',{})==before

def test_backup_not_limited_to_ui_archive_and_catalog(tmp_path):
    a=filled(tmp_path/'source')
    with a.engineering.connect() as c:
        r=dict(c.execute('SELECT * FROM calculations LIMIT 1').fetchone())
        cat=dict(c.execute('SELECT * FROM catalog LIMIT 1').fetchone())
        c.executemany('INSERT INTO calculations VALUES(?,?,?,?,?)',[(str(uuid4()),r['name'],r['created'],r['digest'],r['payload']) for _ in range(201)])
        c.executemany('INSERT INTO catalog VALUES(?,?,?,?)',[(str(uuid4()),cat['kind'],cat['created'],cat['payload']) for _ in range(501)])
    out=a.dispatch('backup.export',{})
    assert out['counts']=={'calculations':203,'catalog':502,'projects':1}
    assert len(a.engineering.list())==200 and len(a.engineering.catalog()['revisions'])==500
    b=DesktopService(tmp_path/'new')
    merge(b,out)
    assert b.dispatch('backup.export',{})==out

def test_backup_rejects_extra_gzip_members_bad_counts_and_duplicate_ids(tmp_path):
    a=filled(tmp_path/'source');out=a.dispatch('backup.export',{})
    from base64 import b64decode
    bad=deepcopy(out);bad['content_base64']=b64encode(b64decode(out['content_base64'])+gzip.compress(b'x')).decode()
    with pytest.raises(ValueError):unpack(raw(bad))
    bad=deepcopy(out);bad['counts']['catalog']=False
    with pytest.raises(ValueError):unpack(raw(bad))
    _,rows,_=unpack(raw(out));rows['catalog'].append(deepcopy(rows['catalog'][0]))
    with pytest.raises(ValueError,match='Повтор UUID'):unpack(raw(repack(rows)))
    with pytest.raises(ValueError):unpack('{"schema":1,"schema":2}')


def test_backup_v2_observations_and_v1_backward_compatibility(tmp_path):
    from tribolab.backup import SCHEMA_V2
    from test_grease_observations import fixture
    a=filled(tmp_path/'old');old=a.dispatch('backup.export',{})
    assert old['schema']==SCHEMA
    s=a.dispatch('grease.study.save',{'name':'AB','observation':fixture()})
    out=a.dispatch('backup.export',{})
    assert out['schema']==SCHEMA_V2 and out['counts']['grease_observations']==1
    b=DesktopService(tmp_path/'new')
    preview=b.dispatch('backup.preview',{'raw':raw(out)})
    assert preview['plan']['grease_observations']=={'add':1,'skip':0}
    assert b.dispatch('grease.study.list',{})==[]
    with pytest.raises(ValueError):merge(b,out,False)
    assert merge(b,out)['plan']==preview['plan']
    assert b.dispatch('backup.export',{})==out
    assert b.dispatch('grease.study.load',{'id':s['id']})==a.dispatch('grease.study.load',{'id':s['id']})
    assert merge(b,out)['plan']['grease_observations']=={'add':0,'skip':1}
    # A legacy v1 import must not remove v2 research records.
    assert 'grease_observations' not in merge(b,old)['plan']
    assert b.dispatch('backup.export',{})==out
    _,rows,_=unpack(raw(out))
    rows['grease_observations'][0]['digest']='0'*64
    body=canonical(dict(schema=SCHEMA_V2,tables=rows))
    tampered=dict(schema=SCHEMA_V2,codec='gzip+base64',sha256=sha256(body).hexdigest(),counts={k:len(v) for k,v in rows.items()},content_base64=b64encode(gzip.compress(body,mtime=0)).decode())
    with pytest.raises(ValueError):merge(b,tampered)
    assert b.dispatch('backup.export',{})==out

def test_backup_v2_late_conflict_rollback(tmp_path):
    from test_grease_observations import fixture
    a=filled(tmp_path/'source');b=DesktopService(tmp_path/'target')
    a.dispatch('grease.study.save',{'name':'AB','observation':fixture()})
    out=a.dispatch('backup.export',{});before=b.dispatch('backup.export',{})
    import sqlite3
    with b.engineering.connect() as c:
        c.execute("CREATE TRIGGER reject_observation BEFORE INSERT ON grease_observations BEGIN SELECT RAISE(ABORT,'test rollback'); END")
    with pytest.raises(sqlite3.IntegrityError):merge(b,out)
    assert b.dispatch('backup.export',{})==before


def test_backup_v3_hb_preserves_v1_v2_and_snapshot(tmp_path):
    from tribolab.backup import SCHEMA_V2,SCHEMA_V3
    from test_grease_fits import fit_fixture
    from test_grease_observations import fixture
    a=filled(tmp_path/'a');v1=a.dispatch('backup.export',{})
    a.dispatch('grease.study.save',{'name':'AB','observation':fixture()})
    v2=a.dispatch('backup.export',{});assert v2['schema']==SCHEMA_V2
    e=fit_fixture();record=a.dispatch('grease.fit.save',{'evidence':e})
    v3=a.dispatch('backup.export',{});assert v3['schema']==SCHEMA_V3
    assert v3['counts']['grease_fits']==1
    b=DesktopService(tmp_path/'b')
    assert merge(b,v3)['plan']['grease_fits']=={'add':1,'skip':0}
    assert b.dispatch('backup.export',{})==v3
    assert b.dispatch('grease.fit.load',{'id':record['record']['id'],'material':e['material']})==record
    assert merge(b,v3)['plan']['grease_fits']=={'add':0,'skip':1}
    merge(b,v1);merge(b,v2);assert b.dispatch('backup.export',{})==v3
    _,rows,_=unpack(raw(v3));rows['grease_fits'][0]['material_sha256']='0'*64
    body=canonical(dict(schema=SCHEMA_V3,tables=rows))
    bad=dict(schema=SCHEMA_V3,codec='gzip+base64',sha256=sha256(body).hexdigest(),counts={k:len(v) for k,v in rows.items()},content_base64=b64encode(gzip.compress(body,mtime=0)).decode())
    with pytest.raises(ValueError):merge(b,bad)
    assert b.dispatch('backup.export',{})==v3


def test_backup_v4_cycle_roundtrip_and_v1_v2_v3(tmp_path):
    from tribolab.backup import SCHEMA_V2,SCHEMA_V3,SCHEMA_V4
    from test_grease_fits import fit_fixture
    from test_grease_observations import fixture
    from test_grease_cycles import cycle_fixture
    a=filled(tmp_path/'a');v1=a.dispatch('backup.export',{})
    a.dispatch('grease.study.save',{'name':'AB','observation':fixture()})
    v2=a.dispatch('backup.export',{});assert v2['schema']==SCHEMA_V2
    a.dispatch('grease.fit.save',{'evidence':fit_fixture()})
    v3=a.dispatch('backup.export',{});assert v3['schema']==SCHEMA_V3
    saved=a.dispatch('grease.cycle.save',{'name':'Cycle','report':cycle_fixture()})
    v4=a.dispatch('backup.export',{});assert v4['schema']==SCHEMA_V4
    assert v4['counts']['grease_cycles']==1
    b=DesktopService(tmp_path/'b')
    assert merge(b,v4)['plan']['grease_cycles']=={'add':1,'skip':0}
    assert b.dispatch('backup.export',{})==v4
    assert b.dispatch('grease.cycle.load',{'id':saved['id']})==a.dispatch('grease.cycle.load',{'id':saved['id']})
    assert merge(b,v4)['plan']['grease_cycles']=={'add':0,'skip':1}
    for v in (v1,v2,v3):merge(b,v)
    assert b.dispatch('backup.export',{})==v4
    _,rows,_=unpack(raw(v4))
    payload=json.loads(rows['grease_cycles'][0]['payload'])
    payload['result']['points'][1]['T_C']+=1
    rows['grease_cycles'][0]['payload']=raw(payload)
    rows['grease_cycles'][0]['digest']=sha256(canonical(payload)).hexdigest()
    body=canonical(dict(schema=SCHEMA_V4,tables=rows))
    tampered=dict(schema=SCHEMA_V4,codec='gzip+base64',sha256=sha256(body).hexdigest(),counts={k:len(v) for k,v in rows.items()},content_base64=b64encode(gzip.compress(body,mtime=0)).decode())
    with pytest.raises(ValueError):merge(b,tampered)
    assert b.dispatch('backup.export',{})==v4

def test_backup_v4_cycle_late_error_is_atomic(tmp_path):
    from test_grease_cycles import cycle_fixture
    a=filled(tmp_path/'a');b=DesktopService(tmp_path/'b')
    a.dispatch('grease.cycle.save',{'name':'Cycle','report':cycle_fixture()})
    before=b.dispatch('backup.export',{});out=a.dispatch('backup.export',{})
    import sqlite3
    with b.engineering.connect() as c:c.execute("CREATE TRIGGER reject_cycle BEFORE INSERT ON grease_cycles BEGIN SELECT RAISE(ABORT,'test rollback'); END")
    with pytest.raises(sqlite3.IntegrityError):merge(b,out)
    assert b.dispatch('backup.export',{})==before


def test_backup_v5_portable_l1_and_v1_v2_v3_v4(tmp_path):
    from tribolab.backup import SCHEMA_V2,SCHEMA_V3,SCHEMA_V4,SCHEMA_V5
    from test_grease_l1_report import linked
    from test_grease_fits import fit_fixture
    from test_grease_observations import fixture
    from test_grease_cycles import cycle_fixture
    a=filled(tmp_path/'a');v1=a.dispatch('backup.export',{})
    a.dispatch('grease.study.save',{'name':'AB','observation':fixture()})
    v2=a.dispatch('backup.export',{});assert v2['schema']==SCHEMA_V2
    a.dispatch('grease.fit.save',{'evidence':fit_fixture()})
    v3=a.dispatch('backup.export',{});assert v3['schema']==SCHEMA_V3
    a.dispatch('grease.cycle.save',{'name':'Cycle','report':cycle_fixture()})
    v4=a.dispatch('backup.export',{});assert v4['schema']==SCHEMA_V4
    req=linked(a);r=a.dispatch('grease.l1.prepare',req)
    saved=a.dispatch('grease.l1.save',{'raw':r['raw'],'name':'L1'})
    v5=a.dispatch('backup.export',{});assert v5['schema']==SCHEMA_V5
    assert v5['counts']['grease_l1_reports']==1
    b=DesktopService(tmp_path/'b')
    assert merge(b,v5)['plan']['grease_l1_reports']=={'add':1,'skip':0}
    assert b.dispatch('backup.export',{})==v5
    assert b.dispatch('grease.l1.load',{'id':saved['id']})==r
    assert merge(b,v5)['plan']['grease_l1_reports']=={'add':0,'skip':1}
    for v in (v1,v2,v3,v4):merge(b,v)
    assert b.dispatch('backup.export',{})==v5
    _,rows,_=unpack(raw(v5));payload=json.loads(rows['grease_l1_reports'][0]['payload'])
    payload['spec']['manual']['density']['result']['density_kg_m3']+=1
    rows['grease_l1_reports'][0]['payload']=raw(payload)
    rows['grease_l1_reports'][0]['digest']=sha256(canonical(payload)).hexdigest()
    body=canonical(dict(schema=SCHEMA_V5,tables=rows))
    tampered=dict(schema=SCHEMA_V5,codec='gzip+base64',sha256=sha256(body).hexdigest(),counts={k:len(v) for k,v in rows.items()},content_base64=b64encode(gzip.compress(body,mtime=0)).decode())
    with pytest.raises(ValueError):merge(b,tampered)
    assert b.dispatch('backup.export',{})==v5
