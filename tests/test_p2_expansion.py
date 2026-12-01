"""P2 dev2 independent source fixtures and catalogue exchange regression."""
from copy import deepcopy
from pathlib import Path
import json
from hashlib import sha256
import pytest
from tribolab.multicalc import METHODS, LEGACY_METHODS, LEGACY_REV, DEV2_METHODS, DEV2_REV, REV, BEARINGS, GREASES, Grease, MultiInput, make_report, verify_report
from tribolab.engineering_store import CatalogBundle, EngineeringStore, SaveCatalog, SaveReport
from tribolab.desktop import DesktopService
from tribolab.protocol import canonical


def calc(method, params=None, *, bearing=0, grease=0, rpm=500, temperature=60, **overrides):
    b={**BEARINGS[bearing], 'serviceable':True,'side':True,'ring':True,'metal_cage':True,**overrides}
    data=MultiInput.model_validate(dict(bearing=b,grease=GREASES[grease] if isinstance(grease,int) else grease,rpm=rpm,temperature_c=temperature,methods=[dict(id=method,params=params or {},conditions_confirmed=True)]))
    return make_report(data)['results'][0]

@pytest.mark.parametrize('bearing,expected',[(0,100000/350),(2,30**2.5/900),(3,50**2.5/350)])
def test_nachi_initial(bearing,expected):
    out=calc('Q-NACHI-INIT',{'reading_ref':'NACHI eq.8.18/19'},bearing=bearing)
    assert out['status']=='conditional' and out['value']==pytest.approx(expected)


def test_nachi_inner_ring_and_density():
    p={'inner_width':40,'reading_ref':'NACHI eq.8.20, actual measured inner width'}
    assert calc('Q-NACHI-RELUB',p)['value']==36
    assert calc('Q-NACHI-RELUB',{**p,'inner_width':47})['status']=='out_of_domain'
    assert calc('Q-NACHI-RELUB',p,grease={**GREASES[0],'density':.91})['status']=='out_of_domain'
    assert calc('Q-NACHI-RELUB',p,grease={**GREASES[0],'density':None})['status']=='missing_input'
    assert calc('Q-NACHI-RELUB',p,construction='sealed')['status']=='out_of_domain'
    assert calc('Q-NACHI-RELUB',{'inner_width':40})['status']=='missing_input'


def test_ntn_volume_and_initial():
    # Illustrative W=1 kg, K=35 (spherical C pressed cage): independent arithmetic.
    p={'mass_kg':1,'k_space':35,'reading_ref':'NTN 2203E p.A-114, illustrative exact row'}
    assert calc('Q-NTN-VOL',p)['value']==35
    assert calc('Q-NTN-INIT',{**p,'fraction':40})['value']==pytest.approx(12.6)
    assert calc('Q-NTN-VOL',{**p,'k_space':61})['status']=='out_of_domain'
    assert calc('Q-NTN-VOL',{**p,'mass_kg':1000})['status']=='out_of_domain'
    assert calc('Q-NTN-INIT',{**p,'fraction':50})['status']=='out_of_domain'
    assert calc('Q-NTN-INIT',{**p,'fraction':35},grease=2)['status']=='missing_input'


def test_ntn_published_interval():
    p={'n_limit':11000,'f_load':.96,'f_contact':1,'base_interval':5500,'ultage':'no','reading_ref':'NTN 2203E p.A-119, published example 6206'}
    r=calc('T-NTN-MANUAL',p,bearing=2,rpm=3600,temperature=80)
    assert r['value']==5500 and r['trace'][0]['n0']==10560
    assert r['trace'][0]['ratio']==pytest.approx(2.93333333)
    assert calc('T-NTN-MANUAL',p,bearing=2,rpm=3600,temperature=90)['value']==pytest.approx(5500*2/3)
    assert calc('T-NTN-MANUAL',{**p,'ultage':'yes'},bearing=2,rpm=3600)['status']=='out_of_domain'
    assert calc('T-NTN-MANUAL',p,bearing=2,rpm=20000)['status']=='out_of_domain'
    assert calc('T-NTN-MANUAL',p,bearing=2,rpm=100)['status']=='out_of_domain'


def test_precision_manual():
    p={'v_ref':12,'k':.5,'reading_ref':'synthetic manual source reading, no curve claim'}
    r=calc('Q-SKF-PRECISION-MANUAL',p,bearing=3)
    assert r['value']==6 and r['unit']=='cm3' and r['mass_equivalent_g']==pytest.approx(5.4)
    assert calc('Q-SKF-PRECISION-MANUAL',p,bearing=0)['status']=='out_of_domain'


def test_actual_dev1_ci_fixture_and_legacy_blocked():
    p=Path(__file__).parent/'fixtures'/'p2_dev1_ci_report.json';old=json.loads(p.read_text(encoding='utf-8'))
    assert verify_report(old)['sha256']=='561aa7c7c413c2e1d70f006405563c9ab003dc9d04a40837be4587c0e5e9a5b0'
    assert old['revision']==LEGACY_REV and len(LEGACY_METHODS)==45 and len(DEV2_METHODS)==49 and len(METHODS)>49
    x=MultiInput.model_validate({**old['input'],'methods':[{'id':'Q-NACHI-INIT','params':{},'conditions_confirmed':True}]})
    oldblock=make_report(x,LEGACY_REV);assert oldblock['results'][0]['status']=='blocked_source'
    assert verify_report(oldblock)==oldblock
    assert make_report(x)['results'][0]['status']=='missing_input'
    bad=deepcopy(old);bad['input']['grease']['penetration_min']=265
    with pytest.raises(ValueError):verify_report(bad)


def test_old_report_sqlite_roundtrip(tmp_path):
    old=json.loads((Path(__file__).parent/'fixtures'/'p2_dev1_ci_report.json').read_text(encoding='utf-8'))
    store=EngineeringStore(tmp_path/'old.sqlite3');m=store.save(SaveReport(name='Old CI',report=old))
    assert EngineeringStore(store.path).load(m['id'])['report']==old


def test_material_ranges_and_unknown_density():
    real=GREASES[2:];assert len(real)==4
    assert all(x['penetration'] is None and x['density'] is None and x['penetration_standard'] for x in real)
    assert GREASES[3]['nu100']==18 and GREASES[4]['nlgi']=='2-3'
    assert Grease.model_validate({**GREASES[4],'penetration':250}).penetration==250
    with pytest.raises(ValueError):Grease.model_validate({**GREASES[2],'penetration_max':None})
    with pytest.raises(ValueError):Grease.model_validate({**GREASES[2],'penetration_standard':''})
    with pytest.raises(ValueError):Grease.model_validate({**GREASES[2],'penetration_min':300,'penetration_max':310})


def test_catalog_exchange_transaction_and_dedup(tmp_path):
    a=EngineeringStore(tmp_path/'a.db');b=EngineeringStore(tmp_path/'b.db')
    good=[dict(kind='bearing',data=BEARINGS[0]),dict(kind='grease',data=GREASES[4])]
    pack=CatalogBundle.model_validate({'schema_version':1,'items':good})
    assert a.import_catalog(pack)=={'added':2,'skipped':0,'total':2}
    assert a.import_catalog(pack)=={'added':0,'skipped':2,'total':2}
    bad=CatalogBundle.model_validate({'schema_version':1,'items':[{'kind':'grease','data':{**GREASES[0],'name':'new'}},{'kind':'bearing','data':{**BEARINGS[0],'bore_mm':999}}]})
    with pytest.raises(ValueError):a.import_catalog(bad)
    assert len(a.catalog()['revisions'])==2
    assert b.import_catalog(CatalogBundle.model_validate(a.export_catalog()))['added']==2
    assert b.export_catalog()==a.export_catalog()


def test_catalog_exchange_canonical_order_with_timestamp_ties(tmp_path,monkeypatch):
    # Reproduce native Windows CI failure deterministically, without sleeping or
    # depending on OS clock precision / randomly generated UUIDs.
    from datetime import datetime,timezone
    from uuid import UUID
    from tribolab import engineering_store as module
    class FrozenClock:
        @staticmethod
        def now(tz):
            return datetime(2026,12,1,9,0,0,tzinfo=timezone.utc)
    ids=iter(UUID(int=n) for n in (1,2,4,3,6,5))
    monkeypatch.setattr(module,'datetime',FrozenClock)
    monkeypatch.setattr(module,'uuid4',lambda:next(ids))
    a=EngineeringStore(tmp_path/'a.db');b=EngineeringStore(tmp_path/'b.db');c=EngineeringStore(tmp_path/'c.db')
    good=[dict(kind='bearing',data=BEARINGS[0]),dict(kind='grease',data=GREASES[4])]
    pack=CatalogBundle.model_validate(dict(schema_version=1,items=good))
    assert a.import_catalog(pack)['added']==2
    before=a.export_catalog()
    assert [row['kind'] for row in before['items']]==['bearing','grease']
    assert b.import_catalog(CatalogBundle.model_validate(before))['added']==2
    # Both imports have exactly the same timestamp; UUID ordering is opposite.
    assert len({row['created'] for row in a.catalog()['revisions']+b.catalog()['revisions']})==1
    assert canonical(b.export_catalog())==canonical(before)
    assert c.import_catalog(CatalogBundle.model_validate(dict(schema_version=1,items=list(reversed(good)))))['added']==2
    assert canonical(c.export_catalog())==canonical(before)
    assert b.import_catalog(pack)=={'added':0,'skipped':2,'total':2}
    assert canonical(b.export_catalog())==canonical(before)


def test_catalog_export_preserves_rows_and_metadata(tmp_path):
    store=EngineeringStore(tmp_path/'catalog.db')
    # Separate explicit saves may create identical revisions; exchange exports all
    # saved rows, while import still deduplicates by normalized kind/data.
    saved=[store.save_catalog(SaveCatalog(kind='grease',data=GREASES[4])),
           store.save_catalog(SaveCatalog(kind='bearing',data=BEARINGS[0])),
           store.save_catalog(SaveCatalog(kind='grease',data=GREASES[4]))]
    before=store.catalog()['revisions']
    bundle=store.export_catalog()
    assert [r['kind'] for r in bundle['items']]==['bearing','grease','grease']
    assert bundle['items'][1]==bundle['items'][2]
    assert len({r['id'] for r in saved})==3
    assert store.catalog()['revisions']==before
    assert store.export_catalog()==bundle
    dest=EngineeringStore(tmp_path/'dest.db')
    assert dest.import_catalog(CatalogBundle.model_validate(bundle))=={'added':2,'skipped':1,'total':3}
    assert len(dest.catalog()['revisions'])==2


def test_catalog_stdio_and_raw_duplicate_key(tmp_path):
    service=DesktopService(tmp_path/'catalog')
    def call(method,params):
        return service.handle(canonical({'protocol':1,'request_id':'c','method':method,'params':params}))
    pack={'schema_version':1,'items':[{'kind':'grease','data':GREASES[2]}]}
    assert call('catalog.import',{'raw':json.dumps(pack)})['result']['added']==1
    assert call('catalog.export',{})['result']==pack
    assert not call('catalog.import',{'raw':'{"schema_version":1,"schema_version":1,"items":[]}'})['ok']
    assert not call('catalog.import',{'raw':'{"schema_version":2,"items":[]}'})['ok']
    assert not call('catalog.export',{'path':'/etc/passwd'})['ok']

@pytest.mark.parametrize('bad_version',[True,1.0,'1',2])
def test_catalog_schema_version_strict(bad_version):
    with pytest.raises(ValueError):CatalogBundle.model_validate({'schema_version':bad_version,'items':[]})


def test_legacy_recovery_after_rejected_import_over_stdio(tmp_path):
    service=DesktopService(tmp_path/'legacy')
    raw=(Path(__file__).parent/'fixtures'/'p2_dev1_ci_report.json').read_text(encoding='utf-8')
    damaged=json.loads(raw);damaged['results'][0]['value']=999
    def send(text,request_id):
        return service.handle(canonical({'protocol':1,'request_id':request_id,'method':'report.import','params':{'raw':text}}))
    assert not send(json.dumps(damaged),'bad')['ok']
    restored=send(raw,'old')
    assert restored['ok'] and restored['request_id']=='old'
    assert restored['result']['sha256']==json.loads(raw)['sha256']


def test_legacy_recovery_after_rejected_import_over_http(tmp_path):
    from threading import Thread
    from urllib.request import Request,build_opener,ProxyHandler
    from urllib.error import HTTPError
    from tribolab.local_app import LocalServer
    # The HTTP transport is a source/browser diagnostic adapter, never native IPC.
    raw=(Path(__file__).parent/'fixtures'/'p2_dev1_ci_report.json').read_text(encoding='utf-8')
    from tribolab.stand import ProjectStore
    store=ProjectStore(tmp_path/'projects.sqlite3')
    server=LocalServer(store,0)
    thread=Thread(target=server.serve_forever,daemon=True);thread.start()
    opener=build_opener(ProxyHandler({}))
    def send(text):
        req=Request(server.url+'/api/calc-import',data=canonical({'raw':text}),headers={'Content-Type':'application/json','X-Tribolab-Token':server.token})
        with opener.open(req,timeout=5) as res:return json.loads(res.read())
    try:
        damaged=json.loads(raw);damaged['results'][0]['value']=999
        with pytest.raises(HTTPError) as err:send(json.dumps(damaged))
        assert err.value.code==400
        restored=send(raw)
        assert restored['sha256']==json.loads(raw)['sha256']
    finally:server.shutdown();server.server_close();thread.join(timeout=3)
