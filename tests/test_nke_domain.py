"""Dev5 guards and byte-identical replay of an actual dev4 CI passport/study."""
from copy import deepcopy
import pytest
from tribolab.assembly import ASSEMBLY_REV,ASSEMBLY_V4_REV
from tribolab.multicalc import MultiInput,BEARINGS,GREASES,make_report,verify_report
from tribolab.workspace import SweepRequest,sweep,StudyImport,import_study
from tribolab.protocol import canonical
from test_assembly import A,B

REF='Synthetic verification fixture; not OEM approval'
def case(mid='T-NKE-LIFE',series='spherical:222',designation='22220',T=70,base_oil='',assembly=None,params=None):
    if params is None:
        params={'series':series} if mid.startswith('T-') else {'displacement':'outlet','displacement_ref':REF}
        if mid=='T-NKE-INITIAL':params.update(initial_fraction=.5,environment_factor=1,reading_ref=REF)
    return MultiInput.model_validate(dict(bearing={**B,'designation':designation},grease={**GREASES[0],'base_oil':base_oil},rpm=500,temperature_c=T,
        assembly=assembly or {'family':'bare'},methods=[dict(id=mid,params=params,conditions_confirmed=True)]))
@pytest.mark.parametrize('designation,series,status',[
    ('22220 CC/W33','spherical:222','conditional'),
    ('22320 E','spherical:222','out_of_domain'),
    ('22320 E','spherical:223','conditional'),
    ('222200','spherical:222','missing_input'),
    ('Special 22220','spherical:222','missing_input'),
    ('222/500','spherical:222','missing_input'),
])
def test_nke_designation_guard(designation,series,status):
    r=make_report(case(series=series,designation=designation))
    assert r['revision']==ASSEMBLY_REV and r['results'][0]['status']==status,r
    assert (r['results'][0]['value'] is not None)==(status=='conditional')
    assert verify_report(r)==r

@pytest.mark.parametrize('base_oil,T,status,value',[
    ('Минеральное',85,'conditional',825),
    ('mineral oil',100,'conditional',412.5),
    ('',85,'missing_input',None),
    ('unknown',85,'missing_input',None),
    ('PAO',85,'out_of_domain',None),
    ('Синтетическое',85,'out_of_domain',None),
    ('PAO',70,'conditional',1650),
])
def test_nke_hot_mineral_guard(base_oil,T,status,value):
    r=make_report(case('T-NKE-INITIAL',T=T,base_oil=base_oil))
    assert r['results'][0]['status']==status,r
    assert r['results'][0]['value']==value
    assert verify_report(r)==r

@pytest.mark.parametrize('mode,state,capacity,status',[
    ('outlet','installed',True,'conditional'),
    ('outlet','plugged',True,'out_of_domain'),
    ('outlet','unknown',True,'missing_input'),
    ('receiver_space','not_present',True,'conditional'),
    ('receiver_space','not_present',False,'missing_input'),
])
def test_nke_housed_displacement(mode,state,capacity,status):
    a=deepcopy(A);a['ports']['escape']={'state':state,'reference':REF}
    if not capacity:a['housing_left_volume']=None
    r=make_report(case('Q-NKE-W',assembly=a,params={'displacement':mode,'displacement_ref':REF}))
    assert r['results'][0]['status']==status,r
    assert verify_report(r)==r

def test_missing_displacement_and_bare_receiver_are_rejected():
    assert make_report(case('Q-NKE-W',params={}))['results'][0]['status']=='missing_input'
    assert make_report(case('Q-NKE-W',params={'displacement':'receiver_space','displacement_ref':REF}))['results'][0]['status']=='out_of_domain'

def test_dev4_real_ci_hash_replay_and_new_study_guard():
    # 46591002580/artifacts/15458519197, p2-browser/sensitivity-base.json.
    x=MultiInput.model_validate(dict(bearing=B,grease=GREASES[0],rpm=500,temperature_c=60,
        assembly={'family':'bare','bearing_volume':200,'origin':'assumed','reference':'Synthetic illustration test; not OEM'},
        methods=[dict(id='T-NKE-LIFE',params={'series':'spherical:222'},conditions_confirmed=True)]))
    old=make_report(x,ASSEMBLY_V4_REV)
    assert old['sha256']=='58e916dabc2051ef6bc013f7f1a21c80eea7b5b68ce0bd3247aef7a5fac5e563'
    req=SweepRequest(report=old,method_id='T-NKE-LIFE',axis='rpm',start=250,end=1000,points=4,range_confirmed=True)
    with pytest.raises(ValueError):sweep(req)
    existing=sweep(req,replay=True)
    assert existing['sha256']=='c6bd3a58fc3fa06c687321e6d02725beec6960ffe76a5caebad4321ebf9f84e1'
    assert import_study(StudyImport(report=old,raw=canonical(existing).decode()))==existing
    new=make_report(x)
    assert new['revision']==ASSEMBLY_REV and new['sha256']!=old['sha256']
    assert verify_report(old)==old and verify_report(new)==new

def test_legacy_replay_preserves_previous_guard_behavior():
    x=case(series='spherical:222',designation='22320')
    old=make_report(x,ASSEMBLY_V4_REV)
    assert old['results'][0]['status']=='conditional' and verify_report(old)==old
    assert make_report(x)['results'][0]['status']=='out_of_domain'

@pytest.mark.parametrize('designation,family,row',[
    ('22220 EK','spherical','spherical:222'),
    ('22320 E','spherical','spherical:223'),
    ('6205','ball','ball:160/60/62'),
    ('6306 C3','ball','ball:63'),
    ('7204 B','angular','angular:72 B'),
    ('NJ 220 E','cylindrical','cylindrical:N10/N2/N2E'),
    ('30205','tapered','tapered:302/320/322'),
    ('222200','spherical',None),
    ('222/500','spherical',None),
    ('SPECIAL 22220','spherical',None),
    ('22220 EK','ball',None),
    ('6205','needle',None),
])
def test_nke_hint_uses_same_classifier_and_readonly_rpc(tmp_path,designation,family,row):
    from tribolab.nke_domain import series_candidates,suggest_series
    from tribolab.desktop import DesktopService
    from tribolab.multicalc import NKE_SERIES
    p={'designation':designation,'family':family}
    expected=[row] if row else []
    assert series_candidates(designation,family)==expected
    result=suggest_series(p)
    assert result['candidates']==expected
    assert result['status']==('matched' if row else 'unrecognized')
    assert result['scope']=='designation_hint_only'
    assert result['production_approved'] is False and result['applicability_verified'] is False
    assert all(k in NKE_SERIES for k in expected)
    service=DesktopService(tmp_path)
    assert service.dispatch('method.nke.suggest',p)==result
    assert service.dispatch('quick.draft.recovery.get',{})=={'entry':None}

@pytest.mark.parametrize('bad',[{}, {'designation':'x'*101,'family':'ball'},
    {'designation':'6205','family':'unknown'}, {'designation':6205,'family':'ball'},
    {'designation':'6205','family':'ball','series':'ball:63'}])
def test_nke_hint_rejects_bad_contract(bad):
    from tribolab.nke_domain import suggest_series
    with pytest.raises(ValueError):suggest_series(bad)

def test_all_nke_rows_hint_and_existing_guard_agree():
    from tribolab.nke_domain import ROWS, series_candidates, suggest_series, check_series
    from tribolab.multicalc import Missing, Domain, require
    # Explicit reference examples for every row of the unchanged table.
    # These are basic designation shapes, not a declaration of OEM applicability.
    examples={
        'ball:160/60/62':'6205', 'ball:63':'6305', 'ball:64':'6405',
        'angular:72 B':'7205 B', 'angular:73 B/32/33':'7305 B',
        'angular:QJ2':'QJ205', 'angular:QJ3':'QJ305',
        'self_aligning:12/22':'1205', 'self_aligning:13/23':'2305',
        'cylindrical:N10/N2/N2E':'NU205', 'cylindrical:N3/N3E':'NJ305',
        'cylindrical:N4':'NUP405', 'tapered:302/320/322':'30205',
        'tapered:303/313':'31305', 'tapered:323':'32305',
        'spherical:222':'22220 EK', 'spherical:223':'22320 E',
    }
    assert set(examples)==set(ROWS)
    families=['ball','angular','self_aligning','cylindrical','spherical','tapered','needle','thrust']
    for row,designation in examples.items():
        family=row.split(':')[0]
        for spelling in (designation, ' '+designation.lower()+' '):
            assert series_candidates(spelling,family)==[row]
            assert suggest_series({'designation':spelling,'family':family})['candidates']==[row]
            for selected in examples:
                if selected==row:
                    assert check_series(spelling,family,selected,require,Missing)==row
                else:
                    with pytest.raises(Domain,match='выбранная строка таблицы 9.5 не соответствует обозначению'):
                        check_series(spelling,family,selected,require,Missing)
            for wrong_family in families:
                if wrong_family==family:continue
                assert not series_candidates(spelling,wrong_family)
                with pytest.raises(Missing,match='точная серия обозначения не распознана'):
                    check_series(spelling,wrong_family,row,require,Missing)
    for designation in ('222200','222/500','Special 22220'):
        assert suggest_series({'designation':designation,'family':'spherical'})['candidates']==[]
        with pytest.raises(Missing,match='точная серия обозначения не распознана'):
            check_series(designation,'spherical','spherical:222',require,Missing)
