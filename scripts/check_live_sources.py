"""Optional hosted Windows diagnostic: real fixed OEM downloads via installed sidecar.
Publishes provenance and validation outcomes only, never PDF or image contents.
An available page proves technical retrieval/cache, not engineering approval.
"""
import argparse
import base64
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import tempfile
import time

from PIL import Image

EXPECTED = {
    'ntn-11-2': 5, 'ntn-9-factors': 1, 'jtekt-12-2': 65,
    'nachi-8-37': 260, 'snr-fb': 96, 'snr-c': 97, 'skf-b4-2': 114,
    'skf-b4-table1': 115, 'skf-b4-table2': 117, 'nsk-11-2': 116,
    'schaeffler-tpi176': 99,
}
# Independent expected provenance: the same indexed TPI 176 English edition.
SCHAEFFLER_PRIMARY = 'https://www.schaeffler.de/remotemedien/media/_shared_media/08_media_library/01_publications/schaeffler_2/tpi/downloads_8/tpi_176_de_en.pdf'
SCHAEFFLER_MIRRORS = (
    'https://www.schaeffler.us/remotemedien/media/_shared_media/08_media_library/01_publications/schaeffler_2/tpi/downloads_8/tpi_176_de_en.pdf',
    'https://www.schaeffler.co.uk/remotemedien/media/_shared_media/08_media_library/01_publications/schaeffler_2/tpi/downloads_8/tpi_176_de_en.pdf',
)
MANUAL = {'kluber-f10', 'skf-gpf', 'skf-precision', 'skf-precision-interval', 'stle-7-8'}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def rpc(engine, root, method, params, timeout=32):
    packet = json.dumps(dict(protocol=1, request_id='live-qa', method=method, params=params))
    proc = subprocess.run([str(engine), '--db-root', str(root), '--source-only'], input=(packet+'\n').encode('utf-8'),
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout)
    require(proc.returncode == 0, 'sidecar exited with nonzero status')
    rows = proc.stdout.splitlines()
    require(len(rows) == 1, 'unexpected sidecar response count')
    row = json.loads(rows[0])
    require(row.get('protocol') == 1 and row.get('request_id') == 'live-qa' and isinstance(row.get('ok'), bool),
            'unexpected sidecar response envelope')
    return row


def verify_page(row, chart_id, source_url):
    require(row.get('id') == chart_id and row.get('available') is True, 'wrong or unavailable page')
    require(row.get('origin') == 'catalog_download' and row.get('bundled') is False, 'not a fresh catalogue retrieval')
    require(row.get('pdf_page') == EXPECTED[chart_id] and row.get('page') == EXPECTED[chart_id], 'wrong PDF page')
    if chart_id == 'schaeffler-tpi176':
        require(source_url == SCHAEFFLER_PRIMARY, 'unexpected primary TPI 176 URL')
        require(row.get('pdf_url') in (SCHAEFFLER_PRIMARY, *SCHAEFFLER_MIRRORS), 'unapproved TPI 176 mirror')
        require(row.get('pdf_pages') == 228, 'wrong TPI 176 edition')
    else:
        require(row.get('pdf_url') == source_url, 'wrong PDF URL')
    require(row.get('source_url') == source_url, 'wrong primary URL')
    require(isinstance(row.get('pdf_pages'), int) and row['pdf_pages'] >= EXPECTED[chart_id], 'invalid page count')
    for key in ('pdf_sha256', 'image_sha256'):
        require(re.fullmatch(r'[0-9a-f]{64}', str(row.get(key, ''))) is not None, 'invalid '+key)
    raw = base64.b64decode(row['image'], validate=True)
    require(len(raw) <= 600*1024 and hashlib.sha256(raw).hexdigest() == row['image_sha256'], 'JPEG digest mismatch')
    with Image.open(io.BytesIO(raw)) as im:
        require(im.format == 'JPEG' and im.size == (row['width'], row['height']) and min(im.size) >= 2, 'invalid JPEG metadata')
        im.verify()
    return {k: row[k] for k in ('pdf_url', 'pdf_page', 'pdf_pages', 'pdf_sha256', 'image_sha256', 'width', 'height')}


def safe_error(row):
    # The backend uses fixed human-readable error messages; never emit payloads/tracebacks.
    error = row.get('error')
    if isinstance(error, dict):
        error = error.get('message', '')
    return str(error or 'request failed')[:350]


def check(exe, output):
    engine = exe.resolve().parent/'sidecar'/'tribolab-engine'/'tribolab-engine.exe'
    output.parent.mkdir(exist_ok=True, parents=True)
    report = {'status': 'running', 'scope': 'hosted Windows installed engine, explicit fetch; no visual OEM approval',
              'expected': len(EXPECTED), 'manual_only': sorted(MANUAL), 'pages': [],
              'artifact_policy': 'metadata only; temporary database removed after test'}

    def write():
        output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')

    write()
    try:
        require(engine.is_file(), 'installed engine not found')
        report['engine_sha256'] = hashlib.sha256(engine.read_bytes()).hexdigest()
        with tempfile.TemporaryDirectory(prefix='tribolab-live-qa-') as tmp:
            root = Path(tmp)/'оригиналы'
            status = rpc(engine, root, 'source.chart.status', {})
            require(status['ok'], 'initial source status failed')
            by_id = {c['id']: c for c in status['result']}
            require(set(by_id) == set(EXPECTED)|MANUAL, 'unexpected source inventory')
            require(len(by_id) == len(status['result']), 'duplicate source inventory')
            require(all('image' not in s for s in by_id.values()), 'status leaked image payload')
            require(all(by_id[id]['can_fetch'] and by_id[id]['page'] == page for id,page in EXPECTED.items()), 'wrong fixed page inventory')
            require(all(not by_id[id]['can_fetch'] for id in MANUAL), 'unexpected manual source capability')
            for chart_id, page in EXPECTED.items():
                started = time.monotonic()
                entry = {'id': chart_id, 'page': page, 'source_url': by_id[chart_id]['source_url']}
                report['pages'].append(entry)
                try:
                    row = rpc(engine, root, 'source.chart.fetch', {'id': chart_id})
                    if not row['ok']:
                        entry.update(status='unavailable', reason=safe_error(row))
                    else:
                        entry.update(verify_page(row['result'], chart_id, entry['source_url']))
                        # A distinct process reopens the local page, using get only.
                        cached = rpc(engine, root, 'source.chart.get', {'id': chart_id}, timeout=15)
                        require(cached['ok'], 'cache read failed')
                        require(verify_page(cached['result'], chart_id, entry['source_url']) ==
                                {k: entry[k] for k in ('pdf_url','pdf_page','pdf_pages','pdf_sha256','image_sha256','width','height')},
                                'cache metadata changed after restart')
                        entry.update(status='retrieved', cache_after_restart=True)
                except subprocess.TimeoutExpired:
                    entry.update(status='timeout', reason='sidecar request timed out')
                except Exception as exc:
                    # Only our contract-check messages or exception type, never raw image data.
                    entry.update(status='contract_error', reason=(str(exc)[:180] if type(exc) is ValueError else type(exc).__name__))
                entry['seconds'] = round(time.monotonic()-started, 2)
                write()
            final = rpc(engine, root, 'source.chart.status', {})
            require(final['ok'], 'final source status failed')
            after = {c['id']: c for c in final['result']}
            require(all('image' not in s for s in after.values()), 'status leaked image payload')
            for entry in report['pages']:
                if entry['status'] == 'retrieved':
                    require(after[entry['id']]['available'] and after[entry['id']]['image_sha256'] == entry['image_sha256'],
                            'final available source mismatch')
            report['retrieved'] = sum(e['status']=='retrieved' for e in report['pages'])
            report['unavailable'] = sum(e['status'] in {'unavailable','timeout'} for e in report['pages'])
            report['contract_errors'] = sum(e['status']=='contract_error' for e in report['pages'])
            report['status'] = ('contract_error' if report['contract_errors'] else
                                'success' if report['retrieved']==len(EXPECTED) else
                                'partial' if report['retrieved'] else 'unavailable')
    except Exception as exc:
        report['status'] = 'contract_error'
        report['reason'] = str(exc)[:180] if type(exc) is ValueError else type(exc).__name__
    finally:
        write()
    print('Live OEM diagnostic:', report['status'], 'retrieved:', report.get('retrieved', 0), '/', len(EXPECTED))
    if report['status'] == 'contract_error':
        raise SystemExit(1)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--exe', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    check(args.exe, args.output)
