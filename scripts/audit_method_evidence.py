"""Emit an auditable per-card inventory after regression tests pass."""
import argparse
import csv
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tests'))
from test_method_evidence import CONTROLS,BLOCKED,fixture
from tribolab.multicalc import METHODS,make_report,verify_report
from tribolab.protocol import canonical
from math import isclose

def main(output):
    output.mkdir(parents=True,exist_ok=True)
    assert set(CONTROLS)==set(METHODS) and len(METHODS)==100
    records=[]
    for mid in sorted(METHODS):
        m=METHODS[mid];x,expected=fixture(mid);report=make_report(x);r=report['results'][0]
        assert verify_report(report)==report
        if mid in BLOCKED:
            assert r['status']=='blocked_source' and r['value'] is None
        else:
            assert r['status']=='conditional' and isclose(r['value'],expected,rel_tol=1e-6,abs_tol=.03 if mid=='Q-SKF-VOL' else 1e-8)
        records.append(dict(method_id=mid,name=m['name'],card_revision=m['revision'],
          handbook_sections=m['handbook_sections'],scope='handbook_v1' if m['handbook_sections'] else 'future_research_outside_handbook',source_url=m['source_url'],
          source_locator_as_recorded=m['source_location'],source_review=m['review'],supplemental_source_evidence=m.get('source_evidence'),
          source_edition_scope_status=('engineering_not_oem' if m['review']=='analytical' else 'blocked' if mid in BLOCKED else 'existing_page_review' if m['review']=='page_reviewed' else 'source_specific_review_or_manual_evidence_still_required'),
          formula=m['formula'],result_kind=m['kind'],basis=m['basis'],output_unit=m['unit'],
          field_specs=m['fields'],requirements=m['needs'],conditions_and_limitations=m['notes'],scene=m['planned_scene'],
          expected_status='blocked_source' if mid in BLOCKED else 'conditional',expected_value=expected,
          actual_status=r['status'],actual_value=r['value'],fixture_kind='synthetic_or_handbook_arithmetic_not_OEM_approval',
          input=report['input'],trace=r['trace'],fill_balance=r.get('fill_balance'),supplemental_outputs={k:r[k] for k in ('planning','mass_equivalent_g') if k in r and r[k] is not None},passport_sha256=report['sha256']))
    payload=dict(schema='tribolab-method-evidence/2',count=len(records),active=len(records)-len(BLOCKED),
      blocked=len(BLOCKED),disclaimer='Arithmetic/guard coverage only; original source edition, legal reuse and physical applicability are not certified by passing tests.',methods=records)
    (output/'method-evidence.json').write_bytes(canonical(payload))
    cols=['method_id','name','card_revision','handbook_sections','scope','source_url','source_locator_as_recorded','source_review','supplemental_source_evidence','source_edition_scope_status','formula','result_kind','basis','output_unit','field_specs','requirements','conditions_and_limitations','expected_status','expected_value','actual_status','actual_value','supplemental_outputs','passport_sha256']
    with (output/'method-evidence.csv').open('w',encoding='utf-8-sig',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=cols,extrasaction='ignore',delimiter=';')
        writer.writeheader()
        for row in records:writer.writerow({k:json.dumps(v,ensure_ascii=False) if isinstance(v,(list,dict)) else v for k,v in row.items()})
    print(f'Method evidence: {len(records)} controls; {len(BLOCKED)} expected blocks; no promotion of source status')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();main(a.output)
