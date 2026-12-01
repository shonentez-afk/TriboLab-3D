"""Handbook P2-A: independent arithmetic fixtures, not OEM approvals."""
import json
from pathlib import Path
from copy import deepcopy
import pytest
from tribolab.multicalc import METHODS,DEV2_METHODS,DEV2_REV,LEGACY_REV,REV,BEARINGS,GREASES,MultiInput,make_report,verify_report
from tribolab.engineering_store import EngineeringStore,SaveReport

REF='Handbook fixture; manual source reading/synthetic input, not a production norm'
ASSEMBLY={'bearing_volume':193.89,'bearing_fraction':100,'housing_volume':600,'housing_fraction':40,'additional_mass':10.8,'distinct_zones':'yes'}
HOUSING={'bearing_volume':193.89,'housing_volume':600,'additional_mass':10.8,'specific_housing':'yes'}
CALENDAR={'period':'month','interval_approved':'yes','escape_confirmed':'yes'}
SCH={'base_interval':8000,'kf':8,'c0_p':20,'kt':.5,'kp':.8,'kr':1,'ku':.8,'ks':.6,'scope_confirmed':'yes'}
GFT={'f10':10000,'f1':.8,'f2':.6,'f5':1,'f6':1,'other_factors_accounted':'yes'}
FULL={'f10':10000,'kn':2,'kb':.5,'f1':.8,'f2':.6,'f3':.9,'f4':1,'f5':1,'f6':1,'scope_confirmed':'yes'}
STLE={'housing_temp':60,'dust':'light_nonabrasive','moisture':'below80','peak_vibration':1,'orientation':'horizontal'}
SKF={'row':'srb_213_222_238_239','c_p':15,'nmax':3000,'base_interval':1000,'ring_rotation':'inner','orientation':'horizontal','cold_extension':'no','cage_reduction':'no','environment_factor':1,'row_confirmed':'yes'}
OEM={'value':24,'equipment':'fixture exact unit','scope_confirmed':'yes'}
SEALED={'bearing_index':2,'bearing_changes':{'construction':'sealed','serviceable':False,'single_row_deep_groove':True},'rpm':3600,'temperature':90}


def calc(mid,p=None,*,bearing_index=0,bearing_changes=None,rpm=500,temperature=70,density=.9,confirmed=True,revision=REV,proof=True):
    p=dict(p or {})
    c=METHODS[mid] if revision==REV else DEV2_METHODS[mid]
    if proof and any(f['key']=='reading_ref' for f in c['fields']):p.setdefault('reading_ref',REF)
    x=MultiInput.model_validate(dict(bearing={**BEARINGS[bearing_index],'serviceable':True,'side':True,'ring':True,'metal_cage':True,'housing_applicable':True,**(bearing_changes or {})},grease={**GREASES[0],'density':density},rpm=rpm,temperature_c=temperature,grease_compatible=True,same_grease=True,methods=[dict(id=mid,params=p,conditions_confirmed=confirmed)]))
    return make_report(x,revision)['results'][0]

# Explicit expected values from handbook examples or independently specified
# synthetic parameters. None of the manual chart inputs are generated curves.
CASES=[
 ('Q-NSK-INIT',{'volume':200,'fraction':60,'nmax':2000},108,{}),
 ('Q-NSK-INIT',{'volume':200,'fraction':40,'nmax':800},72,{}),
 ('Q-SNR-FILL',{'volume':200,'fraction':25},45,{}),
 ('Q-NACHI-FILL',{'volume':200,'fraction':40},72,{}),
 ('Q-JTEKT-FILL',{'volume':200,'fraction':40},72,{}),
 ('Q-JTEKT-FILL-LOW',{'volume':200,'fraction':75,'low_speed':'yes'},135,{}),
 ('Q-KOYO-INSERT-FACTORY',{'volume':20,'fraction':35,'insert':'yes'},6.3,SEALED),
 ('Q-ASSEMBLY-FILL',ASSEMBLY,401.301,{}),
 ('Q-SNL-LOW',{**HOUSING,'housing_fraction':75},590.301,{}),
 ('Q-SNV-FILL',{**HOUSING,'housing_fraction':60},509.301,{}),
 ('Q-SNCD-FILL',{**HOUSING,'housing_fraction':60},509.301,{}),
 ('Q-SNR-HOUSING-FILL',{'housing_volume':600,'housing_fraction':50,'specific_housing':'yes'},270,{}),
 ('Q-SEAL-FILL',{'volume':12,'fraction':100,'distinct_zone':'yes'},10.8,{}),
 ('Q-SNR-INIT',{'increase':'plus20','unit_confirmed':'yes','escape_confirmed':'yes'},18.48,{'bearing_index':1}),
 ('Q-SNR-INIT-VOLUME',{'increase':'base','unit_confirmed':'yes','escape_confirmed':'no'},15.4,{'bearing_index':1}),
 ('Q-FAG',CALENDAR,24.84,{}),
 ('Q-KLUBER',{'period':'month','interval_approved':'yes'},24.84,{}),
 ('Q-NSK-SAF',{**CALENDAR,'period':'special','saf':'yes'},8.28,{}),
 ('Q-RENEW-ASSEMBLY',{**ASSEMBLY,'old_removed':'yes'},401.301,{}),
 ('Q-PURGE',{'dose':16,'multiplier':2.5,'escape_confirmed':'yes','procedure_confirmed':'yes'},40,{}),
 ('Q-GL1',{'initial_mass':200,'fraction':60,'exact_gl1':'yes'},120,{}),
 ('Q-FAG-STANDSTILL',{'standstill_confirmed':'yes','escape_confirmed':'yes','procedure_confirmed':'yes'},82.8,{}),
 ('Q-KLUBER-STANDSTILL',{'standstill_confirmed':'yes','escape_confirmed':'yes','procedure_confirmed':'yes'},82.8,{}),
 ('PLAN-FEED-DAILY',{'dose':12,'interval':600,'hours_day':16,'cartridge':120,'operating_hours':8000,'basis_ref':REF},.02,{}),
 ('Q-SKF-CONTINUOUS',{'k':.3,'continuous_confirmed':'yes','escape_confirmed':'yes'},.2484,{}),
 ('Q-KLUBER-CONTINUOUS',{'volume':200,'k':.5,'continuous_confirmed':'yes','escape_confirmed':'yes'},100,{}),
 ('Q-SCHAEFFLER-HOT-FEED',{'volume':200,'fraction':1.5,'continuous_confirmed':'yes','escape_confirmed':'yes'},3,{}),
 ('T-SCHAEFFLER-LIFE',SCH,1536,{}),
 ('T-SCHAEFFLER',SCH,768,{}),
 ('T-FAG-LEGACY',{'life':4800,'fraction':60},2880,{}),
 ('T-NSK',{'base_interval':6000,'load_ratio':.08,'kp':1},3000,{'bearing_index':3,'temperature':85,'rpm':1500}),
 ('T-NSK-SELF-LUBE',{'life':4800,'insert_confirmed':'yes'},1600,{}),
 ('T-KOYO-INSERT',{'life':4800,'fraction':25,'insert_confirmed':'yes'},1200,{}),
 ('T-NACHI',{'base_interval':5000,'scope_confirmed':'yes'},5000,{}),
 ('T-GFT-KLUBER',GFT,4800,{}),
 ('T-GFT-INTERVAL',{**GFT,'fraction':70},3360,{}),
 ('T-KLUBER-F10Q',FULL,4320,{}),
 ('T-KLUBER-F10Q-INTERVAL',{'life':4320,'fraction':50},2160,{}),
 ('L-SKF-GPF',{'gpf':1,'base_interval':5400,'load_factor':.5,'scope_confirmed':'yes'},2700,SEALED),
 ('L-SKF-GPF-L1',{'l10':5400,'scope_confirmed':'yes'},2000,SEALED),
 ('L-NACHI',{'nmax':10000,'r_limit':1,'temperature_limit':100,'mineral_lithium':'yes'},10**3.636,SEALED),
 ('T-SKF-PRECISION-MANUAL',{'base_interval':1000,**{'c'+str(i):(.5 if i==1 else 1) for i in range(1,9)}},500,{'bearing_index':3}),
 ('Q-OEM-RELUBE',OEM,24,{}),('T-OEM-RELUBE',OEM,24,{}),('Q-OEM-INITIAL',OEM,24,{}),('Q-OEM-SEAL',OEM,24,{}),('Q-TIMKEN-RESULT',OEM,24,{}),
 ('Q-ABB-DAILY',{'dose':55,'interval':7600,'system':'single','equipment':'M3_P315_ 4p DE 50Hz','system_confirmed':'yes'},55*24/7600,{}),
 ('Q-ABB-DAILY',{'dose':40,'interval':7600,'system':'central_approved','equipment':'M3_P315_ 4p NDE 50Hz','system_confirmed':'yes'},40*72/7600,{}),
 ('PLAN-WORK',{'interval':1600,'hours_day':24,'annual_hours':8000,'dose':16,'supports':4,'ppr_days':14,'basis_ref':REF},1600,{}),
 ('PLAN-STROKE',{'before':42,'after':58,'strokes':10,'dose':16.56,'tolerance':.6},10.35,{}),
 ('T-STLE-CATEGORIES',STLE,2400,{}),
 ('T-STLE-CATEGORIES',{**STLE,'housing_temp':75,'dust':'heavy_nonabrasive'},840,{}),
 ('PLAN-VOLUME-RATE',{'mass_rate':.9,'basis_ref':REF},1,{}),
 ('T-DUTY-4',{'a1':60,'t1':2000,'a2':40,'t2':500,'a3':0,'t3':1,'a4':0,'t4':1,'scope_confirmed':'yes'},100/.11,{}),
 ('PLAN-SNR-PAIR',{'fb':2300,'te':.5,'ta':.8,'tt':.3,'c':.0028,'pair_confirmed':'yes'},276,{'bearing_index':1,'rpm':1500,'temperature':90}),
 ('Q-NACHI-INIT-CONVERT',{'same_volume':'yes'},100000/350*1.1,{'density':.99}),
 ('PLAN-EQUIVALENT-LOAD',{'fr':2,'fa':1,'x':.5,'y':1.5,'basis_ref':REF},2.5,{}),
 ('L-FATIGUE-BASE',{'c':21.6,'p':2,'exponent':'ball','basis_ref':REF},5832,{'bearing_index':2,'rpm':3600}),
 ('T-SKF-CHECKED',SKF,1000,{}),
 ('T-SKF-CHECKED',{**SKF,'orientation':'vertical'},250,{'temperature':85}),
 ('Q-FAG-LIMITED',OEM,24,{}),
 ('Q-KLUBER-PURGE-VOLUME',{'dose':20,'multiplier':2.5,'escape_confirmed':'yes','procedure_confirmed':'yes'},50,{}),
 ('PLAN-SKF-RENEW',{'limit':5,'done':3,'scope_confirmed':'yes'},2,{}),
]
@pytest.mark.parametrize('mid,p,expected,kw',CASES,ids=[str(i)+'-'+r[0] for i,r in enumerate(CASES)])
def test_handbook_arithmetic(mid,p,expected,kw):
    r=calc(mid,p,**kw)
    assert r['status']=='conditional',r
    assert r['value']==pytest.approx(expected),r
    assert not r['production_approved']


def test_every_new_active_method_has_positive_fixture():
    active={m['id'] for m in METHODS.values() if m['handler'].startswith('handbook:') and m['review']!='blocked_source'}
    assert active=={r[0] for r in CASES}


def test_handbook_scope_and_units():
    assert calc('Q-KLUBER',{'period':'month','interval_approved':'yes'},density=1.95)['mass_equivalent_g']==pytest.approx(48.438)
    assert calc('Q-KLUBER',{'period':'month','interval_approved':'yes'},density=None)['value']==pytest.approx(24.84)
    assert calc('Q-KLUBER-STANDSTILL',{'standstill_confirmed':'yes','escape_confirmed':'yes','procedure_confirmed':'yes'})['mass_equivalent_g']==pytest.approx(74.52)
    for id in ('Q-STLE-W','Q-STLE-M','Q-STLE-Y','Q-FAG-CONTINUOUS'):assert calc(id)['status']=='blocked_source'
    assert calc('Q-PURGE',{'dose':16,'multiplier':2,'escape_confirmed':'no','procedure_confirmed':'yes'})['status']=='out_of_domain'
    assert calc('Q-SEAL-FILL',{'volume':12,'fraction':100,'distinct_zone':'yes'},bearing_changes={'housing_applicable':None})['status']=='missing_input'
    assert calc('Q-ASSEMBLY-FILL',{**ASSEMBLY,'distinct_zones':'no'})['status']=='out_of_domain'
    assert calc('Q-RENEW-ASSEMBLY',{**ASSEMBLY,'old_removed':'no'})['status']=='out_of_domain'
    assert calc('Q-SNR-INIT',{'increase':'plus20','unit_confirmed':'yes','escape_confirmed':'no'})['status']=='out_of_domain'
    assert calc('Q-NSK-INIT',{'volume':200,'fraction':60,'nmax':800})['status']=='out_of_domain'
    assert calc('T-GFT-KLUBER',{**GFT,'other_factors_accounted':'no'})['status']=='out_of_domain'
    assert calc('T-SKF-CHECKED',SKF,proof=False)['status']=='missing_input'
    assert calc('T-SKF-CHECKED',SKF,confirmed=False)['status']=='missing_input'
    assert calc('T-SKF-CHECKED',{**SKF,'c_p':4},rpm=1500)['status']=='out_of_domain'
    assert calc('T-SKF-CHECKED',{**SKF,'row':'cyl_floating'})['status']=='out_of_domain'
    assert calc('T-STLE-CATEGORIES',STLE,rpm=1500)['status']=='out_of_domain'
    assert calc('L-NACHI',{'nmax':10000,'r_limit':1,'temperature_limit':80,'mineral_lithium':'yes'},**SEALED)['status']=='out_of_domain'
    assert calc('L-SKF-GPF',{})['status']=='missing_input'
    assert calc('L-SKF-GPF',{},revision=DEV2_REV)['status']=='blocked_source'
    assert calc('Q-OEM-RELUBE',OEM,**SEALED)['status']=='out_of_domain'
    assert calc('T-DUTY-4',{'a1':60,'t1':2000,'a2':50,'t2':500,'a3':0,'t3':1,'a4':0,'t4':1,'scope_confirmed':'yes'})['status']=='out_of_domain'


def test_handbook_planning_details():
    x=calc('PLAN-FEED-DAILY',CASES[23][1]);assert x['planning']['daily_g']==.32 and x['planning']['cartridge_days']==375
    y=calc('PLAN-WORK',{'interval':1650,'hours_day':24,'annual_hours':8000,'dose':16,'supports':4,'ppr_days':14,'basis_ref':REF})['planning'];assert y['interval_days']==68.75 and y['ppr_days']==56 and y['remaining_hours']==306
    z=calc('PLAN-STROKE',{'before':42,'after':58,'strokes':10,'dose':16.56,'tolerance':.6})['planning'];assert z['floor_strokes']==10 and z['ceil_strokes']==11 and z['floor_within_tolerance'] and not z['ceil_within_tolerance']
    s=calc('PLAN-SNR-PAIR',{'fb':2300,'te':.5,'ta':.8,'tt':.3,'c':.0028,'pair_confirmed':'yes'},bearing_index=1,rpm=1500,temperature=90)['planning'];assert s['dose_g']==pytest.approx(8.624) and s['average_feed_g_h']==pytest.approx(8.624/276)


def test_dev2_exact_replay_after_expansion(tmp_path):
    old=json.loads((Path(__file__).parent/'fixtures'/'p2_dev2_reference.json').read_text(encoding='utf-8'))
    assert old['revision']==DEV2_REV and old['sha256']=='e6194151f885160b89aebd6754eaad5daca63ccbb6e4f0d68cb9511966520fff'
    assert verify_report(old)==old
    store=EngineeringStore(tmp_path/'legacy.db');meta=store.save(SaveReport(name='dev2 replay',report=old));assert store.load(meta['id'])['report']==old
    bad=deepcopy(old);bad['results'][0]['value']=999
    with pytest.raises(ValueError):verify_report(bad)


def test_handbook_traceability_and_scene_contract():
    from tribolab.handbook_coverage import ROWS,SCENES,SCENE_GROUPS,EXTENSIONS,sections
    assert set(ROWS)==set(range(1,50))
    assert all(ids and scene and remaining for ids,scene,remaining in ROWS.values())
    mapped={m for ids,_,_ in ROWS.values() for m in ids.split()}
    assert mapped|EXTENSIONS==set(METHODS)
    assert set(SCENES)==set(METHODS)
    assert sum(len(ids.split()) for ids in SCENE_GROUPS.values())==len(METHODS)
    for id,card in METHODS.items():
        assert card['handbook_sections']==sections(id) and card['planned_scene']==SCENES[id]
    assert SCENES['Q-HOUSING-SIDE']=='split_side' and SCENES['Q-HOUSING-RING']=='split_ring'
    assert SCENES['Q-OEM-SEAL']=='seal_zone' and SCENES['Q-FAG-LIMITED']=='limited_without_escape'
    assert all('planned_scene' not in x for x in DEV2_METHODS.values())

@pytest.mark.parametrize('idx,side,ring,month',[(0,41.4,16.56,24.84),(1,15.4,6.16,9.24),(2,4.96,1.984,2.976),(3,9,3.6,5.4)])
def test_handbook_section42_all_four_bearings(idx,side,ring,month):
    assert calc('Q-SKF-SIDE',bearing_index=idx)['value']==pytest.approx(side)
    assert calc('Q-SKF-RING',bearing_index=idx)['value']==pytest.approx(ring)
    assert calc('Q-FAG',CALENDAR,bearing_index=idx)['value']==pytest.approx(month)
    v=calc('Q-KLUBER',{'period':'month','interval_approved':'yes'},bearing_index=idx)
    assert v['unit']=='cm3' and v['value']==pytest.approx(month) and v['mass_equivalent_g']==pytest.approx(.9*month)


def test_handbook_comparisons_sections43_to48():
    # §43 A: open 6206. NTN example B has different load, not a mean.
    assert calc('T-STLE-CATEGORIES',STLE,bearing_index=2,rpm=3600)['value']==pytest.approx(5900,abs=1)
    assert calc('T-NKE-LIFE',{'series':'ball:160/60/62'},bearing_index=2,rpm=3600)['value']==pytest.approx(3264,abs=1)
    # §44 NTN chart is a supplied reading from the documented example.
    nt={'n_limit':11000,'f_load':.96,'f_contact':1,'base_interval':5500,'ultage':'no'}
    assert calc('T-NTN-MANUAL',nt,bearing_index=2,rpm=3600,temperature=80)['value']==5500
    assert calc('T-NTN-MANUAL',nt,bearing_index=2,rpm=3600,temperature=90)['value']==pytest.approx(3666.6666667)
    # §45 and §46: explicitly different housing and bearing temperatures.
    assert calc('T-STLE-CATEGORIES',{**STLE,'housing_temp':90,'dust':'heavy_nonabrasive'},bearing_index=1,rpm=1500,temperature=90)['value']==pytest.approx(135.1,abs=.1)
    assert calc('T-STLE-CATEGORIES',{**STLE,'housing_temp':75},bearing_index=3,rpm=1500,temperature=85)['value']==pytest.approx(2799.8,abs=.1)
    # §47 22220 base/initial intervals and distinct operations.
    assert calc('T-NKE-LIFE',{'series':'spherical:222'})['value']==3300
    for f,t in [(.5,1650),(.6,1980)]:
        assert calc('T-NKE-INITIAL',{'series':'spherical:222','initial_fraction':f,'environment_factor':1})['value']==pytest.approx(t)
    # §48 resource of sealed bearings, not relubrication.
    for id,p,expected in [('L-NSK-GENERAL',{'nmax':10000,'load_ratio':.05},5531),('L-NSK-WIDE',{'nmax':10000,'load_ratio':.05},15502),('L-NACHI',{'nmax':10000,'r_limit':1,'temperature_limit':100,'mineral_lithium':'yes'},4325),('L-JTEKT',{'load_ratio':.05},5229)]:
        assert calc(id,p,**SEALED)['value']==pytest.approx(expected,abs=3)
