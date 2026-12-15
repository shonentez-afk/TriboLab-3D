"""Audit only reviewed UI arithmetic exceptions; no changes to report execution."""
from copy import deepcopy
from hashlib import sha1
import json
from pathlib import Path
import pytest
from tribolab.assembly import ASSEMBLY_REV, ASSEMBLY_REVISIONS, Assembly
from tribolab.multicalc import METHODS, DEV5_METHODS, BEARINGS, GREASES, MultiInput, make_report, verify_report

ROOT=Path(__file__).resolve().parents[1]
CONTRACT=json.loads((ROOT/'apps/desktop/src/comparison_dependencies.json').read_text(encoding='utf-8'))
PARAMS={
    'PLAN-STROKE':dict(before=100,after=112,strokes=10,dose=12,tolerance=.1),
    'PLAN-VOLUME-RATE':dict(mass_rate=12,basis_ref='Synthetic QA arithmetic'),
    'PLAN-EQUIVALENT-LOAD':dict(fr=10,fa=2,x=1,y=2,basis_ref='Synthetic QA arithmetic'),
}
FILL_PARAMS={
    'Q-FILL':dict(capacity=200,fraction=30),
    'Q-RENEW':dict(capacity=200,fraction=30,old_removed='yes'),
    'Q-ASSEMBLY-FILL':dict(bearing_volume=200,bearing_fraction=30,housing_volume=300,housing_fraction=20,additional_mass=5,distinct_zones='yes'),
    'Q-RENEW-ASSEMBLY':dict(bearing_volume=200,bearing_fraction=30,housing_volume=300,housing_fraction=20,additional_mass=5,distinct_zones='yes',old_removed='yes'),
    'Q-SEAL-FILL':dict(volume=20,fraction=30,distinct_zone='yes'),
}

def test_contract_source_revision_and_registry_coverage():
    assert CONTRACT['schema']==1 and CONTRACT['fallback']=='full_context'
    assert CONTRACT['report_revision']==ASSEMBLY_REV
    assert tuple(CONTRACT['historical_study_revisions'])+(CONTRACT['report_revision'],)==ASSEMBLY_REVISIONS
    assert len(METHODS)==100
    assert sum(c['review']=='blocked_source' for c in METHODS.values())==11
    assert set(CONTRACT['pilots'])==set(PARAMS)|set(FILL_PARAMS)
    assert len(set(METHODS)-set(CONTRACT['pilots']))==92
    categories=CONTRACT['rpm_audit']['categories']
    assert {k:len(v) for k,v in categories.items()}==dict(not_read=61,scalar=9,trace=5,positive_guard=11,branch_guard=3,blocked=11)
    flattened=[mid for group in categories.values() for mid in group]
    assert len(flattened)==len(set(flattened))==len(METHODS)==100
    assert set(flattened)==set(METHODS)
    assert set(categories['blocked'])=={mid for mid,c in METHODS.items() if c['review']=='blocked_source'}
    assert set(CONTRACT['pilots'])<=set(categories['not_read'])
    assert all('rpm_positive' not in METHODS[mid]['needs'] for mid in categories['not_read'])
    assert all('rpm_positive' in METHODS[mid]['needs'] for mid in categories['positive_guard'])
    assert CONTRACT['rpm_audit']['all_other_shared_fields']=='full_context'
    # Guard the actual audited source, not a scalar or the needs list alone.
    # Windows checkout may convert LF to CRLF.
    for path,expected in CONTRACT['source_blobs'].items():
        raw=(ROOT/path).read_bytes().replace(b'\r\n',b'\n')
        blob=sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()
        assert blob==expected, f'Review dependency contract before changing {path}'
    for mid,pilot in CONTRACT['pilots'].items():
        c=METHODS[mid]
        assert pilot['ignored']==['rpm']
        for k in ('revision','kind','review','needs','handler'):
            assert c[k]==pilot[k],(mid,k,c[k],pilot[k])
        assert c['review']=='analytical'
        historical=CONTRACT['historical']['pilots'][mid]
        for k in ('revision','kind','review','needs','handler'):
            assert DEV5_METHODS[mid][k]==historical[k],(mid,k)

def sample(mid,family='bare',rpm=500):
    return dict(bearing=deepcopy(BEARINGS[0]),grease=deepcopy(GREASES[0]),
        rpm=rpm,temperature_c=60,same_grease=None,grease_compatible=None,
        assembly=Assembly(family=family).model_dump(mode='json'),
        methods=[dict(id=mid,params=PARAMS[mid],conditions_confirmed=False)])

@pytest.mark.parametrize('mid',list(PARAMS))
@pytest.mark.parametrize('family',['bare','split'])
def test_exact_result_independent_of_valid_rpm_but_not_full_passport(mid,family):
    inp=sample(mid,family)
    base=make_report(MultiInput.model_validate(inp))
    assert base['results'][0]['status']=='conditional',base['results'][0]
    assert verify_report(base)==base
    for rpm in (0,1,700,1e7):
        other=make_report(MultiInput.model_validate({**inp,'rpm':rpm}))
        assert other['results']==base['results'],(mid,family,rpm)
        assert other['sha256']!=base['sha256']
        assert other['input']['rpm']==rpm
    for bad in (-1,1e7+1,None):
        with pytest.raises(ValueError):MultiInput.model_validate({**inp,'rpm':bad})

@pytest.mark.parametrize('mid',list(PARAMS))
def test_temperature_range_is_still_a_dependency(mid):
    inp=sample(mid)
    inp['grease'].update(t_min=-20,t_max=80)
    assert make_report(MultiInput.model_validate(inp))['results'][0]['status']=='conditional'
    inp['temperature_c']=90
    assert make_report(MultiInput.model_validate(inp))['results'][0]['status']=='out_of_domain'

def test_density_conversion_keeps_density_dependency():
    inp=sample('PLAN-VOLUME-RATE')
    before=make_report(MultiInput.model_validate(inp))['results'][0]
    inp['grease']['density']=1.2
    after=make_report(MultiInput.model_validate(inp))['results'][0]
    assert before['status']==after['status']=='conditional'
    assert before['value']!=after['value']
    inp['grease']['density']=None
    assert make_report(MultiInput.model_validate(inp))['results'][0]['status']=='missing_input'


def fill_sample(mid,family='split'):
    b=deepcopy(BEARINGS[0])
    b.update(serviceable=True,housing_applicable=True)
    a=Assembly(family=family)
    if family!='bare':
        a=Assembly(family=family,bearing_ref={k:b[k] for k in ('designation','family','bore_mm','outer_mm','width_mm')},
            reference='Synthetic measured QA only',origin='assumed',bearing_volume=200,
            housing_left_volume=150,housing_right_volume=150,seal='contact',
            seal_zone='seal_left',seal_left_volume=20,seal_right_volume=20)
    g=deepcopy(GREASES[0]);g.update(t_min=-20,t_max=80)
    return dict(bearing=b,grease=g,rpm=500,temperature_c=60,same_grease=None,
        grease_compatible=None,assembly=a.model_dump(mode='json'),
        methods=[dict(id=mid,params=deepcopy(FILL_PARAMS[mid]),conditions_confirmed=False)])

@pytest.mark.parametrize('mid',list(FILL_PARAMS))
@pytest.mark.parametrize('family',['split','pillow'])
def test_fill_exact_result_rpm_only(mid,family):
    x=fill_sample(mid,family)
    base=make_report(MultiInput.model_validate(x))
    expected={'Q-FILL':54,'Q-RENEW':54,'Q-ASSEMBLY-FILL':113,'Q-RENEW-ASSEMBLY':113,'Q-SEAL-FILL':5.4}[mid]
    assert base['results'][0]['status']=='conditional',base['results'][0]
    assert base['results'][0]['value']==pytest.approx(expected)
    assert verify_report(base)==base
    for rpm in (0,1,700,1e7):
        other=make_report(MultiInput.model_validate({**x,'rpm':rpm}))
        assert other['results']==base['results'],(mid,family,rpm)
        assert other['sha256']!=base['sha256']
        assert other['approved'] is False
    for invalid in (-1,1e7+1,None):
        with pytest.raises(ValueError):MultiInput.model_validate({**x,'rpm':invalid})

@pytest.mark.parametrize('mid',['Q-FILL','Q-RENEW'])
def test_bare_fill_exact_result_rpm_only(mid):
    x=fill_sample(mid,'bare')
    a=make_report(MultiInput.model_validate(x))
    b=make_report(MultiInput.model_validate({**x,'rpm':700}))
    assert a['results']==b['results'] and a['sha256']!=b['sha256']
    assert a['results'][0]['value']==54

@pytest.mark.parametrize('mid',list(FILL_PARAMS))
def test_fill_density_temperature_and_fraction_are_not_exempt(mid):
    x=fill_sample(mid)
    base=make_report(MultiInput.model_validate(x))['results'][0]
    y=deepcopy(x);y['grease']['density']=1.2
    assert make_report(MultiInput.model_validate(y))['results'][0]['value']!=base['value']
    y=deepcopy(x);y['grease']['density']=None
    assert make_report(MultiInput.model_validate(y))['results'][0]['status']=='missing_input'
    y=deepcopy(x);y['temperature_c']=90
    assert make_report(MultiInput.model_validate(y))['results'][0]['status']=='out_of_domain'
    y=deepcopy(x);p=y['methods'][0]['params'];k='bearing_fraction' if 'bearing_fraction' in p else 'fraction';p[k]=10
    assert make_report(MultiInput.model_validate(y))['results'][0]['value']!=base['value']

@pytest.mark.parametrize('mid',['Q-ASSEMBLY-FILL','Q-RENEW-ASSEMBLY','Q-SEAL-FILL'])
def test_fill_assembly_binding_and_volume_remain_mandatory(mid):
    x=fill_sample(mid)
    y=deepcopy(x);y['assembly']['bearing_ref']=None
    assert make_report(MultiInput.model_validate(y))['results'][0]['status']=='missing_input'
    y=deepcopy(x);y['assembly']['bearing_ref']['designation']='different bearing'
    assert make_report(MultiInput.model_validate(y))['results'][0]['status']=='out_of_domain'
    y=deepcopy(x);y['assembly']['seal_left_volume' if mid=='Q-SEAL-FILL' else 'housing_left_volume']=151
    assert make_report(MultiInput.model_validate(y))['results'][0]['status']=='out_of_domain'
    y=deepcopy(x);y['assembly']['seal_left_volume' if mid=='Q-SEAL-FILL' else 'housing_left_volume']=None
    assert make_report(MultiInput.model_validate(y))['results'][0]['status']=='missing_input'
    y=deepcopy(x);y['bearing']['housing_applicable']=False
    assert make_report(MultiInput.model_validate(y))['results'][0]['status']=='out_of_domain'

@pytest.mark.parametrize('mid',['Q-RENEW','Q-RENEW-ASSEMBLY'])
def test_renewal_removal_is_not_exempt(mid):
    x=fill_sample(mid);x['methods'][0]['params']['old_removed']='no'
    assert make_report(MultiInput.model_validate(x))['results'][0]['status']=='out_of_domain'

def test_seal_route_is_result_evidence_not_exempt():
    x=fill_sample('Q-SEAL-FILL')
    a=make_report(MultiInput.model_validate(x))['results'][0]
    x['assembly']['seal_zone']='seal_right'
    b=make_report(MultiInput.model_validate(x))['results'][0]
    assert a['value']==b['value']==5.4
    assert a['scene']['route']=='seal_left' and b['scene']['route']=='seal_right'
    assert a!=b
