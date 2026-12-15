"""Generate reproducible per-method evidence from real dev5 calculations.

Not part of the production runtime. No network, no OEM/model bytes.
"""
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tests'))
from test_remaining_dependencies import manual_profile,ACTIVE,BLOCKED,DEV5_METHODS,scenario,report,CONTRACT
from test_dev6_field_contract import NEW,dev6_profile,dev6_pilot_cases

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    cases=[manual_profile(mid) for mid in ACTIVE]
    for mid in BLOCKED:
        x=scenario('Q-FILL');x['methods']=[dict(id=mid,params={},conditions_confirmed=True)]
        cases.append(dict(card=DEV5_METHODS[mid],report=report(x),manual_fields=[],assembly_profile=None))
    fields=[f for c in cases for f in c['manual_fields']]
    current=[dev6_profile(mid) for mid in NEW]
    current_fields=[f for c in current for f in c['manual_fields']]
    data=dict(schema='tribolab-dependency-evidence/1',source_blobs=CONTRACT['source_blobs'],historical_source_blobs=CONTRACT['historical']['source_blobs'],dev6_cases=current,dev6_pilots=dev6_pilot_cases(),dev6_new_manual_fields=len(current_fields),total_registry_fields=len(fields)+len(current_fields),
        active=len(ACTIVE),blocked=len(BLOCKED),manual_fields=len(fields),manual_probes=sum(len(f['probes']) for f in fields),
        cases=cases,engineering_applicability_proven=False,production_approved=False)
    assert len(cases)==100 and len(fields)==379
    assert len(current_fields)==23 and data['total_registry_fields']==CONTRACT['manual_audit']['field_counts']['total']==402
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(f"Dependency evidence: {len(ACTIVE)} active, {len(BLOCKED)} blocked, {len(fields)} fields, {data['manual_probes']} actual manual perturbations",flush=True)
if __name__=='__main__':main()
