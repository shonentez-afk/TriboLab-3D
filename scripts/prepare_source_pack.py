"""Prepare a PRIVATE, authorized offline source-page pack before packaging.

Usage (after PyInstaller, before Tauri packaging):
  python scripts/prepare_source_pack.py --input C:/licensed-catalogs --output dist/tribolab-engine/source-charts --authorized

Input files are named after the chart IDs: e.g. ntn-11-2.pdf and
ntn-9-factors.pdf. Each local PDF must be the exact catalogue edition
recorded in source_charts.SOURCES. For other individual charts, use
<id>.png/.jpg/.jpeg/.webp with the exact original figure or page.
The operator is responsible for rights and visual source verification.
No downloads and no public-repository changes occur in this script.
"""
import argparse
import hashlib
from pathlib import Path
import sys
import tempfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'engine'))
from tribolab import source_charts as sc

def prepare(source,output):
    if not source.is_dir():raise ValueError('Input directory does not exist')
    store=sc.SourceChartStore(output)
    ready=[]
    for id in sorted(sc.KNOWN):
        matches=[source/(id+ext) for ext in ('.pdf','.png','.jpg','.jpeg','.webp') if (source/(id+ext)).is_file()]
        if not matches:continue
        if len(matches)!=1:raise ValueError('Multiple files for '+id)
        path=matches[0]
        if path.suffix=='.pdf':
            spec=sc.SOURCES.get(id)
            if not spec:raise ValueError('PDF page not fixed: export the exact reviewed figure for '+id)
            url,page,expected=spec
            with tempfile.TemporaryDirectory() as tmp:
                png=Path(tmp)/'page.png'
                count=sc.render_pdf(path,page,expected,png)
                with path.open('rb') as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
                row=store.store(id,png.read_bytes(),'local_catalog',path.name,
                                pdf_url=url,pdf_page=page,pdf_pages=count,pdf_sha256=sha)
        else:
            row=store.store(id,path.read_bytes(),'local_catalog',path.name)
        if not row['available']:raise ValueError('Invalid source page '+id)
        ready.append(id)
    if not ready:raise ValueError('No authorized original pages were provided')
    print('Local source pack: '+', '.join(ready))
    print('Missing source pages: '+', '.join(sorted(sc.KNOWN-set(ready))))
    return ready

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input',required=True,type=Path)
    p.add_argument('--output',required=True,type=Path)
    p.add_argument('--authorized',action='store_true',help='Confirm authority to copy the supplied pages into this local build')
    a=p.parse_args()
    if not a.authorized:p.error('Authorized original pages and explicit confirmation are required')
    prepare(a.input,a.output)
