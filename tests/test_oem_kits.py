from tribolab.oem_kits import node_kits
from tribolab.multicalc import Bearing
from tribolab.assembly import Assembly
from tribolab.engineering_store import EngineeringStore,SaveCatalog

def test_exact_rows_and_unconfirmed_installation():
    rows=node_kits()
    assert len(rows)==len({r['id'] for r in rows})==5
    assert len({(r['manufacturer'],r['housing'],r['bearing']['designation'],r['shaft_mm'],r['adapter']) for r in rows})==5
    assert [(r['bearing']['designation'],r['shaft_mm'],r['bearing']['bore_mm'],r['bearing']['width_mm']) for r in rows[:3]]==[
        ('UC 205',25,25,34),('22228 CCK/W33',125,140,68),('23228 CCK/W33',125,140,88)]
    assert [(r['adapter'],r['locating_ring'],r['ring_count']) for r in rows[1:3]]==[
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
    assert len(store.export_catalog()['items'])==5
    assert store.catalog()['node_kits']==rows
    rows[0]['draft']['reference']='changed'
    assert store.catalog()['node_kits'][0]['draft']['reference']!='changed'

def test_snl520_mounting_rows_are_not_interchangeable():
    rows=node_kits()
    direct,adapter=rows[3:]
    assert direct["id"]=="skf-520-22220e"
    assert adapter["id"]=="skf-520-22220ek-h320"
    assert direct["housing"]==adapter["housing"]=="SNL 520-617"
    assert direct["dimensions_mm"]==adapter["dimensions_mm"]==dict(Da=180,L=380,J=320,H1=112,H=218,A1=110,A=160,H2=40)
    assert (direct["shaft_mm"],adapter["shaft_mm"])==(100,90)
    assert [r["bearing"]["designation"] for r in (direct,adapter)]==["22220 E","22220 EK"]
    assert all((r["bearing"]["bore_mm"],r["bearing"]["outer_mm"],r["bearing"]["width_mm"])==(100,180,46) for r in (direct,adapter))
    assert direct["adapter"] is None and adapter["adapter"]=="H 320"
    assert direct["seals"]==["TSN 220 L","TSN 220 A","TSN 220 S","TSN 220 ND"]
    assert adapter["seals"]==["TSN 520 L","TSN 520 A","TSN 520 C","TSN 520 S","TSN 520 ND"]
    for row in (direct,adapter):
        assert (row["locating_ring"],row["ring_count"])==("FRB 12/180",2)
        assert row["source_level"]=="text_reviewed"
        assert "фиксирующей опоре" in row["seal_note"]
        assert row["draft"]["origin"]=="unknown"
        assert row["draft"]["bearing_ref"] is None
        assert row["draft"]["ports"]=={}
        assert "свободный объём неизвестен" in row["geometry_note"]
    assert direct["draft"]["reference"]!=adapter["draft"]["reference"]
    assert "TSN 520" not in direct["draft"]["reference"]
    assert "TSN 220" not in adapter["draft"]["reference"]
    assert sum(r["housing"]=="SNL 528" for r in rows)==2
