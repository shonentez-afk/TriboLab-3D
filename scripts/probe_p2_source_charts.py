"""Opt-in QA network probe, not part of the production release.
Only metadata leaves the disposable local cache: never publish OEM images/PDF.
Report availability separately from regression success and source approval.
"""
import importlib.util
import json
import platform
import sys
import tempfile
import time
from pathlib import Path
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('chart_probe_release', ROOT/'engine/tribolab/source_charts.py')
sc=importlib.util.module_from_spec(spec)
spec.loader.exec_module(sc)

def causes(exc):
    out=[]
    while exc is not None and len(out)<4:
        # Capture type/status/reason only, not response body or credentials.
        x={'type':type(exc).__name__}
        if getattr(exc,'code',None) is not None:x['http_status']=exc.code
        x['message']=str(exc)[:400]
        out.append(x)
        exc=exc.__cause__
    return out

def main(output):
    output.parent.mkdir(parents=True,exist_ok=True)
    results=[]
    with tempfile.TemporaryDirectory(prefix='p2-chart-live-') as tmp:
        root=Path(tmp)/'charts'
        store=sc.SourceChartStore(root)
        for key in ['jtekt-12-2','schaeffler-tpi176',*(k for k in sc.SOURCES if k not in ('jtekt-12-2','schaeffler-tpi176'))]:
            url,page,expected=sc.SOURCES[key]
            row=dict(id=key,url=url,page=page,expected_pages=expected,attempts=[],available=False)
            for attempt in range(2):
                start=time.monotonic()
                try:
                    r=store.fetch(key)
                    assert r['available'] and r['origin']=='catalog_download'
                    row.update({k:r[k] for k in ('available','pdf_page','pdf_pages','pdf_sha256','image_sha256','width','height')})
                    row['attempts'].append({'status':'success','elapsed_s':round(time.monotonic()-start,2)})
                    break
                except Exception as exc:
                    row['attempts'].append({'status':'failure','elapsed_s':round(time.monotonic()-start,2),'causes':causes(exc)})
            # Simulate a fresh service instance and forbid any network on read.
            with patch.object(sc,'download_pdf',side_effect=AssertionError('network on offline read')):
                cached=sc.SourceChartStore(root).get(key)
            row['offline_reopened']=bool(cached.get('available') and cached.get('image_sha256')==row.get('image_sha256'))
            results.append(row)
            print(json.dumps(row,ensure_ascii=False),flush=True)
            output.write_text(json.dumps({'platform':platform.platform(),'release_commit':'58ecc71daf33f78ab6998672e463bdfee5220c55','available':sum(r['available'] for r in results),'total':len(sc.SOURCES),'results':results,'note':'No OEM image or PDF is included; network availability is not approval.'},ensure_ascii=False,indent=2),encoding='utf-8')
    print('Available:',sum(r['available'] for r in results),'/',len(sc.SOURCES))


def probe_public_regional_publications(output):
    """Check separately published official country sites, not proxy/bypass.
    The release still uses the original pinned URL; no automatic fallback.
    """
    base,page,count=sc.SOURCES['schaeffler-tpi176']
    urls=[
        base.replace('www.schaeffler.de','www.schaeffler.be'),
        base.replace('www.schaeffler.de','www.schaeffler.es'),
        base.replace('www.schaeffler.de','www.schaeffler.fi'),
    ]
    rows=[]
    for url in urls:
        # Same fixed URL reader and edition/page checks. Stop on success.
        with tempfile.TemporaryDirectory(prefix='p2-sch-regional-') as tmp:
            pdf=Path(tmp)/'source.pdf';png=Path(tmp)/'page.png'
            row={'url':url,'page':page,'expected_pages':count,'status':'failure'}
            try:
                sc.download_pdf(url,pdf)
                n=sc.render_pdf(pdf,page,count,png)
                raw,size=sc.jpeg_image(png.read_bytes())
                import hashlib
                with pdf.open('rb') as f: digest=hashlib.file_digest(f,'sha256').hexdigest()
                row.update(status='success',pdf_pages=n,pdf_sha256=digest,image_size=list(size))
            except Exception as exc:row['causes']=causes(exc)
            rows.append(row)
            print(json.dumps(row,ensure_ascii=False),flush=True)
            output.parent.mkdir(parents=True,exist_ok=True)
            output.write_text(json.dumps({'platform':platform.platform(),'regional_publications':rows,'note':'No OEM PDF or image exported. Production URL unchanged.'},ensure_ascii=False,indent=2),encoding='utf-8')
            if row['status']=='success':break

if __name__=='__main__':probe_public_regional_publications(Path(sys.argv[1]))

