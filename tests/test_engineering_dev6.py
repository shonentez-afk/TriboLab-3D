"""Combined method and cavity audit: synthetic counterexamples, not OEM norms."""
from copy import deepcopy
from hashlib import sha256
import pytest
from tribolab.assembly import ASSEMBLY_V5_REV
from tribolab.multicalc import METHODS, MultiInput, make_report, verify_report
from tribolab.quick_methods import calculate_quick, quick_spec
from test_method_evidence import fixture, CONTROLS


def data(mid):return fixture(mid)[0].model_dump(mode='json')
def full(x):return make_report(MultiInput.model_validate(x))['results'][0]
def quick(x,**extra):
    s=x['methods'][0]; b=x['bearing'];g=x['grease'];spec=quick_spec(METHODS[s['id']]);source={**b,'rpm':x['rpm'],'temperature_c':x['temperature_c'],'density':g['density'],'base_oil':g['base_oil']}
    context={**{k:b[k] for k in ('designation','family','bore_mm','outer_mm','width_mm','construction')},'base_oil':g['base_oil'],'metal_cage':b['metal_cage'],'node':'split' if x['assembly']['family']=='split' else 'bare','housing_designation':x['assembly'].get('designation',''),**extra}
    return calculate_quick(dict(id=s['id'],shared={f['key']:source[f['key']] for f in spec['shared'] if source.get(f['key']) is not None and (f['key']!='base_oil' or source[f['key']] in ('Минеральное','Синтетическое'))},params={f['key']:s['params'][f['key']] for f in spec['local'] if f['key'] in s['params']},context=context))
def both_refuse(x,word,status='out_of_domain',**extra):
    for r in (full(x),quick(x,**extra)):
        assert r['status']==status and r['value'] is None,(r,word)
        assert word in r['notes'][-1],r

def test_100_historical_passport_fingerprints():
    lines=[]
    for mid in sorted(CONTROLS):
        x=data(mid)
        if mid in ('L-NSK-GENERAL','L-NSK-WIDE'):x['grease']['base_oil']=''
        r=make_report(MultiInput.model_validate(x),ASSEMBLY_V5_REV)
        assert verify_report(r)==r
        lines.append(mid+' '+r['sha256'])
    assert sha256(('\n'.join(lines)+'\n').encode()).hexdigest()=='d4dca847444899e1e0a92d2272c45ab851672275a75cc5330678b7ee553ad41c'

def test_skf_wrong_spherical_series_refused_in_both_paths():
    x=data('T-SKF-CHECKED');x['bearing'].update(designation='22320',bore_mm=100,outer_mm=215,width_mm=73);x['rpm']=2000
    both_refuse(x,'не соответствует серии')
    x['methods'][0]['params']['row']='srb_223_230_231_232_240_248_249'
    assert full(x)['status']==quick(x)['status']=='out_of_domain'
    x['rpm']=500
    assert full(x)['value']==quick(x)['value']==1000

@pytest.mark.parametrize('mid',['Q-NTN-VOL','Q-NTN-INIT'])
@pytest.mark.parametrize('designation,family,d,D,B,W,K',[('16006','ball',30,55,9,.09,61),('NU 412','cylindrical',60,150,35,1,50),('N 412','cylindrical',60,150,35,1,55)])
def test_ntn_excluded_series(mid,designation,family,d,D,B,W,K):
    x=data(mid);x['bearing'].update(designation=designation,family=family,bore_mm=d,outer_mm=D,width_mm=B);x['methods'][0]['params'].update(mass_kg=W,k_space=K)
    both_refuse(x,'серия исключена')

def test_ntn_cage_and_nu_row():
    x=data('Q-NTN-VOL');x['bearing'].update(designation='NU 210',family='cylindrical',bore_mm=50,outer_mm=90,width_mm=20);x['methods'][0]['params'].update(mass_kg=.5,k_space=55)
    both_refuse(x,'не соответствует типу NU')
    x['methods'][0]['params']['k_space']=50;x['bearing']['metal_cage']=False
    both_refuse(x,'металлического сепаратора')
    x['bearing']['metal_cage']=True
    assert full(x)['value']==quick(x)['value']==25

@pytest.mark.parametrize('mid,wrong,right',[('L-NSK-GENERAL','Синтетическое PAO','Минеральное'),('L-NSK-WIDE','Минеральное','Синтетическое PAO')])
def test_nsk_base_oil(mid,wrong,right):
    x=data(mid);x['grease']['base_oil']=wrong;both_refuse(x,'базовое масло не соответствует')
    x['grease']['base_oil']='';both_refuse(x,'тип базового масла',status='missing_input')
    x['grease']['base_oil']=right
    assert full(x)['value']==quick(x)['value'] and full(x)['value']>0

def test_manual_skf_known_speed_limit():
    x=data('T-SKF');x['rpm']=4000;x['methods'][0]['params']['n_limit_verified']=3000
    both_refuse(x,'обороты выше подтверждённого предела')
    del x['methods'][0]['params']['n_limit_verified'];r=full(x);assert r['value']==1000 and any('Непроверенный перенос' in n for n in r['notes'])
    assert quick(x,speed_limit=3000)['status']=='out_of_domain'

def test_bearing_capacity_not_assembly_capacity():
    x=data('Q-FILL');x['bearing'].update(designation='6205',bore_mm=25,outer_mm=52,width_mm=15);x['methods'][0]['params']['capacity']=200
    both_refuse(x,'габаритное кольцо')
    x=data('Q-FILL');x['assembly'].update(bearing_volume=200,origin='assumed',reference='QA confirmed capacity for this calculation');x['methods'][0]['params']['capacity']=500
    both_refuse(x,'не совпадает',bearing_capacity=200)

def test_nachi_conflict_estimate_vs_confirmed_capacity():
    x=data('Q-NACHI-INIT');x['methods'].append(deepcopy(data('Q-SKF-VOL')['methods'][0]));r=make_report(MultiInput.model_validate(x));assert verify_report(r)==r
    assert r['results'][0]['value']>r['results'][1]['value']*.9
    assert any('ПРОТИВОРЕЧИЕ ОЦЕНОК' in n for n in r['results'][0]['notes'])
    x['methods'].pop();x['assembly'].update(bearing_volume=200,origin='assumed',reference='QA confirmed capacity for this calculation')
    both_refuse(x,'превышает подтверждённую вместимость',bearing_capacity=200)


def zone_data(mid='Q-ASSEMBLY-FILL'):
    x=data(mid);a=x['assembly'];a.update(bearing_volume=200,housing_left_volume=400,housing_right_volume=600,seal_left_volume=12,seal_right_volume=8)
    p=x['methods'][0]['params'];p.clear();p.update(bearing_volume=200,bearing_fraction=100,fill_mode='zones',housing_left_volume=400,housing_left_fraction=35,housing_right_volume=600,housing_right_fraction=40,seal_left_volume=12,seal_left_fraction=100,seal_right_volume=8,seal_right_fraction=100,zones_reference='QA declared separate cavities, not measured OEM geometry',zones_confirmed='yes',distinct_zones='yes')
    if mid=='Q-RENEW-ASSEMBLY':p['old_removed']='yes'
    return x

@pytest.mark.parametrize('mid',['Q-ASSEMBLY-FILL','Q-RENEW-ASSEMBLY'])
def test_complete_assembly_balance_asymmetric_and_immutable(mid):
    x=zone_data(mid);r=make_report(MultiInput.model_validate(x));assert verify_report(r)==r
    f,q=r['results'][0],quick(x);assert f['value']==q['value']==pytest.approx(540)
    assert f['fill_balance']==q['fill_balance'];b=f['fill_balance'];assert b['status']=='complete_balance'
    assert b['total_capacity_cm3']==1220 and b['total_filled_cm3']==600 and b['remaining_cm3']==620
    assert b['total_fraction_percent']==pytest.approx(600/1220*100)
    assert [z['mass_g'] for z in b['zones']]==pytest.approx([180,126,216,10.8,7.2])
    assert f['scene']['zone_fills']=={'bearing_internal':100,'housing_left':35,'housing_right':40,'seal_left':100,'seal_right':100}
    p=x['methods'][0]['params'];p['housing_left_fraction']=40
    assert full(x)['value']==quick(x)['value']==pytest.approx(558)

def test_unknown_is_not_zero_and_no_double_count():
    x=zone_data();p=x['methods'][0]['params'];del p['seal_right_volume'];both_refuse(x,'все зоны',status='missing_input')
    p['seal_right_volume']=0;p['seal_right_fraction']=100;both_refuse(x,'при отсутствии полости')
    p['seal_right_volume']=8;p['seal_right_fraction']=100;p['additional_mass']=500;both_refuse(x,'противоречит раздельным зонам')
    del p['additional_mass'];x['assembly']['housing_left_volume']=401;assert full(x)['status']=='out_of_domain'

def test_aggregate_mass_and_partial_scope():
    x=data('Q-ASSEMBLY-FILL');x['methods'][0]['params']['additional_mass']=100
    assert full(x)['status']=='out_of_domain';assert quick(x)['fill_balance']['status']=='partial_balance'
    assert quick(x,seal_left_volume=12,seal_right_volume=8)['status']=='out_of_domain'
    x=zone_data();x['assembly']['family']='bare';assert quick(x)['fill_balance']['total_mass_g'] is None
    x=zone_data();assert quick(x,node='multi')['status']=='out_of_domain'
    x=data('Q-FILL');x['assembly']=zone_data()['assembly'];r=full(x)
    assert r['value']==54 and any('ЧАСТИЧНЫЙ РАСЧЁТ' in n for n in r['notes'])
