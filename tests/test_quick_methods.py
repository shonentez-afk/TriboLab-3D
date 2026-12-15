"""Sparse calculation parity and exact historical compatibility."""
import json
from hashlib import sha256
from copy import deepcopy
import pytest
from tribolab.quick_methods import quick_spec, quick_specs, calculate_quick
from tribolab.quick_contract import SHARED, OPTIONAL_DENSITY, WIDTH_B
from tribolab.multicalc import METHODS, verify_report
from test_thermal_material_dependencies import CONTRACT, ACTIVE, BLOCKED, scenario, report

def payload(mid):
    x=scenario(mid);s=quick_spec(METHODS[mid])
    shared={**x['bearing'],**x['grease'],'rpm':x['rpm'],'temperature_c':x['temperature_c']}
    return dict(id=mid,shared={f['key']:shared[f['key']] for f in s['shared'] if f.get('when')!='hot' or x['temperature_c']>70},
                params={f['key']:x['methods'][0]['params'][f['key']] for f in s['local'] if f['key'] in x['methods'][0]['params']})

def contextual_payload(mid):
    """The same independently reviewed arithmetic fixture with its own
    physical context. Never borrow another card's selected catalogue object.
    No unmeasured cavity is promoted to a confirmed capacity.
    """
    x=scenario(mid);q=payload(mid);b=x['bearing'];a=x['assembly']
    assert b['width_kind']=='B'
    oil='Синтетическое' if mid=='L-NSK-WIDE' else x['grease']['base_oil']
    q['context']=dict(node='insert' if a['family']=='pillow' else 'split',
        designation=b['designation'],housing_designation=a['designation'],
        family=b['family'],construction=b['construction'],
        bore_mm=b['bore_mm'],outer_mm=b['outer_mm'],width_mm=b['width_mm'],
        base_oil=oil,metal_cage=b['metal_cage'])
    if mid in ('Q-ASSEMBLY-FILL','Q-RENEW-ASSEMBLY'):
        q['params']['fill_mode']='aggregate'
    return q

@pytest.mark.parametrize('mid',ACTIVE)
def test_contextual_inventory_parity(mid):
    q=contextual_payload(mid)
    r=calculate_quick(q)
    original=report(scenario(mid))['results'][0]
    assert r['status']=='arithmetic',(mid,q,r)
    assert r['value']==original['value'],(mid,q,r,original)
    assert not r['production_approved'] and not r['applicability_verified']
    if mid in ('Q-ASSEMBLY-FILL','Q-RENEW-ASSEMBLY'):
        # These aggregate fixtures do not establish all separate capacities.
        assert r['fill_balance']['status']=='partial_balance'
        assert r['fill_balance']['total_mass_g'] is None

@pytest.mark.parametrize('mid',ACTIVE)
def test_formula_parity(mid):
    q=payload(mid);full=report(scenario(mid));r=calculate_quick(q)
    assert r['status']=='arithmetic',(mid,r)
    expected=full['results'][0]
    assert r['value']==expected['value'],(mid,r,expected)
    for k in ('kind','basis','unit','formula','planning','mass_equivalent_g'):
        assert r.get(k)==expected.get(k),(mid,k)
    assert r['input']=={'shared':q['shared'],'params':q['params']} and r['scope']=='formula_only'
    assert not r['production_approved'] and not r['applicability_verified'] and not r['report_compatible']
    assert 'scene' not in r and 'sha256' not in r and 'revision' not in r
    with pytest.raises(ValueError):verify_report(r)

@pytest.mark.parametrize('mid',ACTIVE)
def test_minimal_inputs_and_no_unrelated_context(mid):
    s=quick_spec(METHODS[mid]);q=payload(mid)
    for f in s['shared']:
        key=f['key'];y=deepcopy(q);y['shared'].pop(key,None)
        r=calculate_quick(y)
        if f.get('optional') or f.get('when')=='hot':
            assert r['status']=='arithmetic',(mid,key,r)
        else:
            assert r['status']=='missing_input' and r['value'] is None,(mid,key,r)
    for f in s['local']:
        if f['key'] not in q['params']:
            assert f.get('optional'),(mid,f)
            continue
        y=deepcopy(q);y['params'].pop(f['key'])
        r=calculate_quick(y)
        assert r['status']=='missing_input' and r['value'] is None,(mid,f,r)
    y=deepcopy(q);y['shared']['designation']='invented'
    with pytest.raises(ValueError):calculate_quick(y)
    y=deepcopy(q);y['params']['unexpected']=3
    with pytest.raises(ValueError):calculate_quick(y)

def test_inventory_and_projection():
    assert len(quick_specs())==100 and set(SHARED)==set(ACTIVE)
    b=CONTRACT['bearing_audit'];assert set(WIDTH_B)==set(b['explicit_width_B'])
    assert set(OPTIONAL_DENSITY)==set(CONTRACT['material_audit']['density_categories']['optional_mass_equivalent'])
    for mid in ACTIVE:
        expected=[k for k in ('bore_mm','outer_mm','width_mm') if mid not in b['dimensions'][k]['not_read']]
        if any(mid in CONTRACT['rpm_audit']['categories'][k] for k in ('scalar','trace','branch_guard')):expected.append('rpm')
        if any(mid in CONTRACT['temperature_audit']['categories'][k] for k in ('scalar','method_guard')):expected.append('temperature_c')
        if mid not in CONTRACT['material_audit']['density_categories']['not_read']:expected.append('density')
        if mid in b['direct_family_extra'] and not mid.startswith('T-NKE-'):expected.append('family')
        if mid=='T-NKE-INITIAL':expected.append('base_oil')
        assert list(SHARED[mid])==expected,mid
    for mid in BLOCKED:
        assert not quick_spec(METHODS[mid])['enabled']
        assert calculate_quick(dict(id=mid,shared={},params={}))['status']=='blocked_source'

def test_simple_and_refusals():
    for mid,value in [('Q-SKF-SIDE',41.4),('Q-SKF-RING',16.56)]:
        q=dict(id=mid,shared=dict(outer_mm=180,width_mm=46),params={})
        assert calculate_quick(q)['value']==value
        with pytest.raises(ValueError):calculate_quick({**q,'shared':{**q['shared'],'rpm':500}})
    q=dict(id='Q-FILL',shared=dict(density=.9),params=dict(capacity=200,fraction=30))
    assert calculate_quick(q)['value']==54
    q=dict(id='T-NKE-LIFE',shared=dict(bore_mm=100,rpm=500,temperature_c=71),params=dict(series='spherical:222'))
    assert calculate_quick(q)['status']=='out_of_domain'
    q=payload('T-NKE-INITIAL');q['shared']['temperature_c']=85
    assert calculate_quick(q)['status']=='missing_input'
    q['shared']['base_oil']='Синтетическое'
    assert calculate_quick(q)['status']=='out_of_domain'
    q['shared']['base_oil']='Минеральное'
    assert calculate_quick(q)['value']==825
    q=payload('Q-NACHI-INIT');q['shared']['density']=1.2
    assert calculate_quick(q)['status']=='out_of_domain'

def test_exact_r1_100_report_fingerprints():
    # Aggregate independently calculated from original R1 native artifact
    # 15632111801, and equal Ubuntu cef1b88 evidence (same numerical engine).
    hashes=[]
    for mid in ACTIVE:
        r=report(scenario(mid));assert verify_report(r)==r
        hashes.append(mid+' '+r['sha256'])
    for mid in BLOCKED:
        x=scenario('Q-FILL');x['methods']=[dict(id=mid,params={},conditions_confirmed=True)]
        r=report(x);hashes.append(mid+' '+r['sha256'])
    actual=sha256(('\n'.join(sorted(hashes))+'\n').encode()).hexdigest()
    assert actual=='f7554e268c2234e8660a79b62df20a42ad53f9abcb3154059324a57fd7a683b3'

def test_all_teaching_examples_match_independent_fixtures():
    from tribolab.protocol import canonical, MAX_LINE
    specs=quick_specs()
    assert len(specs)==100 and len(canonical(specs))<MAX_LINE//2
    for s in specs:
        mid=s['id']
        if mid in BLOCKED:
            assert 'example' not in s
            continue
        e=s['example'];q=payload(mid)
        assert e['scope']=='synthetic_teaching_only' and e['production_approved'] is False
        assert e['shared']==q['shared'] and e['params']==q['params'],mid
        r=calculate_quick(q)
        assert e['value']==r['value'] and e['unit']==r['unit'] and e['basis']==r['basis'],mid
