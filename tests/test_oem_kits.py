from tribolab.oem_kits import node_kits
from tribolab.multicalc import Bearing
from tribolab.assembly import Assembly
from tribolab.engineering_store import EngineeringStore,SaveCatalog

def test_exact_rows_and_unconfirmed_installation():
    rows=node_kits()
    assert len(rows)==len({r['id'] for r in rows})==3
    assert [(r['bearing']['designation'],r['shaft_mm'],r['bearing']['bore_mm'],r['bearing']['width_mm']) for r in rows]==[
        ('UC 205',25,25,34),('22228 CCK/W33',125,140,68),('23228 CCK/W33',125,140,88)]
    assert [(r['adapter'],r['locating_ring'],r['ring_count']) for r in rows[1:]]==[
        ('H 3128','FRB 15/250',2),('H 2328','FRB 5/250',2)]
    for r in rows:
        b=Bearing.model_validate(r['bearing']);a=Assembly.model_validate(r['draft'])
        assert a.designation==r['housing'] and a.bearing_ref is None
        assert a.reference.startswith('OEM:'+r['id']+' |') and len(a.reference)<=1000
        assert not a.ports and a.preferred_route=='unknown'
        assert a.bearing_volume is None and a.housing_volume is None
        assert b.side is None and b.ring is None and b.serviceable is None
        assert a.seal=='unknown' and a.end_cover=='unknown' and a.origin=='unknown'

def test_catalogue_provenance_is_part_of_existing_saved_revision(tmp_path):
    store=EngineeringStore(tmp_path/'engineering.sqlite3')
    rows=store.catalog()['node_kits']
    before=store.export_catalog()
    assert not before['items']
    for row in rows:
        saved=store.save_catalog(SaveCatalog(kind='assembly',data=row['draft']))
        assert saved['data']==row['draft']
        assert row['id'] in saved['data']['reference']
    assert len(store.export_catalog()['items'])==3
    assert store.catalog()['node_kits']==rows
    rows[0]['draft']['reference']='changed'
    assert store.catalog()['node_kits'][0]['draft']['reference']!='changed'
