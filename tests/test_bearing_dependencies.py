"""Dev5 bearing dependency audit. Valid synthetic fixtures, not OEM changes.

Rebinding is explicit ONLY within the synthetic tests that isolate direct
arithmetic. The application must never automatically rebind actual equipment.
"""
from copy import deepcopy
from math import isclose
import pytest
from tribolab.multicalc import METHODS, Bearing, MultiInput, verify_report
from tribolab.assembly import HOUSING_METHODS, INSERT_METHODS, SEAL_METHODS, PURGE_METHODS
from test_thermal_material_dependencies import CONTRACT, ACTIVE, BLOCKED, scenario, report, result, category

AUDIT=CONTRACT['bearing_audit']
DIM=AUDIT['dimensions']
BINDING=AUDIT['assembly_identity_fields']

def update_bearing(x,changes,*,rebind=True):
    y=deepcopy(x);y['bearing'].update(changes)
    if rebind:y['assembly']['bearing_ref']={k:y['bearing'][k] for k in BINDING}
    return y

def requires_binding(x,mid):
    m=METHODS[mid];p=x['methods'][0]['params'];needs=m['needs']
    # Audit the current housed check_context path, not a universal model
    # of OEM geometry. Some guards (escape_confirmed) depend on own params.
    return (mid in HOUSING_METHODS|INSERT_METHODS|SEAL_METHODS|PURGE_METHODS or
            mid=='Q-FAG-LIMITED' or 'side' in needs or 'ring' in needs or
            p.get('escape_confirmed')=='yes' or
            m['kind'] in ('relube_mass','relube_volume','continuous_feed_mass','continuous_feed_volume','daily_feed_mass'))

def flag_guard(mid,k):
    g=AUDIT['flags'][k]
    return mid in g['extra'] or bool(set(g['needs'])&set(METHODS[mid]['needs']))

def construction_guard(mid):
    g=AUDIT['construction']
    return mid in g['extra'] or bool(set(g['needs'])&set(METHODS[mid]['needs']))

def test_bearing_inventory():
    assert set(DIM)=={'bore_mm','outer_mm','width_mm'}
    for field,groups in DIM.items():
        ids=[mid for group in groups.values() for mid in group]
        assert len(ids)==len(set(ids))==100 and set(ids)==set(METHODS)
        assert sorted(groups['blocked'])==BLOCKED
        assert set(groups)=={'scalar','trace_or_branch','guard','planning','not_read','blocked'}
    for field,groups in AUDIT['flags'].items():
        assert set(groups['extra'])<=set(ACTIVE)
        assert all(any(k in m['needs'] for m in METHODS.values()) for k in groups['needs'])
    assert {k:sum(flag_guard(mid,k) for mid in ACTIVE) for k in AUDIT['flags']}==dict(serviceable=65,side=2,ring=3,metal_cage=1,housing_applicable=12,single_row_deep_groove=6)
    assert sum(construction_guard(mid) for mid in ACTIVE)==66
    assert len(AUDIT['explicit_width_B'])==13
    assert set(AUDIT['explicit_width_B'])<=set(ACTIVE)
    assert len(AUDIT['direct_family_extra'])==17
    assert set(AUDIT['direct_family_extra'])<=set(ACTIVE)
    assert set(BINDING)=={'designation','family','bore_mm','outer_mm','width_mm'}

@pytest.mark.parametrize('mid',ACTIVE)
def test_current_revision_bearing_dimensions(mid):
    x=scenario(mid);a=report(x);base=a['results'][0]
    assert base['status']=='conditional',(mid,base)
    for field,groups in DIM.items():
        change={field:x['bearing'][field]*1.001}
        # Explicit synthetic rebind isolates the dimension formula/guard
        # without accidental failure solely from stale assembly identity.
        y=update_bearing(x,change);z=report(y);v=z['results'][0]
        assert a['sha256']!=z['sha256'] and v['status']=='conditional',(mid,field,v)
        mode=category(groups,mid)
        if mode=='scalar':assert v['value']!=base['value'],(mid,field,v,base)
        elif mode=='trace_or_branch':
            assert v['value']==base['value'] and v['trace']!=base['trace'],(mid,field,v,base)
        elif mode=='planning':
            assert v['value']==base['value'] and v['planning']!=base['planning'],(mid,field,v,base)
        else:assert v==base,(mid,field,mode,v,base)
        # Now change the actual bearing without touching the old binding.
        # All housed paths requiring identity must reject that stale link.
        old_link=result(update_bearing(x,change,rebind=False))
        if requires_binding(x,mid):
            assert old_link['status']=='out_of_domain' and old_link['value'] is None,(mid,field,old_link)
            assert 'Карточка корпуса относится к другому подшипнику' in old_link['notes']
        else:assert old_link==v,(mid,field,old_link,v)
    assert verify_report(a)==a

@pytest.mark.parametrize('mid',ACTIVE)
def test_current_revision_bearing_flags_and_identity(mid):
    x=scenario(mid);base=result(x)
    assert base['status']=='conditional',(mid,base)
    for field in AUDIT['flags']:
        for value,status in ((False,'out_of_domain'),(None,'missing_input')):
            v=result(update_bearing(x,{field:value},rebind=False))
            if flag_guard(mid,field):assert v['status']==status and v['value'] is None,(mid,field,v)
            else:assert v==base,(mid,field,v,base)
    for construction in ('unknown','sealed' if x['bearing']['construction']=='open' else 'open'):
        v=result(update_bearing(x,{'construction':construction},rebind=False))
        if construction_guard(mid):
            status='missing_input' if construction=='unknown' and mid not in AUDIT['construction']['extra'] else 'out_of_domain'
            assert v['status']==status and v['value'] is None,(mid,construction,v)
        else:assert v==base,(mid,construction,v,base)
    # A source change is not engineering equivalence, despite code equality.
    y=update_bearing(x,{'reference':'Synthetic alternative source'})
    assert result(y)==base and report(y)['sha256']!=report(x)['sha256']
    designation='22221 QA' if mid in AUDIT['designation_guard'] else 'Synthetic alternate designation'
    y=update_bearing(x,{'designation':designation});v=result(y)
    if mid in AUDIT['designation_guard']:
        assert v['status']=='conditional' and v['value']==base['value'] and v['trace']!=base['trace']
        assert result(update_bearing(x,{'designation':'22320 E'}))['status']=='out_of_domain'
        assert result(update_bearing(x,{'designation':'Ambiguous special 22220'}))['status']=='missing_input'
    else:assert v==base,(mid,v,base)
    old_link=result(update_bearing(x,{'designation':designation},rebind=False))
    if requires_binding(x,mid):
        assert old_link['status']=='out_of_domain' and old_link['value'] is None
        assert 'Карточка корпуса относится к другому подшипнику' in old_link['notes']
    else:assert old_link==v

@pytest.mark.parametrize('family',('ball','angular','self_aligning','cylindrical','spherical','tapered','needle','thrust'))
def test_width_kind_is_family_specific(family):
    x=scenario('PLAN-STROKE');b=x['bearing']
    expected={'tapered':'T','thrust':'H'}.get(family,'B')
    Bearing.model_validate({**b,'family':family,'width_kind':expected})
    for k in set(('B','T','H'))-{expected}:
        with pytest.raises(ValueError):Bearing.model_validate({**b,'family':family,'width_kind':k})
    for change in ({'bore_mm':0},{'outer_mm':b['bore_mm']},{'width_mm':0}):
        with pytest.raises(ValueError):Bearing.model_validate({**b,**change})

@pytest.mark.parametrize('mid',AUDIT['explicit_width_B'])
def test_B_only_cards_reject_tapered_total_width(mid):
    # A valid tapered T bearing input is not a valid B-only method.
    x=scenario(mid)
    v=result(update_bearing(x,{'family':'tapered','width_kind':'T'}))
    assert v['status']=='out_of_domain' and v['value'] is None,(mid,v)

@pytest.mark.parametrize('mid',['Q-NTN-VOL','Q-NTN-INIT'])
def test_NTN_annulus_is_a_guard_not_a_volume_formula(mid):
    x=scenario(mid);base=result(x);assert base['status']=='conditional'
    for changes in ({'width_mm':.01},{'outer_mm':x['bearing']['bore_mm']+.01},{'bore_mm':x['bearing']['outer_mm']-.01}):
        v=result(update_bearing(x,changes))
        assert v['status']=='out_of_domain' and v['value'] is None and any('габаритное кольцо' in note for note in v['notes']),v
    # K=35 allowed for current spherical but not the ball family.
    assert result(update_bearing(x,{'family':'ball'}))['status']=='out_of_domain'

def test_method_specific_geometry_boundaries():
    x=scenario('Q-NACHI-RELUB');p=x['methods'][0]['params']
    assert result(update_bearing(x,{'width_mm':p['inner_width']/2}))['status']=='out_of_domain'
    x=scenario('T-NTN-MANUAL')
    assert result(update_bearing(x,{'bore_mm':19}))['status']=='out_of_domain'
    x=scenario('T-SKF-CHECKED');base=result(x)
    a=result(update_bearing(x,{'bore_mm':300,'outer_mm':400}));b=result(update_bearing(x,{'bore_mm':301,'outer_mm':400}))
    assert a['status']==b['status']=='conditional' and a['value']==base['value'] and b['value']==a['value']/2
    assert a['trace'][-1]['Ksize']==1 and b['trace'][-1]['Ksize']==.5
    x=scenario('L-FATIGUE-BASE')
    assert result(update_bearing(x,{'family':'spherical'}))['status']=='out_of_domain'
    x=scenario('T-SKF-PRECISION-MANUAL')
    assert result(update_bearing(x,{'family':'spherical'}))['status']=='out_of_domain'

@pytest.mark.parametrize('mid',BLOCKED)
def test_blocked_never_gain_a_geometry_result(mid):
    x=scenario('Q-FILL');x['methods']=[dict(id=mid,params={},conditions_confirmed=True)]
    y=update_bearing(x,{'family':'tapered','width_kind':'T','bore_mm':25,'outer_mm':52,'width_mm':16.25})
    assert result(x)['status']==result(y)['status']=='blocked_source'
    assert result(x)['value'] is None and result(y)['value'] is None
