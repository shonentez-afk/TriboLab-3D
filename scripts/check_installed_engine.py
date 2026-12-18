"""Check the exact installed sidecar, independently of WebView2 automation."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile
from hashlib import sha256

ROOT=Path(__file__).resolve().parents[1]

def check(exe,output):
    engine=exe.resolve().parent/'sidecar'/'tribolab-engine'/'tribolab-engine.exe'
    if not engine.is_file():raise RuntimeError('Installed engine not found')
    old=json.loads((ROOT/'tests/fixtures/p2_dev1_ci_report.json').read_text(encoding='utf-8'))
    old2=json.loads((ROOT/'tests/fixtures/p2_dev2_reference.json').read_text(encoding='utf-8'))
    old3=json.loads((ROOT/'tests/fixtures/p2_dev3_reference.json').read_text(encoding='utf-8'))
    ops=[('desktop.hello',{}),('method.list',{}),('report.import',{'raw':json.dumps(old,ensure_ascii=False)}),('report.calculate',old['input']),('catalog.list',{}),('report.import',{'raw':json.dumps(old2,ensure_ascii=False)}),('report.import',{'raw':json.dumps(old3,ensure_ascii=False)}),('source.chart.status',{}),('source.chart.get',{'id':'ntn-11-2'}),('source.chart.get',{'id':'skf-b4-table1'}),('source.chart.get',{'id':'skf-b4-table2'})]
    lines=[json.dumps(dict(protocol=1,request_id=str(i),method=m,params=p),ensure_ascii=False).encode('utf-8') for i,(m,p) in enumerate(ops)]
    with tempfile.TemporaryDirectory(prefix='tribolab-engine-qa-') as tmp:
        db=Path(tmp)/'кириллица'
        proc=subprocess.run([str(engine),'--db-root',str(db)],input=b'\n'.join(lines)+b'\n',stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=60)
        assert proc.returncode==0,proc.stderr.decode('utf-8',errors='replace')
        rows=[json.loads(line) for line in proc.stdout.splitlines()]
        assert len(rows)==len(ops) and all(x['ok'] and x['protocol']==1 and x['request_id']==str(i) for i,x in enumerate(rows)),rows
        assert rows[0]['result']['transport']=='stdio'
        assert len(rows[1]['result'])==rows[0]['result']['methods'] and len(rows[1]['result'])>=87
        assert rows[5]['result']['sha256']==old2['sha256']
        assert rows[6]['result']['sha256']==old3['sha256']
        assert rows[2]['result']['sha256']==old['sha256']
        values={x['method_id']:x['value'] for x in rows[3]['result']['results']}
        assert abs(values['Q-SKF-SIDE']-41.4)<1e-8 and abs(values['Q-SKF-RING']-16.56)<1e-8
        assert len(rows[4]['result']['grease'])>=6
        charts=rows[7]['result']
        expected={'ntn-11-2','ntn-9-factors','jtekt-12-2','nachi-8-37','snr-fb','snr-c','skf-b4-2','skf-b4-table1','skf-b4-table2','nsk-11-2','schaeffler-tpi176'}
        assert {c['id'] for c in charts if c['can_fetch']}==expected,charts
        manual={'kluber-f10','skf-gpf','skf-precision','skf-precision-interval','stle-7-8'}
        assert {c['id'] for c in charts if not c['can_fetch']}==manual,charts
        assert len(charts)==len(expected|manual),charts
        assert all('image' not in c for c in charts),charts
        by_id={c['id']:c for c in charts}
        for chart_id,row_index in [('ntn-11-2',8),('skf-b4-table1',9),('skf-b4-table2',10)]:
            assert {k:v for k,v in rows[row_index]['result'].items() if k!='image'}==by_id[chart_id]
        for chart_id,page in [('skf-b4-table1',115),('skf-b4-table2',117)]:
            assert by_id[chart_id]['page']==page and by_id[chart_id]['source_url']==by_id['skf-b4-2']['source_url'],by_id[chart_id]
        assert (db/'projects.sqlite3').is_file() and (db/'projects-engineering.sqlite3').is_file()
        # Test the packaged dedicated mode on a separate, nonexistent root.
        # It must preserve the same source contract and reject all non-source
        # operations, even the legacy foundation methods.
        isolated=Path(tmp)/'источники-без-базы'
        source_ops=[('source.chart.status',{}),('source.chart.get',{'id':'ntn-11-2'}),
                    ('source.chart.fetch',{'id':'kluber-f10'}),('desktop.hello',{}),
                    ('report.calculate',old['input']),('hello',{}),('backup.export',{}),
                    ('source.chart.fetch',{'id':'ntn-11-2','url':'https://example.invalid/'})]
        wire=b'\n'.join(json.dumps(dict(protocol=1,request_id=str(i),method=method,params=params),ensure_ascii=False).encode('utf-8') for i,(method,params) in enumerate(source_ops))+b'\n'
        src_proc=subprocess.run([str(engine),'--db-root',str(isolated),'--source-only'],input=wire,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=60)
        assert src_proc.returncode==0,src_proc.stderr.decode('utf-8',errors='replace')
        src_rows=[json.loads(line) for line in src_proc.stdout.splitlines()]
        assert len(src_rows)==len(source_ops) and all(x['protocol']==1 and x['request_id']==str(i) for i,x in enumerate(src_rows))
        assert src_rows[0]['ok'] and src_rows[0]['result']==charts
        assert src_rows[1]['ok'] and src_rows[1]['result']==rows[8]['result']
        assert all(not x['ok'] and x['error']['code']=='invalid_request' for x in src_rows[2:]),src_rows[2:]
        assert not isolated.exists(),'Source-only worker opened or wrote an engineering database'

    output.parent.mkdir(exist_ok=True,parents=True)
    output.write_text(json.dumps({'status':'success','engine_sha256':sha256(engine.read_bytes()).hexdigest(),'checks':['stdio handshake','expanded registry','dev1/dev2/dev3 passport exact replay','SKF side/ring','catalog','offline source chart status and read (11 fixed pages, 5 manual; independent SKF table pages 115 and 117)','Cyrillic SQLite path','source-only packaged worker: same inventory, non-source requests rejected, no databases','EOF exit'],'revision':rows[0]['result']['revision']},ensure_ascii=False,indent=2),encoding='utf-8')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--exe',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();check(a.exe,a.output)
