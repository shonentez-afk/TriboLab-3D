"""Read-only inventory of actual method contracts and reference completeness."""
import argparse
import csv
import json
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from tribolab.multicalc import METHODS
from tribolab.quick_methods import quick_spec
from tribolab.engineering_store import EngineeringStore

GROUPS = {
    'plant': 'a1 a2 a3 a4 annual_hours done hours_day housing_temp operating_hours ppr_days share supports orientation ring_rotation dust moisture period system',
    'catalog': 'mass_kg nmax n_limit n_limit_verified inner_width r_limit temperature_limit exponent series row bf kf k_space c1 c2 c3 c4 c5 c6 c7 c8 x y ultage cage_reduction',
    'linked': 'dose interval initial_mass mass_rate t1 t2 t3 t4 l10',
    'geometry': 'capacity volume bearing_volume housing_volume additional_mass housing_left_volume housing_right_volume seal_left_volume seal_right_volume',
    'nomogram': 'a base_interval fb f_contact f_load f1 f2 f3 f4 f5 f6 f_dust f_moisture f_position f_temp f_vibration kb kn kp kr ks kt ku load_factor ta te tt',
    'load': 'p fr fa c_p c0_p load_ratio',
    'supplier': 'f10 gpf life',
    'source_choice': 'fraction bearing_fraction housing_fraction housing_left_fraction housing_right_fraction seal_left_fraction seal_right_fraction fill_mode initial_fraction allow_cold_extension cold_extension environment_factor increase multiplier limit',
    'calibration': 'before after cartridge stroke strokes tolerance peak_vibration',
    'oem_value': 'value v_ref',
    'evidence': 'zones_reference zones_confirmed basis_ref continuous_confirmed displacement displacement_ref distinct_zone distinct_zones equipment escape_confirmed exact_gl1 insert insert_confirmed interval_approved low_speed mineral_lithium old_removed other_factors_accounted pair_confirmed procedure_confirmed reading_ref row_confirmed saf same_volume scope_confirmed specific_housing standstill_confirmed system_confirmed unit_confirmed',
}
POLICY = {k: group for group, keys in GROUPS.items() for k in keys.split()}
assert len(POLICY) == sum(len(keys.split()) for keys in GROUPS.values())

def classify(mid, f, shared=False):
    k=f['key']
    if f.get('type')=='number' and f.get('min') is not None and f.get('min')==f.get('max'):
        return 'fixed'
    if shared:
        if k in ('rpm','temperature_c'):return 'plant'
        if k in ('bore_mm','outer_mm','width_mm','family','base_oil','density'):return 'catalog'
        raise ValueError(f'Unclassified shared input {mid}:{k}')
    if k=='c':return 'catalog' if mid=='L-FATIGUE-BASE' else 'nomogram'
    if k=='k':return 'nomogram' if mid=='Q-SKF-PRECISION-MANUAL' else 'source_choice'
    if k not in POLICY:raise ValueError(f'Unclassified input {mid}:{k}')
    return POLICY[k]

def inventory():
    rows=[]
    for mid,m in METHODS.items():
        q=quick_spec(m); quick={f['key'] for f in q['local']}
        for f in m['fields']:
            rows.append(dict(method=mid,name=m['name'],review=m['review'],field=f['key'],label=f['label'],unit=f.get('unit',''),kind='local',quick=f['key'] in quick,optional=bool(f.get('optional')),availability=classify(mid,f),source=m.get('source_url') or '',location=m['source_location']))
        for f in q['shared']:
            rows.append(dict(method=mid,name=m['name'],review=m['review'],field=f['key'],label=f['label'],unit=f.get('unit',''),kind='shared',quick=True,optional=bool(f.get('optional')),availability=classify(mid,f,True),source=m.get('source_url') or '',location=m['source_location']))
    return rows

def coverage():
    with TemporaryDirectory() as d:
        c=EngineeringStore(Path(d)/'audit.sqlite3').catalog()
    g=c['grease']; r=c['reference_library']['records']; b=[x for x in r if x['kind']=='bearing']
    has=lambda x,k:x.get(k) is not None and x.get(k)!=''
    count=lambda seq,keys:{k:sum(has(x,k) for x in seq) for k in keys}
    return dict(grease_total=len(g),grease=count(g,'density nlgi nu40 nu100 t_min t_max penetration penetration_min penetration_max base_oil thickener'.split()),both_viscosities=sum(has(x,'nu40') and has(x,'nu100') for x in g),both_temperature_limits=sum(has(x,'t_min') and has(x,'t_max') for x in g),density_temperature_metadata=sum(x.get('density_temperature_c') is not None for x in c['shell_gadus_meta'].values()),reference_records=len(r),bearing_records=len(b),bearing=count(b,'mass_kg dynamic_kn static_kn grease_limit_rpm mechanical_limit_rpm reference_rpm'.split()),bearing_mass_eligible=sum(x.get('source_level')=='manufacturer_web_text' and x.get('construction')=='open' and x.get('metal_cage') is True and has(x,'mass_kg') for x in b),nominal_size_records=len(c['bearing_sizes']['items']))

def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
    rows=inventory();local=[r for r in rows if r['kind']=='local'];quick=[r for r in local if r['quick']]
    result=dict(methods=len(METHODS),enabled=sum(quick_spec(m)['enabled'] for m in METHODS.values()),review=dict(Counter(m['review'] for m in METHODS.values())),full_local_occurrences=len(local),full_local_keys=len({r['field'] for r in local}),quick_local_occurrences=len(quick),quick_local_keys=len({r['field'] for r in quick}),quick_local_categories=dict(Counter(r['availability'] for r in quick)),catalog=coverage(),rows=rows)
    (a.output/'engineer-input-audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    with (a.output/'engineer-input-audit.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),delimiter=';');w.writeheader();w.writerows(rows)
    print(json.dumps({k:v for k,v in result.items() if k!='rows'},ensure_ascii=False,indent=2))

if __name__=='__main__':main()
