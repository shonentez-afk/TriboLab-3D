from base64 import b64decode
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import json
import pytest
from pypdf import PdfReader
from tribolab.desktop import DesktopService
from tribolab.export_pdf import report_pdf
from tribolab.multicalc import verify_report
from test_workspace import report,PLAN

def text_and_verify(x,r):
    raw=b64decode(x['content_base64'])
    assert raw.startswith(b'%PDF-') and sha256(raw).hexdigest()==x['sha256'] and x['report_sha256']==r['sha256']
    reader=PdfReader(BytesIO(raw))
    assert not reader.is_encrypted and len(reader.pages)>=2
    text='\n'.join(p.extract_text() for p in reader.pages)
    assert 'Инженерный паспорт расчёта' in text and 'Все исходные данные' in text
    assert r['sha256'] in text and r['revision'] in text
    assert 'НЕ УТВЕРЖДЁННАЯ НОРМА' in text
    for v in r['results']:assert v['method_id'] in text and v['status'] in text
    assert '/EmbeddedFiles' not in reader.trailer['/Root']
    info=x['font_embedding'];assert info['policy']=='tribolab-document-subset/1' and not info['legal_approval']
    assert all(info[k]['fs_type'] in (0,8) and info[k]['subset_allowed'] and len(info[k]['sha256'])==64 for k in ('regular','bold'))
    embedded=[]
    for page in reader.pages:
        for f in page['/Resources']['/Font'].values():
            font=f.get_object();fd=font.get('/FontDescriptor')
            if fd and '/FontFile2' in fd.get_object():embedded.append(font)
    assert embedded and all('/ToUnicode' in f for f in embedded)
    assert 'fsType=' in text
    return text

def test_pdf_current_exact_and_unicode(tmp_path):
    svc=DesktopService(tmp_path)
    r=report('PLAN-WORK',{**PLAN,'basis_ref':'Кириллица <source> & формула =2+2'})
    before=deepcopy(r)
    x=svc.dispatch('report.pdf',r)
    text=text_and_verify(x,r)
    assert 'Кириллица <source> & формула =2+2' in ' '.join(text.split())
    assert '600' in text and 'basis_ref' in text and 'trace' in text
    assert r==before==verify_report(r)

def test_pdf_historical_revision_and_reject_tamper():
    r=json.loads((Path(__file__).parent/'fixtures/p2_dev3_reference.json').read_text(encoding='utf-8'))
    x=report_pdf(r);text_and_verify(x,r)
    bad=deepcopy(r);bad['results'][0]['value']=999
    with pytest.raises(ValueError):report_pdf(bad)
