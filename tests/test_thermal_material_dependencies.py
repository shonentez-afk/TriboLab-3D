"""Dev5 dependency coverage of all active cards using valid independent QA scenarios.

These perturbations prove the behavior of the pinned implementation only.
Equal results are not permission to change physical operating conditions.
"""
from copy import deepcopy
import json
from pathlib import Path
import pytest
from tribolab.assembly import ASSEMBLY_V5_REV
from tribolab.multicalc import METHODS, BEARINGS, GREASES, MultiInput, make_report, verify_report
from test_handbook_methods import CASES, REF

CONTRACT=json.loads((Path(__file__).resolve().parents[1]/'apps/desktop/src/comparison_dependencies.json').read_text(encoding='utf-8'))
THERMAL=CONTRACT['temperature_audit']
MATERIAL=CONTRACT['material_audit']
ACTIVE=sorted(mid for mid,c in METHODS.items() if c['review']!='blocked_source')
BLOCKED=sorted(set(METHODS)-set(ACTIVE))

# The existing handbook fixtures cover 60 distinct active cards. The other
# 29 use the already reviewed sample dimensions and explicit manual readings.
LEGACY_CASES={
 'Q-SKF-SIDE':({},{}),
 'Q-SKF-RING':({},{}),
 'Q-SKF-SEALED-SRB':({}, {'bearing_changes':{'construction':'sealed'}}),
 'Q-SKF-VOL':({'mass_kg':1},{}),
 'Q-FILL':({'capacity':200,'fraction':30},{}),
 'Q-HOUSING-SIDE':({'bearing_volume':200,'housing_volume':100},{}),
 'Q-HOUSING-RING':({'bearing_volume':200,'housing_volume':100},{}),
 **{'Q-NKE-'+k:({'displacement':'outlet','displacement_ref':REF},{}) for k in ('W','M','Y')},
 'Q-SNR':({'c':.0028,'reading_ref':REF},{'bearing_index':1}),
 'Q-RENEW':({'capacity':200,'fraction':30,'old_removed':'yes'},{}),
 'PLAN-AUTO':({'dose':12,'interval':400,'operating_hours':8000,'cartridge':120,'stroke':1.2,'reading_ref':REF},{}),
 'T-DUTY':({'share':60,'t1':2000,'t2':500,'reading_ref':REF},{}),
 'Q-NACHI-INIT':({'reading_ref':REF},{}),
 'Q-NACHI-RELUB':({'inner_width':30,'reading_ref':REF},{}),
 'Q-NTN-VOL':({'mass_kg':1,'k_space':35,'reading_ref':REF},{}),
 'Q-NTN-INIT':({'mass_kg':1,'k_space':35,'fraction':30,'reading_ref':REF},{}),
 'T-NKE-LIFE':({'series':'spherical:222'},{}),
 'T-NKE-INITIAL':({'series':'spherical:222','initial_fraction':.5,'environment_factor':1,'reading_ref':REF},{}),
 'T-STLE':({**dict.fromkeys(('f_temp','f_dust','f_moisture','f_vibration','f_position'),1),'reading_ref':REF},{}),
 'L-NSK-GENERAL':({'nmax':10000,'load_ratio':.05},{'bearing_index':2,'bearing_changes':{'construction':'sealed','single_row_deep_groove':True},'rpm':3600}),
 'L-NSK-WIDE':({'nmax':10000,'load_ratio':.05},{'bearing_index':2,'bearing_changes':{'construction':'sealed','single_row_deep_groove':True},'rpm':3600}),
 'L-JTEKT':({'load_ratio':.05},{'bearing_index':2,'bearing_changes':{'construction':'sealed','single_row_deep_groove':True},'rpm':3600}),
 'T-SKF':({'base_interval':1000,'bf':2,'environment_factor':1,'allow_cold_extension':'no','reading_ref':REF},{}),
 'Q-SKF-PRECISION-MANUAL':({'v_ref':2,'k':.5,'reading_ref':REF},{'bearing_index':3}),
 'T-SNR':({'fb':2300,'te':.5,'ta':.8,'tt':.3,'reading_ref':REF},{}),
 'T-JTEKT-MANUAL':({'base_interval':5000,'a':1,'reading_ref':REF},{}),
 'T-NTN-MANUAL':({'n_limit':11000,'f_load':.96,'f_contact':1,'base_interval':5500,'ultage':'no','reading_ref':REF},{'bearing_index':2,'rpm':3600}),
}
FIXTURES={}
for mid,p,expected,kw in CASES:
    FIXTURES.setdefault(mid,(p,kw))
assert not set(FIXTURES)&set(LEGACY_CASES)
FIXTURES.update(LEGACY_CASES)

def category(categories,mid):
    return next(k for k,v in categories.items() if mid in v)

def scenario(mid):
    params,kw=deepcopy(FIXTURES[mid])
    if any(f['key']=='reading_ref' for f in METHODS[mid]['fields']):params.setdefault('reading_ref',REF)
    b={**deepcopy(BEARINGS[kw.get('bearing_index',0)]),'serviceable':True,'side':True,'ring':True,
       'metal_cage':True,'housing_applicable':True,**kw.get('bearing_changes',{})}
    insert=mid in ('Q-KOYO-INSERT-FACTORY','T-KOYO-INSERT','T-NSK-SELF-LUBE')
    if insert:
        b.update(designation='Synthetic UC205',family='ball',bore_mm=25,outer_mm=52,width_mm=34.1,construction='sealed',serviceable=True,single_row_deep_groove=True)
    ref={k:b[k] for k in ('designation','family','bore_mm','outer_mm','width_mm')}
    port={'state':'installed','reference':REF}
    ports={k:dict(port) for k in ('side_left','ring','seal_left','escape')}
    if mid=='Q-FAG-LIMITED':ports['escape']={'state':'not_present','reference':REF}
    hv=params.get('housing_volume',100)
    a=dict(family='pillow' if insert else 'split',designation='Synthetic QA unit',reference=REF,origin='assumed',bearing_ref=ref,
        seal='labyrinth',end_cover='none',preferred_route='side_left',seal_zone='seal_left',ports=ports,
        bearing_volume=params.get('bearing_volume',200),housing_left_volume=hv/2,housing_right_volume=hv/2,
        seal_left_volume=params['volume'] if mid=='Q-SEAL-FILL' else 12,seal_right_volume=8)
    g={**deepcopy(GREASES[0]),'density':.9,'base_oil':'Минеральное','t_min':-20,'t_max':150}
    return dict(bearing=b,grease=g,rpm=kw.get('rpm',500),temperature_c=70,same_grease=True,grease_compatible=True,assembly=a,
        methods=[dict(id=mid,params=params,conditions_confirmed=True)])

def report(inp):
    # Freeze this independently accepted dev5 dependency matrix. Dev6 adds
    # explicit contextual refusals covered by test_engineering_dev6.
    r=make_report(MultiInput.model_validate(inp),ASSEMBLY_V5_REV)
    assert r['revision']==ASSEMBLY_V5_REV and not r['approved']
    assert not r['results'][0]['production_approved']
    return r

def result(inp):return report(inp)['results'][0]

def test_complete_dependency_inventory():
    assert len(ACTIVE)==89 and len(BLOCKED)==11
    assert len(FIXTURES)==89 and set(FIXTURES)==set(ACTIVE)
    for groups,expected in [(THERMAL['categories'],dict(scalar=9,method_guard=2,manual_housing_temperature=2,common_guard_only=76,blocked=11)),
      (MATERIAL['density_categories'],dict(required_scalar=20,required_guard=2,optional_mass_equivalent=5,not_read=62,blocked=11))]:
        assert {k:len(v) for k,v in groups.items()}==expected
        ids=[mid for group in groups.values() for mid in group]
        assert len(ids)==len(set(ids))==100 and set(ids)==set(METHODS)
        assert sorted(groups['blocked'])==BLOCKED
    d=MATERIAL['density_categories']
    assert set(d['required_scalar']+d['required_guard'])=={mid for mid in ACTIVE if 'density' in METHODS[mid]['needs']}
    for field in ('same_grease','grease_compatible'):
        assert set(MATERIAL[field+'_required'])=={mid for mid in ACTIVE if field in METHODS[mid]['needs']}
    assert set(THERMAL['bounded_old_arithmetic'])=={'PLAN-STROKE','PLAN-EQUIVALENT-LOAD'}
    assert set(THERMAL['bounded_old_arithmetic'])<=set(CONTRACT['pilots'])
    assert set(THERMAL['bounded_old_arithmetic'])<=set(THERMAL['categories']['common_guard_only'])

@pytest.mark.parametrize('mid',ACTIVE)
def test_current_revision_temperature_paths(mid):
    x=scenario(mid);base=report(x)
    assert base['results'][0]['status']=='conditional',(mid,base['results'][0])
    assert verify_report(base)==base
    low=report({**x,'temperature_c':60});high=report({**x,'temperature_c':90})
    assert low['sha256']!=high['sha256']
    k=category(THERMAL['categories'],mid)
    a,b=low['results'][0],high['results'][0]
    assert a['status']=='conditional',(mid,a)
    if k=='scalar':
        assert b['status']=='conditional' and a['value']!=b['value'],(mid,a,b)
    elif mid=='T-NKE-LIFE':
        assert b['status']=='out_of_domain' and b['value'] is None
    else:
        assert a==b,(mid,a,b)
    # Mandatory material range, regardless of the temperature role in formula.
    for T in (-21,151):
        v=result({**x,'temperature_c':T})
        assert v['status']=='out_of_domain' and v['value'] is None,(mid,v)
        assert 'Температура вне указанного рабочего диапазона смазки' in v['notes']
    for T in (-101,501,None):
        with pytest.raises(ValueError):MultiInput.model_validate({**x,'temperature_c':T})

@pytest.mark.parametrize('mid',ACTIVE)
def test_current_revision_density_and_material_paths(mid):
    x=scenario(mid);base=result(x)
    assert base['status']=='conditional',(mid,base)
    y=deepcopy(x);y['grease']['density']=1.2;changed=result(y)
    y['grease']['density']=None;missing=result(y)
    d=category(MATERIAL['density_categories'],mid)
    if d=='required_scalar':
        assert changed['status']=='conditional' and changed['value']!=base['value'],(mid,changed)
        assert missing['status']=='missing_input' and missing['value'] is None
    elif d=='required_guard':
        assert changed['status']=='out_of_domain' and changed['value'] is None
        assert missing['status']=='missing_input' and missing['value'] is None
    elif d=='optional_mass_equivalent':
        assert changed['value']==missing['value']==base['value']
        assert changed['mass_equivalent_g']==pytest.approx(changed['value']*1.2)
        assert 'mass_equivalent_g' not in missing
        assert {k:v for k,v in changed.items() if k!='mass_equivalent_g'}==missing
    else:
        assert changed==missing==base,(mid,changed,missing)
    # Metadata-only perturbation, physically NOT equivalent. Explicitly valid
    # NLGI band with measured penetration plus optional range/provenance.
    y=deepcopy(x);y['grease'].update(name='Synthetic alternate',nlgi='3',penetration=235,
        penetration_min=220,penetration_max=250,penetration_standard='Synthetic QA condition',
        thickener='Synthetic alternate',nu40=100,nu100=10,reference='Synthetic alternate TDS')
    assert result(y)==base,(mid,result(y),base)
    for field in ('same_grease','grease_compatible'):
        for val,status in ((False,'out_of_domain'),(None,'missing_input')):
            v=result({**x,field:val})
            if mid in MATERIAL[field+'_required']:assert v['status']==status and v['value'] is None,(mid,field,v)
            else:assert v==base,(mid,field,v)
    y=deepcopy(x);y['grease']['base_oil']='PAO'
    # At exactly 70 C no extra mineral guard is invoked.
    assert result(y)==base,(mid,result(y),base)

def test_separate_temperature_and_hot_base_oil_guards():
    x=scenario('T-JTEKT-MANUAL');x['methods'][0]['params']['a']=.5
    assert result({**x,'temperature_c':60})['status']=='out_of_domain'
    assert result({**x,'temperature_c':90})['value']==2500
    assert result({**x,'temperature_c':131})['status']=='out_of_domain'
    x=scenario('T-NKE-INITIAL');x['temperature_c']=85
    assert result(x)['value']==825
    for oil,status in (('', 'missing_input'),('PAO','out_of_domain')):
        y=deepcopy(x);y['grease']['base_oil']=oil
        assert result(y)['status']==status
    for mid,key,value in [('T-STLE','f_temp',.5),('T-STLE-CATEGORIES','housing_temp',75)]:
        x=scenario(mid);a=result(x);x['methods'][0]['params'][key]=value;b=result(x)
        assert a['status']==b['status']=='conditional' and a['value']!=b['value']
    for mid in THERMAL['bounded_old_arithmetic']:
        x=scenario(mid);x['methods'][0]['conditions_confirmed']=False
        a=report(x)
        for t in (-20,0,90,150):
            z=report({**x,'temperature_c':t})
            assert a['results']==z['results'] and a['sha256']!=z['sha256']
        assert result({**x,'temperature_c':151})['status']=='out_of_domain'

@pytest.mark.parametrize('mid',BLOCKED)
def test_blocked_methods_do_not_gain_thermal_or_material_results(mid):
    x=scenario('Q-FILL');x['methods']=[dict(id=mid,params={},conditions_confirmed=True)]
    for T,rho in ((60,.9),(151,None),(90,1.2)):
        x['temperature_c']=T;x['grease']['density']=rho
        v=result(x);assert v['status']=='blocked_source' and v['value'] is None
