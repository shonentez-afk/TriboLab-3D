import base64
import io
import sys
from pathlib import Path
import pytest
from PIL import Image
from reportlab.pdfgen import canvas
from tribolab import source_charts as sc

def image_bytes():
    buf=io.BytesIO()
    Image.new('RGB',(700,400),'white').save(buf,format='PNG')
    return buf.getvalue()

def test_cache_persistent_and_private(tmp_path):
    store=sc.SourceChartStore(tmp_path/'charts')
    assert not store.get('ntn-11-2')['available']
    assert store.get('ntn-11-2')['can_fetch']
    assert not store.get('kluber-f10')['can_fetch']
    result=store.dispatch('source.chart.save',{'id':'ntn-11-2','name':'local fixture NOT OEM','image':base64.b64encode(image_bytes()).decode()})
    assert result['available'] and result['origin']=='user_page'
    assert sc.SourceChartStore(tmp_path/'charts').get('ntn-11-2')==result
    assert not store.dispatch('source.chart.remove',{'id':'ntn-11-2'})['available']
    with pytest.raises(ValueError):store.get('../bad')
    with pytest.raises(ValueError):store.dispatch('source.chart.fetch',{'id':'ntn-11-2','url':'https://example.com'})
    with pytest.raises(ValueError):store.fetch('kluber-f10')

def test_source_fetch_fixed_page_and_provenance(tmp_path,monkeypatch):
    def download(url,target):
        assert url==sc.SOURCES['ntn-11-2'][0]
        target.write_bytes(b'%PDF-fixture')
    def render(pdf,page,expected,target):
        assert page==5 and expected==7
        target.write_bytes(image_bytes())
        return 7
    monkeypatch.setattr(sc,'download_pdf',download)
    monkeypatch.setattr(sc,'render_pdf',render)
    store=sc.SourceChartStore(tmp_path)
    result=store.fetch('ntn-11-2')
    assert result['available'] and result['origin']=='catalog_download'
    assert result['pdf_page']==5 and result['pdf_pages']==7 and len(result['pdf_sha256'])==64
    assert 'production_approved' not in result
    assert store.get('ntn-11-2')==result
    path=store.path('ntn-11-2');path.write_text('{}')
    assert not store.get('ntn-11-2')['available']

@pytest.mark.skipif(sys.platform!='win32',reason='Actual Windows WinRT PDF rasterizer')
def test_real_windows_pdf_page(tmp_path):
    pdf=tmp_path/'source.pdf';out=tmp_path/'page.png'
    c=canvas.Canvas(str(pdf),pagesize=(400,280))
    c.drawString(40,200,'PAGE ONE - QA ONLY');c.showPage()
    c.drawString(40,180,'PAGE TWO - QA ONLY');c.save()
    assert sc.render_pdf(pdf,2,2,out)==2
    raw,size=sc.jpeg_image(out.read_bytes())
    assert len(raw)>1000 and max(size)>1000
    with Image.open(io.BytesIO(raw)) as im:
        assert im.convert('L').getextrema()[0]<128


def test_offline_seed_and_status(tmp_path,monkeypatch):
    seed=sc.SourceChartStore(tmp_path/'seed')
    seed.store('ntn-11-2',image_bytes(),'local_catalog','fixture NOT OEM')
    user=tmp_path/'user'
    app=sc.SourceChartStore(user,seed=seed.root)
    monkeypatch.setattr(sc,'download_pdf',lambda *a:pytest.fail('Unexpected network request'))
    page=app.get('ntn-11-2')
    assert page['available'] and page['bundled'] and page['origin']=='local_catalog'
    assert not user.exists()
    status=app.dispatch('source.chart.status',{})
    assert {r['id'] for r in status}==sc.KNOWN
    assert all('image' not in r for r in status)
    assert sum(r['available'] for r in status)==1
    assert sum(r['can_fetch'] for r in status)==len(sc.SOURCES)
    app.store('ntn-11-2',image_bytes(),'user_page','replacement')
    assert not app.get('ntn-11-2')['bundled']
    assert app.dispatch('source.chart.remove',{'id':'ntn-11-2'})['bundled']
    assert seed.get('ntn-11-2')['available']
    with pytest.raises(ValueError):app.dispatch('source.chart.status',{'id':'ntn-11-2'})

def test_moved_catalogue_urls_keep_prior_local_pages(tmp_path):
    from tribolab.source_charts import SOURCES, PREVIOUS_URLS
    assert SOURCES['jtekt-12-2'][0].startswith('https://www.jtekt.co.jp/products/bearing/')
    assert SOURCES['jtekt-12-2'][1:] == (65, 84)
    assert SOURCES['schaeffler-tpi176'][0].startswith('https://www.schaeffler.de/')
    assert SOURCES['schaeffler-tpi176'][1:] == (99, 228)
    assert PREVIOUS_URLS['jtekt-12-2'].startswith('https://koyo.jtekt.co.jp/')
    assert PREVIOUS_URLS['schaeffler-tpi176'].startswith('https://www.schaeffler.com/')


@pytest.mark.parametrize('mid',['jtekt-12-2','schaeffler-tpi176'])
def test_exact_old_source_cache_preserved_without_network(tmp_path,monkeypatch,mid):
    store=sc.SourceChartStore(tmp_path)
    _,page,count=sc.SOURCES[mid]
    monkeypatch.setattr(sc,'download_pdf',lambda *a:pytest.fail('Unexpected network request'))
    r=store.store(mid,image_bytes(),'catalog_download','Historical local fixture NOT OEM',pdf_url=sc.PREVIOUS_URLS[mid],pdf_page=page,pdf_pages=count,pdf_sha256='0'*64)
    assert r['available'] and r['pdf_url']==sc.PREVIOUS_URLS[mid]
    assert sc.SourceChartStore(tmp_path).get(mid)==r
    wrong=store.store(mid,image_bytes(),'catalog_download','Wrong source',pdf_url='https://example.invalid/',pdf_page=page,pdf_pages=count,pdf_sha256='0'*64)
    assert not wrong['available']


@pytest.mark.parametrize('sid,page',[('skf-b4-table1',115),('skf-b4-table2',117)])
def test_skf_original_tables_have_independent_fixed_pages(tmp_path,monkeypatch,sid,page):
    url=sc.SOURCES['skf-b4-2'][0]
    assert sc.SOURCES[sid]==(url,page,None)
    def download(actual,target):
        assert actual==url
        target.write_bytes(b'%PDF-fixture')
    def render(pdf,actual,expected,target):
        assert actual==page and expected is None
        target.write_bytes(image_bytes())
        return 200
    monkeypatch.setattr(sc,'download_pdf',download)
    monkeypatch.setattr(sc,'render_pdf',render)
    store=sc.SourceChartStore(tmp_path)
    assert store.fetch(sid)['pdf_page']==page
    assert store.get(sid)['available']
    assert not store.get('skf-b4-2')['available']


@pytest.mark.parametrize('successful_host',['www.schaeffler.de','www.schaeffler.us','www.schaeffler.co.uk'])
def test_schaeffler_fixed_regional_fallback(tmp_path,monkeypatch,successful_host):
    from urllib.parse import urlsplit
    mid='schaeffler-tpi176'
    calls=[]
    allowed=sc.catalogue_urls(mid)
    assert [urlsplit(u).hostname for u in allowed]==['www.schaeffler.de','www.schaeffler.us','www.schaeffler.co.uk']
    assert len({urlsplit(u).path for u in allowed})==1
    # Freeze time so per-attempt and total time limits can be checked.
    clock=[100.]
    monkeypatch.setattr(sc.time,'monotonic',lambda:clock[0])
    def download(url,target,deadline=None):
        assert url==allowed[len(calls)] and not target.exists()
        assert deadline==min(112.,clock[0]+6.)
        calls.append(url)
        target.write_bytes(b'%PDF-fixture')
        if urlsplit(url).hostname!=successful_host:
            clock[0]+=2.
            raise ValueError('Network fixture')
    def render(pdf,page,expected,target):
        assert (page,expected)==(99,228)
        assert pdf.read_bytes()==b'%PDF-fixture'
        target.write_bytes(image_bytes())
        return 228
    monkeypatch.setattr(sc,'download_pdf',download)
    monkeypatch.setattr(sc,'render_pdf',render)
    app=sc.SourceChartStore(tmp_path)
    assert not app.get(mid)['available'] and not calls
    assert len(app.status())==len(sc.KNOWN) and not calls
    row=app.fetch(mid)
    assert row['available'] and row['source_url']==allowed[0]
    assert row['pdf_url']==calls[-1] and urlsplit(calls[-1]).hostname==successful_host
    assert (row['pdf_page'],row['pdf_pages'])==(99,228)
    assert len(calls)==['www.schaeffler.de','www.schaeffler.us','www.schaeffler.co.uk'].index(successful_host)+1
    monkeypatch.setattr(sc,'download_pdf',lambda *a,**k:pytest.fail('Unexpected network request'))
    assert sc.SourceChartStore(tmp_path).get(mid)==row


def test_schaeffler_shared_budget_and_existing_page(tmp_path,monkeypatch):
    mid='schaeffler-tpi176'
    app=sc.SourceChartStore(tmp_path)
    prior=app.store(mid,image_bytes(),'user_page','Existing local fixture NOT OEM')
    clock=[100.]
    calls=[]
    monkeypatch.setattr(sc.time,'monotonic',lambda:clock[0])
    def download(url,target,deadline=None):
        assert not target.exists()
        assert deadline==min(112.,clock[0]+6.)
        target.write_bytes(b'partial fixture')
        calls.append(url)
        clock[0]=deadline
        raise ValueError('Network fixture')
    monkeypatch.setattr(sc,'download_pdf',download)
    monkeypatch.setattr(sc,'render_pdf',lambda *a:pytest.fail('Partial file must not render'))
    with pytest.raises(ValueError,match='TPI 176'):
        app.fetch(mid)
    assert calls==list(sc.catalogue_urls(mid)[:2])
    assert app.get(mid)==prior


def test_schaeffler_wrong_edition_not_replaced_or_retried(tmp_path,monkeypatch):
    mid='schaeffler-tpi176'
    app=sc.SourceChartStore(tmp_path)
    prior=app.store(mid,image_bytes(),'user_page','Existing local fixture NOT OEM')
    calls=[]
    def download(url,target,deadline=None):
        calls.append(url)
        target.write_bytes(b'%PDF-fixture')
    def render(*args):
        raise ValueError('PDF edition page count changed')
    monkeypatch.setattr(sc,'download_pdf',download)
    monkeypatch.setattr(sc,'render_pdf',render)
    with pytest.raises(ValueError,match='edition'):
        app.fetch(mid)
    assert calls==[sc.SOURCES[mid][0]]
    assert app.get(mid)==prior


@pytest.mark.parametrize('bad_url,bad_page,bad_count',[
    ('https://www.schaeffler.us.evil.invalid/tpi_176_de_en.pdf',99,228),
    (None,98,228),(None,99,227),
])
def test_schaeffler_cache_rejects_wrong_host_page_or_edition(tmp_path,bad_url,bad_page,bad_count):
    mid='schaeffler-tpi176'
    app=sc.SourceChartStore(tmp_path)
    row=app.store(mid,image_bytes(),'catalog_download','Wrong fixture',
                  pdf_url=bad_url or sc.MIRROR_URLS[mid][0],pdf_page=bad_page,pdf_pages=bad_count,pdf_sha256='0'*64)
    assert not row['available']


def test_schaeffler_all_unavailable_preserve_cache(tmp_path,monkeypatch):
    mid='schaeffler-tpi176'
    app=sc.SourceChartStore(tmp_path)
    prior=app.store(mid,image_bytes(),'catalog_download','Historical local fixture NOT OEM',
                    pdf_url=sc.PREVIOUS_URLS[mid],pdf_page=99,pdf_pages=228,pdf_sha256='1'*64)
    calls=[]
    def download(url,target,deadline=None):
        calls.append(url)
        assert not target.exists()
        target.write_bytes(b'partial fixture')
        raise ValueError('HTTPError 403')
    monkeypatch.setattr(sc,'download_pdf',download)
    monkeypatch.setattr(sc,'render_pdf',lambda *a:pytest.fail('Failed PDF must not render'))
    with pytest.raises(ValueError,match=r'\.de.*\.us.*\.co\.uk'):
        app.fetch(mid)
    assert calls==list(sc.catalogue_urls(mid))
    assert app.get(mid)==prior
