from tribolab.method_scope import BY_ID, method_scope
from tribolab.quick_methods import quick_specs
from tribolab.multicalc import METHODS
from tribolab.reference_library import reference_library
from tribolab.bearing_sizes import bearing_sizes
from tribolab.protocol import canonical, MAX_LINE

def test_scope_all_methods():
    assert set(BY_ID)==set(METHODS)
    assert len(BY_ID)==100
    assert BY_ID['Q-SKF-SIDE']==BY_ID['Q-SKF-RING']=='bearing'
    assert BY_ID['Q-HOUSING-SIDE']=='assembly'
    assert BY_ID['Q-SNR-HOUSING-FILL']=='housing'
    assert BY_ID['Q-NSK-SAF']=='bearing'
    assert method_scope(METHODS['Q-NSK-SAF'])['mounting']=='housing_required'
    assert BY_ID['Q-KOYO-INSERT-FACTORY']=='insert'
    assert BY_ID['Q-SEAL-FILL']=='seal'
    assert BY_ID['Q-FAG-LIMITED']=='limited'
    for s in quick_specs():
        assert s['scope_info']==method_scope(METHODS[s['id']])
        if s['enabled']:
            assert set(s['scope_info']['volume_inputs'])<={f['key'] for f in s['local']},s['id']

def test_reference_inventory_and_semantics():
    lib=reference_library();rows=lib['records'];idx={r['id']:r for r in rows}
    assert len(idx)==len(rows)
    assert sum(lib['counts'].values())==len(rows)
    assert lib['audit']['prior_total']==422
    assert lib['audit']['units']==172
    assert len(bearing_sizes()['items'])==656
    assert all(r['source_locator'] for r in rows)
    assert all(r['source_url'].startswith('https://') for r in rows if r['source_level']!='prior_reference')
    assert all(not r['source_url'] for r in rows if r['source_level']=='prior_reference')
    assert not any('github.com/shonentez-afk/lubrica' in str(r).lower() for r in rows)
    assert 'upstream' not in lib
    assert all('free_volume_cm3' not in r for r in rows)
    assert idx['oem:SKF:22216 EK']['mass_kg']==2.05
    assert idx['oem:SKF:22216 EK']['dimensions_mm']==dict(bore_mm=80,outer_mm=140,width_mm=33)
    assert idx['oem:SKF:22216 EK']['construction']=='open' and idx['oem:SKF:22216 EK']['metal_cage'] is True
    assert idx['oem:NSK:6205']['mass_kg']==.129
    assert idx['oem:NSK:6205']['grease_limit_rpm']==15000
    assert idx['oem:NSK:UK205D1']['dimensions_mm']==dict(bore_mm=25,outer_mm=52,width_mm=23,outer_ring_width_mm=17,overall_width_mm=35,shaft_mm=20)
    assert idx['oem:SNR:SNC205']['quantities'][0]['unit']=='cm3'
    assert idx['oem:SNR:SNOE220CAL']['quantities'][0]['operation']=='oil_fill'
    assert idx['prior-zlg:306']['quantities'][0]['scope']=='bearing_point'
    assert all(q['value']>0 and q['unit'] in ('g','cm3') for r in rows for q in r.get('quantities',[]))
    assert not any(r['source_level']=='prior_reference' and r.get('width_kind')=='B' for r in rows)
    assert len(canonical(lib))<MAX_LINE//2
