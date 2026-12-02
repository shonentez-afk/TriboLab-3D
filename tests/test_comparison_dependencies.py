"""Audit only reviewed UI arithmetic exceptions; no changes to report execution."""
from copy import deepcopy
from hashlib import sha1
import json
from pathlib import Path
import pytest
from tribolab.assembly import ASSEMBLY_REV, Assembly
from tribolab.multicalc import METHODS, BEARINGS, GREASES, MultiInput, make_report, verify_report

ROOT=Path(__file__).resolve().parents[1]
CONTRACT=json.loads((ROOT/'apps/desktop/src/comparison_dependencies.json').read_text(encoding='utf-8'))
PARAMS={
    'PLAN-STROKE':dict(before=100,after=112,strokes=10,dose=12,tolerance=.1),
    'PLAN-VOLUME-RATE':dict(mass_rate=12,basis_ref='Synthetic QA arithmetic'),
    'PLAN-EQUIVALENT-LOAD':dict(fr=10,fa=2,x=1,y=2,basis_ref='Synthetic QA arithmetic'),
}

def test_contract_source_revision_and_registry_coverage():
    assert CONTRACT['schema']==1 and CONTRACT['fallback']=='full_context'
    assert CONTRACT['report_revision']==ASSEMBLY_REV
    assert len(METHODS)==100
    assert sum(c['review']=='blocked_source' for c in METHODS.values())==11
    assert set(CONTRACT['pilots'])==set(PARAMS)
    assert len(set(METHODS)-set(PARAMS))==97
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
