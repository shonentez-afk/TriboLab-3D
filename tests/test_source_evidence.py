"""Supplementary review is not an implicit change of any calculation revision."""
from tribolab.multicalc import METHODS,LEGACY_METHODS,DEV2_METHODS,make_report,verify_report
from tribolab.source_evidence import SOURCE_EVIDENCE
from test_method_evidence import fixture
def test_evidence_locators_and_blocks():
    assert len(SOURCE_EVIDENCE)==19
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
