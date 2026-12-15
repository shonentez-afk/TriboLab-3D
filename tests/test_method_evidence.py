"""One explicit current-revision control per method card, including refusal.

All values are independently specified in the fixtures, not learned from the
implementation. Most examples are synthetic arithmetic and not OEM validation.
The 60 handbook fixtures are reused from the existing regression suite.
"""
from copy import deepcopy
import pytest
from tribolab.multicalc import METHODS,BEARINGS,GREASES,MultiInput,make_report,verify_report
from tribolab.assembly import ASSEMBLY_REV,HOUSING_METHODS,INSERT_METHODS,SEAL_METHODS,PURGE_METHODS
from test_handbook_methods import CASES as HANDBOOK_CASES

REF='Synthetic arithmetic fixture / handbook v1.0; not OEM approval'
SEALED=dict(bearing_index=2,bearing_changes={'construction':'sealed','serviceable':False,'single_row_deep_groove':True},rpm=3600,temperature=90)
LEGACY_CASES=[
 ('Q-SKF-SIDE',{},41.4,{}),('Q-SKF-RING',{},16.56,{}),
 ('Q-SKF-SEALED-SRB',{},12.42,{'bearing_changes':{'construction':'sealed'}}),
 ('Q-HOUSING-SIDE',{'bearing_volume':200,'housing_volume':100},216,{}),
 ('Q-HOUSING-RING',{'bearing_volume':200,'housing_volume':100},198,{}),
 ('Q-RENEW',{'capacity':200,'fraction':30,'old_removed':'yes'},54,{}),
 ('PLAN-AUTO',{'dose':12,'interval':400,'operating_hours':8000,'cartridge':120,'stroke':1.2},.03,{}),
 ('L-NSK-GENERAL',{'nmax':10000,'load_ratio':.08},10**3.7428,SEALED),
 ('L-NSK-WIDE',{'nmax':10000,'load_ratio':.08},10**4.1904,SEALED),
 ('L-JTEKT',{'load_ratio':.03},10**4.6125,{'bearing_index':2,'bearing_changes':{'construction':'sealed','serviceable':False,'single_row_deep_groove':True},'rpm':1000,'temperature':40}),
 ('Q-SKF-PRECISION-MANUAL',{'v_ref':12,'k':.5},6,{'bearing_index':3}),
 ('T-STLE',{'f_temp':1,'f_dust':1,'f_moisture':1,'f_vibration':1,'f_position':1},2400,{}),
 ('T-SKF',{'base_interval':1000,'bf':2,'environment_factor':1,'allow_cold_extension':'no'},1000,{}),
 ('Q-FILL',{'capacity':200,'fraction':30},54,{}),
 ('Q-NACHI-INIT',{},100000/350,{}),
 ('Q-NTN-INIT',{'mass_kg':1,'k_space':35,'fraction':40},12.6,{}),
 ('Q-SKF-VOL',{'mass_kg':4.8},193.89,{}),
 ('Q-NTN-VOL',{'mass_kg':1,'k_space':35},35,{}),
 ('Q-NACHI-RELUB',{'inner_width':40},36,{}),
 ('Q-NKE-W',{},16.56,{}),('Q-NKE-M',{},24.84,{}),('Q-NKE-Y',{},33.12,{}),
 ('T-NKE-LIFE',{'series':'spherical:222'},3300,{}),
 ('T-NKE-INITIAL',{'series':'spherical:222','initial_fraction':.5,'environment_factor':1},1650,{}),
 ('T-SNR',{'fb':2300,'te':.5,'ta':.8,'tt':.3},276,{'bearing_index':1,'rpm':1500,'temperature':90}),
 ('Q-SNR',{'c':.0028},8.624,{'bearing_index':1,'rpm':1500,'temperature':90}),
 ('T-NTN-MANUAL',{'n_limit':11000,'f_load':.96,'f_contact':1,'base_interval':5500,'ultage':'no'},5500,{'bearing_index':2,'rpm':3600,'temperature':80}),
 ('T-JTEKT-MANUAL',{'base_interval':5000,'a':1},5000,{}),
 ('T-DUTY',{'share':60,'t1':2000,'t2':500},1000/1.1,{}),
]
BLOCKED={'Q-STLE-W','Q-STLE-M','Q-STLE-Y','Q-FAG-CONTINUOUS','Q-AUTO-OEM','T-NTN','T-JTEKT','Q-T-PRECISION','OEM','CONTACT','OIL-GEAR-JOURNAL-SEAL'}
# Keep first explicit control for each card, with original suite retained.
CONTROLS={}
for mid,p,expected,kw in [*HANDBOOK_CASES,*LEGACY_CASES]:
    CONTROLS.setdefault(mid,(deepcopy(p),expected,deepcopy(kw)))
for mid in BLOCKED:
    CONTROLS[mid]=({},None,{})

def fixture(mid):
    p,expected,kw=deepcopy(CONTROLS[mid])
    c=METHODS[mid]
    if mid in ('Q-NKE-W','Q-NKE-M','Q-NKE-Y'):
        p.update(displacement='outlet',displacement_ref=REF)
    if any(f['key']=='reading_ref' for f in c['fields']):
        p.setdefault('reading_ref',REF)
    b={**BEARINGS[kw.get('bearing_index',0)],'serviceable':True,'side':True,'ring':True,'metal_cage':True,'housing_applicable':True,**kw.get('bearing_changes',{})}
    g={**GREASES[0],'density':kw.get('density',.9)}
    if mid=='L-NSK-GENERAL':g['base_oil']='Минеральное'
    if mid=='L-NSK-WIDE':g['base_oil']='Синтетическое'
    a={'family':'bare'}
    if mid in HOUSING_METHODS|INSERT_METHODS|SEAL_METHODS|PURGE_METHODS or mid=='Q-FAG-LIMITED':
        port={'state':'installed','reference':REF}
        a={'family':'pillow' if mid in INSERT_METHODS else 'split',
           'designation':'QA synthetic assembly','reference':REF,'origin':'assumed',
           'bearing_ref':{k:b[k] for k in ('designation','family','bore_mm','outer_mm','width_mm')},
           'seal':'labyrinth','end_cover':'none','preferred_route':'side_left','seal_zone':'seal_left',
           'ports':{k:dict(port) for k in ('side_left','ring','seal_left','escape')},
           'bearing_volume':p.get('bearing_volume',200),
           'housing_left_volume':p.get('housing_volume',100)*.4,
           'housing_right_volume':p.get('housing_volume',100)*.6,
           'seal_left_volume':p.get('volume',12) if mid=='Q-SEAL-FILL' else 12,
           'seal_right_volume':8}
        if mid=='Q-FAG-LIMITED':a['ports']['escape']={'state':'not_present','reference':REF}
    x=MultiInput.model_validate(dict(bearing=b,grease=g,rpm=kw.get('rpm',500),temperature_c=kw.get('temperature',70),
      same_grease=True,grease_compatible=True,assembly=a,methods=[dict(id=mid,params=p,conditions_confirmed=True)]))
    return x,expected

def test_exact_inventory_100_cards():
    assert set(CONTROLS)==set(METHODS)
    assert len(METHODS)==100 and len(BLOCKED)==11
    assert {m['id'] for m in METHODS.values() if m['review']=='blocked_source'}==BLOCKED
    for m in METHODS.values():
        assert m['source_location'] and m['notes'] and m['formula'] and m['basis']
        assert m['planned_scene'] and m['revision'], m['id']
        if m['id'] in {'CONTACT','OIL-GEAR-JOURNAL-SEAL'}:
            assert m['handbook_sections']==[] and m['planned_scene']=='future_research' and m['review']=='blocked_source',m['id']
        else:
            assert m['handbook_sections'] and all(1<=n<=49 for n in m['handbook_sections']),m['id']
        assert m['unit'] or m['id'] in BLOCKED

@pytest.mark.parametrize('mid',sorted(CONTROLS))
def test_current_revision_control(mid):
    x,expected=fixture(mid)
    report=make_report(x);r=report['results'][0]
    assert report['revision']==ASSEMBLY_REV and report['approved'] is False
    if expected is None:
        assert r['status']=='blocked_source' and r['value'] is None,r
    else:
        assert r['status']=='conditional',r
        assert r['value']==pytest.approx(expected,abs=.03 if mid=='Q-SKF-VOL' else 1e-8),r
    assert verify_report(report)==report
