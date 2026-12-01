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
