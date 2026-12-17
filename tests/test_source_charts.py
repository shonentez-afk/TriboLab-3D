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
