"""Source-only worker has the same source contract without engineering DBs."""
import base64
import io
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Event

import pytest
from PIL import Image

from tribolab import source_charts
from tribolab.desktop import DesktopService, SourceService

def request(service, method, params=None, rid='qa-source-only'):
    return service.handle(json.dumps(dict(protocol=1,request_id=rid,method=method,params=params or {})).encode())

def fixture_png():
    b=io.BytesIO()
    Image.new('RGB',(16,16),'white').save(b,format='PNG')
    return b.getvalue()

def test_source_only_never_opens_engineering_dbs(tmp_path,monkeypatch):
    # Status/read cannot need the DB root even if it is missing or corrupt.
    root=tmp_path/'кириллица'
    monkeypatch.setattr(source_charts,'download_pdf',lambda *a,**k:pytest.fail('Unexpected network request'))
    app=SourceService(root)
    row=request(app,'source.chart.status')
    assert row['ok'] and len(row['result'])==16 and not root.exists()
    assert request(app,'source.chart.get',{'id':'ntn-11-2'})['ok']
    assert not root.exists()
    root.mkdir()
    dbs={n:root/n for n in ('projects.sqlite3','projects-engineering.sqlite3','drafts.sqlite3','quick-drafts.sqlite3')}
    for p in dbs.values():p.write_bytes(b'Not a database - isolation fixture')
    app=SourceService(root)
    assert request(app,'source.chart.status')['ok']
    saved=request(app,'source.chart.save',{'id':'ntn-11-2','name':'Local QA fixture, not OEM','image':base64.b64encode(fixture_png()).decode()})
    assert saved['ok'] and saved['result']['origin']=='user_page'
    reopened=request(SourceService(root),'source.chart.get',{'id':'ntn-11-2'})
    assert reopened['ok'] and reopened['result']==saved['result']
    assert request(app,'source.chart.remove',{'id':'ntn-11-2'})['ok']
    assert all(p.read_bytes()==b'Not a database - isolation fixture' for p in dbs.values())
    assert {p.name for p in root.iterdir()}==set(dbs)|{'source-charts'}

@pytest.mark.parametrize('method',['desktop.hello','method.list','method.quick.calculate','report.calculate','backup.export',
                    'quick.draft.recovery.put','hello','calculate','snapshot.make','snapshot.verify','source.chart.anything'])
def test_source_only_denies_other_operations(tmp_path,method):
    root=tmp_path/'isolated'
    row=request(SourceService(root),method)
    assert row['protocol']==1 and row['request_id']=='qa-source-only'
    assert not row['ok'] and row['error']['code']=='invalid_request'
    assert not root.exists()

def test_source_only_does_not_accept_arbitrary_url(tmp_path):
    root=tmp_path/'isolated'
    row=request(SourceService(root),'source.chart.fetch',{'id':'ntn-11-2','url':'https://example.invalid/'})
    assert not row['ok'] and not root.exists()

def test_stalled_source_fetch_does_not_touch_or_wait_on_calculation(tmp_path,monkeypatch):
    # Deterministic simulated transfer; the installed native host has its own
    # separate queue/process test. No external URL or production file involved.
    started=Event();release=Event()
    def download(url,target):
        started.set()
        if not release.wait(10):raise ValueError('Transfer fixture timed out')
        target.write_bytes(b'%PDF-fixture')
    def render(pdf,page,expected,target):
        assert (page,expected)==(5,7)
        target.write_bytes(fixture_png())
        return 7
    monkeypatch.setattr(source_charts,'download_pdf',download)
    monkeypatch.setattr(source_charts,'render_pdf',render)
    core=DesktopService(tmp_path)
    source=SourceService(tmp_path)
    old=json.loads((Path(__file__).parent/'fixtures'/'p2_dev1_ci_report.json').read_text(encoding='utf-8'))
    baseline=request(core,'report.calculate',old['input'])
    assert baseline['ok']
    with ThreadPoolExecutor(max_workers=1) as pool:
        future=pool.submit(request,source,'source.chart.fetch',{'id':'ntn-11-2'})
        try:
            assert started.wait(5)
            assert not future.done()
            # This call must finish while the transfer is held by release.
            actual=request(core,'report.calculate',old['input'])
            assert actual==baseline and not future.done()
            values={x['method_id']:x['value'] for x in actual['result']['results']}
            assert abs(values['Q-SKF-SIDE']-41.4)<1e-8 and abs(values['Q-SKF-RING']-16.56)<1e-8
        finally:
            release.set()
        result=future.result(timeout=10)
        assert result['ok'] and result['result']['pdf_page']==5
    assert request(source,'source.chart.get',{'id':'ntn-11-2'})['result']==result['result']
