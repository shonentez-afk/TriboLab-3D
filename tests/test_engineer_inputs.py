from scripts.audit_engineer_inputs import inventory, coverage
from tribolab.multicalc import METHODS
from tribolab.quick_methods import quick_spec

def test_inventory_covers_real_method_contracts_without_fallback():
    rows=inventory()
    local=[r for r in rows if r['kind']=='local']
    shared=[r for r in rows if r['kind']=='shared']
    expected={(mid,f['key']) for mid,m in METHODS.items() for f in m['fields']}
    assert {(r['method'],r['field']) for r in local}==expected
    expected_shared={(mid,f['key']) for mid,m in METHODS.items() for f in quick_spec(m)['shared']}
    assert {(r['method'],r['field']) for r in shared}==expected_shared
    assert {(r['method'],r['field']) for r in local if r['quick']}=={(mid,f['key']) for mid,m in METHODS.items() for f in quick_spec(m)['local']}
    assert all(r['availability'] for r in rows)
    # Same key has different meanings in different methods.
    by={(r['method'],r['field']):r['availability'] for r in local}
    assert by['L-FATIGUE-BASE','c']=='catalog'
    assert by['Q-SNR','c']=='nomogram'
    assert by['T-SKF','n_limit_verified']=='catalog'
    for mid in ('Q-ASSEMBLY-FILL','Q-RENEW-ASSEMBLY'):
        for zone in ('housing_left','housing_right','seal_left','seal_right'):
            assert by[mid,zone+'_volume']=='geometry'
            assert by[mid,zone+'_fraction']=='source_choice'
        assert by[mid,'fill_mode']=='source_choice'
        assert by[mid,'zones_reference']==by[mid,'zones_confirmed']=='evidence'

def test_readonly_catalog_coverage():
    c=coverage()
    assert c['grease_total']>=c['both_viscosities']>=0
    assert c['bearing_records']>=c['bearing_mass_eligible']>=0
    assert c['bearing_records']>=c['bearing']['grease_limit_rpm']>=0
