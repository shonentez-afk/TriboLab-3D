"""Consolidated H5c assembly, route, manual field and source audit.

The dev5 implementation and historical replay are intentionally unchanged.
Synthetic probes are observations of exact code, not physical equivalence.
"""
from copy import deepcopy
from math import isfinite
import pytest
from tribolab.assembly import (Assembly, Port, HOUSING_METHODS, SPLIT_METHODS, INSERT_METHODS, SEAL_METHODS, PURGE_METHODS)
from tribolab.multicalc import METHODS, DEV5_METHODS, MultiInput, params, Missing, Domain, verify_report
from test_thermal_material_dependencies import CONTRACT, ACTIVE, BLOCKED, scenario, report, result
from test_bearing_dependencies import requires_binding

A=CONTRACT['assembly_audit']
M=CONTRACT['manual_audit']
PORTS=('side_left','side_right','ring','seal_left','seal_right','escape')
VOLUMES=('bearing_volume','housing_left_volume','housing_right_volume','seal_left_volume','seal_right_volume')
NKE=set(A['nke_displacement'])

def changed(x,**fields):
    y=deepcopy(x);y['assembly'].update(fields);return y

def port_state(x,route,state):
    y=deepcopy(x)
    if state is None:y['assembly']['ports'].pop(route,None)
    else:y['assembly']['ports'][route]={'state':state,'reference':'Synthetic route QA'}
    return y

def assert_status(v,status):
    assert v['status']==status,v
    assert v['value'] is None,v
    assert v['production_approved'] is False

def expected_route(mid):
    if mid in A['seal_required']:return 'seal_left'
    if mid in A['forced_ring']:return 'ring'
    if mid in A['forced_side']+A['forced_preferred'] or METHODS[mid]['kind'] in A['dose_route_kinds'] or mid in PURGE_METHODS:return 'side_left'
    return 'unknown'

def expected_escape(x,mid):
    return mid in PURGE_METHODS or x['methods'][0]['params'].get('escape_confirmed')=='yes' or mid in NKE

def test_inventory_against_engine():
    assert set(A['split_required'])==SPLIT_METHODS
    assert set(A['split_required']+A['any_housing_required'])==HOUSING_METHODS
    assert set(A['insert_required'])==INSERT_METHODS
    assert set(A['seal_required'])==SEAL_METHODS
    assert set(A['purge_required'])==PURGE_METHODS
    assert set(A['forced_side'])=={mid for mid in ACTIVE if 'side' in METHODS[mid]['needs']}
    assert set(A['forced_ring'])=={mid for mid in ACTIVE if 'ring' in METHODS[mid]['needs']}
    assert set(A['bearing_volume_match'])=={mid for mid in HOUSING_METHODS if any(f['key']=='bearing_volume' for f in METHODS[mid]['fields'])}
    assert set(A['housing_total_match'])=={mid for mid in HOUSING_METHODS if any(f['key']=='housing_volume' for f in METHODS[mid]['fields'])}
    assert set(A['binding_fields'])==set(CONTRACT['bearing_audit']['assembly_identity_fields'])
    counts={k:sum(f['type']==k for mid in ACTIVE for f in METHODS[mid]['fields']) for k in ('number','choice','text')}
    assert {**counts,'total':sum(counts.values())}==M['field_counts']==dict(number=233,choice=87,text=82,total=402)
    old={k:sum(f['type']==k for mid in ACTIVE for f in DEV5_METHODS[mid]['fields']) for k in ('number','choice','text')}
    assert {**old,'total':sum(old.values())}==CONTRACT['historical']['field_counts']==dict(number=216,choice=83,text=80,total=379)
    assert {f['key'] for mid in ACTIVE for f in METHODS[mid]['fields'] if f['type']=='text'}==set(M['text_keys'])
    assert len(ACTIVE)==M['active_count']==89 and len(BLOCKED)==M['blocked_count']==11
    assert {(mid,f['key'],f['min']) for mid in ACTIVE for f in METHODS[mid]['fields'] if f['type']=='number' and f['min']==f['max']}=={('Q-SNV-FILL','housing_fraction',60),('Q-SNCD-FILL','housing_fraction',60),('Q-SNR-HOUSING-FILL','housing_fraction',50)}

@pytest.mark.parametrize('mid',ACTIVE)
def test_all_assembly_binding_and_ports(mid):
    x=scenario(mid);a=report(x);base=a['results'][0];route=expected_route(mid)
    assert base['status']=='conditional' and base['scene']['route']==route,(mid,base,route)
    y=changed(x,bearing_ref=None);v=result(y)
    if requires_binding(x,mid):
        assert_status(v,'missing_input')
        assert 'Подтвердите связь корпуса с текущим подшипником' in v['notes']
    else:assert v==base,(mid,v,base)
    # A missing complete context is checked in every active dev5 calculation;
    # call run_one explicitly so make_report does not switch to legacy dev3.
    from tribolab.multicalc import run_one
    z=MultiInput.model_validate({**x,'assembly':None})
    assert_status(run_one(z,z.methods[0],a['revision']),'missing_input')
    # Explicit alternate installed side route: no invented ring or seal route.
    y=port_state(x,'side_right','installed');y['assembly']['preferred_route']='side_right'
    v=result(y);expected=deepcopy(base)
    if route=='side_left':expected['scene']['route']='side_right'
    assert v==expected,(mid,v,expected)
    assert report(y)['sha256']!=a['sha256']
    active_port=route if route in ('side_left','ring') or mid in A['selected_seal_port_required'] else None
    if active_port:
        for state in ('plugged','prepared','not_present','unknown',None):
            assert_status(result(port_state(x,active_port,state)),'missing_input' if state in ('unknown',None) else 'out_of_domain')
    for state in ('plugged','prepared','not_present','unknown',None,'installed'):
        v=result(port_state(x,'escape',state))
        if mid in A['no_active_escape']:
            if state in ('unknown',None):assert_status(v,'missing_input')
            elif state=='installed':assert_status(v,'out_of_domain')
            else:assert v==base,(mid,state,v)
        elif expected_escape(x,mid) and state!='installed':
            assert_status(v,'missing_input' if state in ('unknown',None) else 'out_of_domain')
        else:assert v==base,(mid,state,v)
    # End-cover, descriptive evidence, port position/axis are not flow physics.
    y=changed(x,designation='Synthetic alternate housing',end_cover='right',reference='Synthetic alternate source',origin='measured')
    y['assembly']['ports']['side_left'].update(reference='Synthetic alternative port source',position_mm=[1,2,3],axis=[1,0,0])
    assert result(y)==base and report(y)['sha256']!=a['sha256']
    assert verify_report(a)==a

@pytest.mark.parametrize('mid',ACTIVE)
def test_all_independent_volumes_and_seals(mid):
    x=scenario(mid);base=result(x);assert base['status']=='conditional'
    for k in VOLUMES:
        y=changed(x,**{k:x['assembly'][k]+1})
        guard=(k=='bearing_volume' and mid in A['bearing_volume_match'] or
               k in ('housing_left_volume','housing_right_volume') and mid in A['housing_total_match'] or
               k=='seal_left_volume' and mid in A['selected_seal_volume_match'])
        v=result(y)
        if guard:
            assert_status(v,'out_of_domain')
            assert any('Объём в методе не совпадает' in n for n in v['notes']),v
            assert_status(result(changed(x,**{k:None})),'missing_input')
        else:assert v==base,(mid,k,v,base)
    # Same total, different left/right partition: engine retains number but
    # input SHA changes. The UI must still invalidate the whole context.
    y=changed(x,housing_left_volume=x['assembly']['housing_left_volume']+1,housing_right_volume=x['assembly']['housing_right_volume']-1)
    assert result(y)==base and report(y)['sha256']!=report(x)['sha256']
    if mid in A['seal_required']:
        assert_status(result(changed(x,seal='none')),'out_of_domain')
        assert_status(result(changed(x,seal='unknown')),'missing_input')
        assert_status(result(changed(x,seal_zone='unknown')),'missing_input')
        y=port_state(x,'seal_right','installed');y['assembly'].update(seal_zone='seal_right',seal_right_volume=x['assembly']['seal_left_volume'])
        expected=deepcopy(base);expected['scene']['route']='seal_right'
        if mid=='Q-SEAL-FILL':expected['scene']['zone_fills']={'seal_right':base['scene']['zone_fills']['seal_left']}
        assert result(y)==expected,(mid,result(y),expected)
    else:
        for seal in ('none','unknown','contact'):
            assert result(changed(x,seal=seal))==base,(mid,seal)

def test_route_ambiguity_insert_and_displacement_boundaries():
    x=scenario('Q-SKF-SIDE')
    y=changed(x,preferred_route='unknown')
    assert result(y)['scene']['route']=='side_left'
    y=port_state(y,'side_right','installed');assert_status(result(y),'missing_input')
    y=port_state(y,'side_left','plugged');assert result(y)['scene']['route']=='side_right'
    y=port_state(y,'side_right','plugged');assert_status(result(y),'out_of_domain')
    for mid in SPLIT_METHODS:
        assert_status(result(changed(scenario(mid),family='pillow')),'out_of_domain')
    for mid in INSERT_METHODS:
        assert_status(result(changed(scenario(mid),family='split')),'out_of_domain')
    for mid in NKE:
        x=scenario(mid);p=x['methods'][0]['params'];p['displacement']='receiver_space'
        y=port_state(x,'escape','plugged')
        assert result(y)['status']=='conditional'
        assert_status(result(changed(y,housing_left_volume=None)),'missing_input')
        assert_status(result(changed(y,housing_left_volume=0,housing_right_volume=0)),'out_of_domain')
    for mid in A['housing_total_match']:
        x=scenario(mid);p=x['methods'][0]['params']
        # Change only a known volume: do not auto-transfer it into own params.
        new=deepcopy(x);new['assembly']['housing_left_volume']+=10
        assert_status(result(new),'out_of_domain')
        p2=new['methods'][0]['params'];p2['housing_volume']=p['housing_volume']+10
        assert result(new)['status']=='conditional'
    # Existing dev5 boundary: unclassified generic dose may skip route selection.
    # Record this precisely, do NOT declare it a valid operating route.
    x=scenario('Q-SNR');y=changed(x,family='unknown')
    v=result(y);assert v['status']=='conditional' and v['scene']['route']=='unknown'
    assert not v['production_approved']

def test_assembly_schema_does_not_infer_data():
    x=scenario('Q-FILL')['assembly']
    for patch in ({'origin':'unknown'},{'reference':''},{'bearing_volume':0},{'housing_left_volume':-1},{'family':'bare'}):
        with pytest.raises(ValueError):Assembly.model_validate({**x,**patch})
    for p in ({'state':'installed','reference':''},{'position_mm':[1,2,3]},{'state':'installed','reference':'QA','axis':[1,1,1]},{'state':'installed','reference':'QA','position_mm':[1e7,0,0]}):
        with pytest.raises(ValueError):Port.model_validate(p)
    a=Assembly()
    assert a.bearing_volume is None and a.housing_volume is None
    assert all(a.state(k)=='unknown' for k in PORTS)

def alternatives(f,v):
    if f['type']=='text':return [v+' / changed synthetic source']
    if f['type']=='choice':return [q for q in f['options'] if q!=v]
    lo,hi=f['min'],f['max'];step=max(abs(v)*.01,.001)
    # Three OEM fractions are fixed by the current registry. Probe an
    # explicitly invalid change rather than invent a second valid fraction.
    if lo==hi:return [hi+step]
    return list(dict.fromkeys(q for q in (max(lo,v-step),min(hi,v+step)) if q!=v))

def observed_effects(a,b):
    keys=('value','status','trace','planning','scene','mass_equivalent_g','notes')
    return [k for k in keys if a.get(k)!=b.get(k)] or ['passport_only']

def manual_profile(mid):
    # The report helper explicitly replays DEV5. Use its exact registry, not the current card.
    x=scenario(mid);a=report(x);base=a['results'][0];card=DEV5_METHODS[mid];raw=x['methods'][0]['params']
    assert base['status']=='conditional'
    assert set(raw)=={f['key'] for f in card['fields']},(mid,raw)
    records=[]
    for f in card['fields']:
        k=f['key'];v=raw[k];probes=[]
        for q in alternatives(f,v):
            y=deepcopy(x);y['methods'][0]['params'][k]=q
            z=report(y);other=z['results'][0]
            assert z['sha256']!=a['sha256'] and other['status'] in ('conditional','missing_input','out_of_domain')
            fixed=f['type']=='number' and f['min']==f['max']
            if fixed:assert_status(other,'out_of_domain')
            assert other['value'] is None if other['status']!='conditional' else isfinite(other['value'])
            assert verify_report(z)==z
            probes.append(dict(value=q,status=other['status'],within_field_bounds=not fixed,effects=observed_effects(base,other)))
        assert probes,(mid,k)
        records.append(dict(field=f,original=v,probes=probes))
    return dict(card=card,report=a,manual_fields=records,assembly_profile=dict(
        route=expected_route(mid),binding_required=requires_binding(x,mid),
        escape_required=expected_escape(x,mid),no_active_escape=mid in A['no_active_escape'],
        bearing_volume_match=mid in A['bearing_volume_match'],housing_total_match=mid in A['housing_total_match'],
        seal_volume_match=mid in A['selected_seal_volume_match']))

@pytest.mark.parametrize('mid',ACTIVE)
def test_all_manual_fields_and_confirmation(mid):
    x=scenario(mid);c=DEV5_METHODS[mid];raw=x['methods'][0]['params'];base=result(x)
    assert base['status']=='conditional'
    for f in c['fields']:
        k=f['key'];v=raw[k]
        for missing in (None,''):
            with pytest.raises(Missing):params(c,{**raw,k:missing})
        y=deepcopy(x);y['methods'][0]['params'].pop(k)
        assert_status(result(y),'missing_input')
        if f['type']=='number':
            invalid=(True,str(v),f['min']-max(1,abs(f['min'])),f['max']+max(1,abs(f['max'])),float('nan'),float('inf'))
        elif f['type']=='choice':invalid=('__invalid_choice__',)
        else:invalid=('   ','x'*1001,42)
        for q in invalid:
            with pytest.raises(Domain):params(c,{**raw,k:q})
        y=deepcopy(x);y['methods'][0]['params'][k]=invalid[0]
        assert_status(result(y),'out_of_domain')
    with pytest.raises(ValueError,match='Unexpected parameter'):params(c,{**raw,'__unknown_field__':1})
    y=deepcopy(x);y['methods'][0]['conditions_confirmed']=False
    v=result(y)
    if c['review']=='analytical':assert v==base
    else:assert_status(v,'missing_input')
    profile=manual_profile(mid)
    assert len(profile['manual_fields'])==len(c['fields'])

@pytest.mark.parametrize('mid',BLOCKED)
def test_blocked_methods_ignore_new_manual_or_assembly_evidence(mid):
    x=scenario('Q-FILL');x['methods']=[dict(id=mid,params={'synthetic':1},conditions_confirmed=True)]
    assert_status(result(x),'blocked_source')
    assert_status(result(port_state(x,'escape','plugged')),'blocked_source')
