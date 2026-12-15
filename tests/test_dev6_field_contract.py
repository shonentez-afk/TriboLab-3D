"""DEV6 conditional field contract. Retain all DEV5 probes, extend rather than skip them."""
from copy import deepcopy
import pytest
from tribolab.assembly import ASSEMBLY_REV
from tribolab.multicalc import METHODS, DEV5_METHODS, MultiInput, params, Domain, make_report, verify_report
from tribolab.fill_balance import AGG_KEYS, DETAIL_KEYS, DETAIL_META
from test_thermal_material_dependencies import CONTRACT
from test_engineering_dev6 import data, zone_data, full, quick
from test_remaining_dependencies import alternatives, observed_effects
from test_comparison_dependencies import PARAMS, FILL_PARAMS, sample, fill_sample

NEW = CONTRACT['dev6_guards']['new_fields']

def current_report(x):
    r=make_report(MultiInput.model_validate(x))
    assert r['revision']==ASSEMBLY_REV and verify_report(r)==r
    return r

def test_explicit_new_field_inventory():
    actual={}
    for mid,c in METHODS.items():
        old={f['key'] for f in DEV5_METHODS[mid]['fields']}
        new=[f['key'] for f in c['fields'] if f['key'] not in old]
        if new:actual[mid]=new
        assert old<={f['key'] for f in c['fields']}
    assert actual==NEW and sum(map(len,actual.values()))==23
    assert set(CONTRACT['dev6_guards']['conditional_fields']['aggregate'])==set(AGG_KEYS)
    assert set(CONTRACT['dev6_guards']['conditional_fields']['zones'])==set(DETAIL_KEYS+DETAIL_META)

def field_scenario(mid):
    if mid=='T-SKF':
        x=data(mid)
        x['methods'][0]['params']['n_limit_verified']=3000
        return x
    return zone_data(mid)

def dev6_profile(mid):
    x=field_scenario(mid)
    a=current_report(x);base=a['results'][0];card=METHODS[mid];raw=x['methods'][0]['params']
    assert base['status']=='conditional',base
    records=[]
    for f in card['fields']:
        k=f['key']
        if k not in NEW[mid]:continue
        assert f.get('optional') is True
        v=raw[k];probes=[]
        for q in alternatives(f,v):
            y=deepcopy(x);y['methods'][0]['params'][k]=q
            z=current_report(y);other=z['results'][0]
            assert z['sha256']!=a['sha256']
            assert other['status'] in ('conditional','missing_input','out_of_domain')
            probes.append(dict(value=q,status=other['status'],effects=observed_effects(base,other)))
        assert probes,(mid,k)
        records.append(dict(field=f,original=v,probes=probes))
    assert len(records)==len(NEW[mid])
    return dict(card=card,report=a,manual_fields=records)

@pytest.mark.parametrize('mid',list(NEW))
def test_new_fields_validation_and_current_evidence(mid):
    x=field_scenario(mid);card=METHODS[mid];raw=x['methods'][0]['params'];base=full(x)
    assert base['status']=='conditional' and quick(x)['status']=='arithmetic'
    for f in card['fields']:
        k=f['key']
        if k not in NEW[mid]:continue
        # Optional at the schema layer, mandatory in the selected zone branch.
        for missing in (None,''):
            assert k not in params(card,{**raw,k:missing})
        y=deepcopy(x);y['methods'][0]['params'].pop(k)
        wanted='conditional' if k in ('fill_mode','n_limit_verified') else 'missing_input'
        assert full(y)['status']==wanted,(mid,k,full(y))
        assert quick(y)['status']==('arithmetic' if wanted=='conditional' else wanted),(mid,k,quick(y))
        v=raw[k]
        if f['type']=='number':
            invalid=(True,str(v),f['min']-1,f['max']+1,float('nan'),float('inf'))
        elif f['type']=='choice':invalid=('__invalid_choice__',)
        else:invalid=('   ','x'*1001,42)
        for q in invalid:
            with pytest.raises(Domain):params(card,{**raw,k:q})
        y=deepcopy(x);y['methods'][0]['params'][k]=invalid[0]
        assert full(y)['status']==quick(y)['status']=='out_of_domain'
    assert len(dev6_profile(mid)['manual_fields'])==len(NEW[mid])

@pytest.mark.parametrize('mid',['Q-ASSEMBLY-FILL','Q-RENEW-ASSEMBLY'])
def test_aggregate_fields_remain_required_in_aggregate_mode(mid):
    x=data(mid);x['methods'][0]['params']['fill_mode']='aggregate'
    assert full(x)['status']=='conditional' and quick(x)['status']=='arithmetic'
    for k in AGG_KEYS:
        for missing in (None,''):
            y=deepcopy(x);y['methods'][0]['params'][k]=missing
            assert full(y)['status']==quick(y)['status']=='missing_input',(mid,k)
    y=deepcopy(x);y['methods'][0]['params']['seal_left_volume']=12
    assert full(y)['status']==quick(y)['status']=='out_of_domain'

def dev6_pilot_cases():
    return [dict(card=METHODS[mid],report=current_report(sample(mid) if mid in PARAMS else fill_sample(mid))) for mid in (*PARAMS,*FILL_PARAMS)]

def test_current_pilot_rpm_evidence():
    for case in dev6_pilot_cases():
        r=case['report'];assert r['results'][0]['status']=='conditional'
        x=deepcopy(r['input']);x['rpm']+=1
        z=current_report(x)
        assert z['results']==r['results'] and z['sha256']!=r['sha256']
