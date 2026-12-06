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

def test_supplemental_capacity_oem_sources():
    from tribolab.reference_capacity_oem import capacity_oem_rows
    from tribolab.reference_library_data import DATA
    from tribolab.quick_methods import calculate_quick
    from math import pi,isclose
    rows=capacity_oem_rows()
    assert len(rows)==14
    assert len({r['id'] for r in rows})==14
    assert not {r['id'] for r in rows}&{r['id'] for r in DATA['records']}
    assert {r['id'] for r in rows}<={r['id'] for r in reference_library()['records']}
    assert sum(r['family']=='spherical' for r in rows)==9
    assert sum(r['family']=='ball' for r in rows)==5
    assert all(r['construction']=='open' and r['metal_cage'] is True and r['width_kind']=='B' for r in rows)
    assert all(r['source_level']=='manufacturer_web_text' and 'skf.com/' in r['source_url'] for r in rows)
    assert {r['designation'] for r in rows if r.get('capacity_evidence_url')}=={'22208 EK','22218 EK','22220 EK'}
    assert all('motion-industries/' in r['capacity_evidence_url'] for r in rows if 'capacity_evidence_url' in r)
    for r in rows:
        d,D,B=(r['dimensions_mm'][k] for k in ('bore_mm','outer_mm','width_mm'))
        expected=pi*B*(D*D-d*d)/4000-r['mass_kg']/.0078
        actual=calculate_quick(dict(id='Q-SKF-VOL',shared=r['dimensions_mm'],params=dict(mass_kg=r['mass_kg'])))
        assert actual['status']=='arithmetic' and actual['unit']=='cm3' and actual['production_approved'] is False,r['id']
        assert expected>0 and isclose(actual['value'],expected,abs_tol=1e-8),r['id']
    by_id={r['id']:r for r in rows}
    assert by_id['oem:SKF:22220 EK']['mass_kg']==4.736
    assert by_id['oem:SKF:6205']['mass_kg']==.125
    assert by_id['oem:SKF:22220 EK']['dimensions_mm']==dict(bore_mm=100,outer_mm=180,width_mm=46)
    assert by_id['oem:SKF:22208 EK']['mass_kg']==.509
    assert by_id['oem:SKF:22208 E']['mass_kg']==.521
