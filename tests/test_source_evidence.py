"""Supplementary review is not an implicit change of any calculation revision."""
from tribolab.multicalc import METHODS,LEGACY_METHODS,DEV2_METHODS,make_report,verify_report
from tribolab.source_evidence import SOURCE_EVIDENCE
from test_method_evidence import fixture
def test_evidence_locators_and_blocks():
    assert len(SOURCE_EVIDENCE)==27
    for mid,e in SOURCE_EVIDENCE.items():
        assert METHODS[mid]['source_evidence']==e
        assert e['edition'] and e['locator'] and e['finding'] and e['remaining'] and e['url'].startswith('https://')
        if e['level']=='conflict_blocked':
            assert METHODS[mid]['review']=='blocked_source'
        x,expected=fixture(mid)
        r=make_report(x)
        assert verify_report(r)==r
        assert 'source_evidence' not in r['results'][0]
    assert all('source_evidence' not in m for m in LEGACY_METHODS.values())
    assert all('source_evidence' not in m for m in DEV2_METHODS.values())

def test_skf_published_geometry_and_rounding():
    import pytest
    from tribolab.multicalc import BEARINGS,GREASES,MultiInput
    b={**BEARINGS[0],'designation':'22328 CCJA/W33VA405','bore_mm':140.,'outer_mm':300.,'width_mm':102.,'construction':'open','serviceable':True,'ring':True,'metal_cage':True}
    x=MultiInput.model_validate(dict(bearing=b,grease=GREASES[0],rpm=756.,temperature_c=75.,same_grease=True,grease_compatible=True,assembly={'family':'bare'},methods=[
        dict(id='Q-SKF-RING',params={},conditions_confirmed=True),
        dict(id='Q-SKF-VOL',params={'mass_kg':36.5},conditions_confirmed=True)]))
    report=make_report(x)
    dose,volume=report['results']
    assert dose['status']==volume['status']=='conditional'
    assert dose['value']==pytest.approx(61.2)
    assert volume['value']==pytest.approx(960.2999522372174)
    rounded=3.14/4000*102*(300**2-140**2)-36.5/.0078
    assert round(rounded)==957
    assert verify_report(report)==report


# Independent transcription of the Fersa original indexed table 9.5, not a
# value derived from NKE_SERIES. Revisions and stored hashes stay unchanged.
NKE_TABLE_95={
    'ball:160/60/62':(75,18),'ball:63':(65,18),'ball:64':(55,18),
    'angular:72 B':(65,18),'angular:73 B/32/33':(55,18),
    'angular:QJ2':(65,18),'angular:QJ3':(55,18),
    'self_aligning:12/22':(75,18),'self_aligning:13/23':(65,18),
    'cylindrical:N10/N2/N2E':(75,18),'cylindrical:N3/N3E':(65,18),'cylindrical:N4':(55,18),
    'tapered:302/320/322':(20,7),'tapered:303/313':(18,7),'tapered:323':(15,7),
    'spherical:222':(20,7),'spherical:223':(15,7),
}

def test_nke_original_indexed_table_all_groups():
    from tribolab.multicalc import NKE_SERIES,BEARINGS,GREASES,MultiInput
    import pytest
    assert NKE_SERIES==NKE_TABLE_95
    codes=['6020','6320','6420','7220 B','7320 B','QJ220','QJ320','1220','1320','NU1020','NU320 E','N420','30220','30320','32320','22220','22320']
    for (series,(a,beta)),code in zip(NKE_TABLE_95.items(),codes,strict=True):
        family=series.split(':')[0]
        bearing={**BEARINGS[0],'designation':code,
                 'family':family,'width_kind':'T' if family=='tapered' else 'B',
                 'bore_mm':100.,'outer_mm':180.,'width_mm':46.,'serviceable':True}
        x=MultiInput.model_validate(dict(bearing=bearing,grease=GREASES[0],rpm=500.,temperature_c=70.,
            assembly={'family':'bare'},methods=[dict(id='T-NKE-LIFE',params={'series':series},conditions_confirmed=True)]))
        r=make_report(x);v=r['results'][0]
        assert v['status']=='conditional',v
        # At d=100, n=500, 10^6/(n sqrt(d)) = 200 exactly.
        assert v['value']==pytest.approx(200*a-100*beta),series
        assert v['unit']=='h'
        assert verify_report(r)==r

def test_nke_original_temperature_rule_and_calendar_doses():
    from tribolab.multicalc import BEARINGS,GREASES,MultiInput
    import pytest
    b={**BEARINGS[0],'serviceable':True,'construction':'open'}
    g={**GREASES[0],'base_oil':'Минеральное'}
    params={'series':'spherical:222','initial_fraction':.5,'environment_factor':1.,
            'reading_ref':'NKE fifth edition pp.152–153; synthetic arithmetic QA'}
    methods=[dict(id='T-NKE-INITIAL',params=params,conditions_confirmed=True)]
    for T,expected,factor in [(70,1650,1.),(85,825,.5),(100,412.5,.25),(115,206.25,.125)]:
        x=MultiInput.model_validate(dict(bearing=b,grease=g,rpm=500.,temperature_c=T,
                                        assembly={'family':'bare'},methods=methods))
        r=make_report(x);v=r['results'][0]
        assert v['status']=='conditional' and v['value']==pytest.approx(expected)
        assert v['trace'][-1]['F_T']==factor
        assert verify_report(r)==r
    x=MultiInput.model_validate(dict(bearing=b,grease=g,rpm=500.,temperature_c=70.,
        assembly={'family':'bare'},methods=[dict(id='Q-NKE-'+code,params={'displacement':'outlet','displacement_ref':'Synthetic QA only'},conditions_confirmed=True) for code in ('W','M','Y')]))
    r=make_report(x)
    assert [v['value'] for v in r['results']]==pytest.approx([16.56,24.84,33.12])
    assert all(v['unit']=='g' and v['status']=='conditional' for v in r['results'])
    assert not r['comparisons'] # three different calendar operations/bases
    assert verify_report(r)==r
    # Positive resource and temperature-domain checks are retained.
    for T,n,series in [(85,500,'spherical:222'),(70,100000,'spherical:222'),(70,500,'ball:63')]:
        x=MultiInput.model_validate(dict(bearing=b,grease=g,rpm=n,temperature_c=T,assembly={'family':'bare'},
          methods=[dict(id='T-NKE-LIFE',params={'series':series},conditions_confirmed=True)]))
        v=make_report(x)['results'][0]
        assert v['value'] is None and v['status']!='conditional',v

def test_nke_source_replacement_does_not_promote_review():
    from tribolab.multicalc import METHODS
    for mid in ('T-NKE-LIFE','T-NKE-INITIAL','Q-NKE-W','Q-NKE-M','Q-NKE-Y'):
        e=SOURCE_EVIDENCE[mid]
        assert e['url'].startswith('https://www.fersa.com/')
        assert e['level']=='text_only'
        assert METHODS[mid]['review']=='methodology_draft'
        assert 'визуальная' in e['remaining']
        # Current reports use the actual Fersa locator; old revision still
        # uses the old recorded locator, fields and notes.
        from tribolab.assembly import ASSEMBLY_V4_REV
        from tribolab.multicalc import MultiInput
        x,_=fixture(mid)
        r=make_report(x)
        assert r['results'][0]['source_url']==e['url']
        assert verify_report(r)==r
        old=x.model_dump(mode='json')
        if mid.startswith('Q-'):
            old['methods'][0]['params']={}
        old=make_report(MultiInput.model_validate(old),ASSEMBLY_V4_REV)
        assert old['results'][0]['source_url']!=e['url'] and verify_report(old)==old
