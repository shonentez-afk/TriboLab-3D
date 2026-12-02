import hashlib
from tribolab.protocol import canonical, MAX_LINE
from tribolab.oem_kits import node_kits
from tribolab.multicalc import Bearing
from tribolab.assembly import Assembly
from tribolab.engineering_store import EngineeringStore,SaveCatalog

def test_exact_rows_and_unconfirmed_installation():
    rows=node_kits()
    assert len(rows)==len({r['id'] for r in rows})==11
    assert len({(r['manufacturer'],r['housing'],r['bearing']['designation'],r['shaft_mm'],r['adapter']) for r in rows})==11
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
    assert len(store.export_catalog()['items'])==11
    assert store.catalog()['node_kits']==rows
    rows[0]['draft']['reference']='changed'
    assert store.catalog()['node_kits'][0]['draft']['reference']!='changed'

def test_snl520_mounting_rows_are_not_interchangeable():
    rows=node_kits()
    direct,adapter=rows[3:5]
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

def test_multibrand_exact_dimensions_and_existing_rows():
    rows=node_kits()
    # Protect the complete old catalogue drafts, including their provenance.
    assert hashlib.sha256(canonical(rows[:5])).hexdigest()=="5d4d5e507514e62169962819348d41c8e42ce8e8f8da991eea57a535bd1a0a27"
    r=rows[5]
    assert (r["id"],r["shaft_mm"],r["adapter"],r["locating_ring"])==("skf-518-22218ek-h318",80,"H 318","FRB 12.5/160")
    assert (r["bearing"]["bore_mm"],r["bearing"]["outer_mm"],r["bearing"]["width_mm"])==(90,160,40)
    assert r["dimensions_mm"]["H"]==194
    assert "2015" in r["edition"]
    expected=[
        ("NTN","UCP205D1","P205D1","pillow","UC205D1",34.1),
        ("NTN","UCFL205D1","FL205D1","flange2","UC205D1",34.1),
        ("SNR","UCF205","F205","flange4","UC205G2",34),
        ("SNR","UCFL205","FL205","flange2","UC205G2",34),
    ]
    assert [(r["manufacturer"],r["designation"],r["housing"],r["family"],r["bearing"]["designation"],r["bearing"]["width_mm"]) for r in rows[6:10]]==expected
    for r in rows[6:10]:
        assert r["shaft_mm"]==r["bearing"]["bore_mm"]==25
        assert r["bearing"]["outer_mm"]==52
        assert r["dimensions_mm"]["B"]==r["bearing"]["width_mm"]
        assert r["bearing"]["construction"]=="sealed"
        assert r["manufacturer"]+" "+r["designation"] in r["draft"]["reference"]
        assert "| SKF " not in r["draft"]["reference"]
        assert r["adapter"] is None and r["locating_ring"] is None
        assert "C наружного кольца 17 мм" in r["bearing"]["reference"]
    assert not any(r["manufacturer"]=="NTN" and r["designation"]=="UCF205D1" for r in rows)
    assert sum(r["manufacturer"]=="FAG" for r in rows)==1

def test_multibrand_catalog_protocol(tmp_path):
    from tribolab.desktop import DesktopService
    svc=DesktopService(tmp_path)
    data=svc.dispatch("catalog.list",{})
    assert len(data["node_kits"])==11
    assert len(data["bearing_sizes"]["items"])==656
    assert len(canonical(data))<MAX_LINE
    assert svc.dispatch("catalog.export",{})["items"]==[]

def test_exact_fag_variant_and_unchanged_previous_kits():
    rows=node_kits()
    assert hashlib.sha256(canonical(rows[:10])).hexdigest()=="694a7acda6eaa7200f03c974f0730bc86353330164459cadc04d8b92035e0c5d"
    row=rows[10]
    assert (row["manufacturer"],row["housing"],row["bearing"]["designation"])==("FAG","SNV160-F-L","22218-E1-K")
    assert (row["shaft_mm"],row["bearing"]["bore_mm"],row["bearing"]["outer_mm"],row["bearing"]["width_mm"])==(80,90,160,40)
    assert row["adapter"]=="H318" and row["seals"]==["TSV518"]
    assert (row["locating_ring"],row["ring_count"],row["end_cover"])==("FRM160/12.5",2,"DKV160")
    assert (row["dimensions_mm"]["a"],row["dimensions_mm"]["g"],row["dimensions_mm"]["h1"])==(345,145,201)
    assert "alternative accessory" in row["seal_note"]
    assert row["source_level"]=="text_reviewed"  # not every exact-source page was visually available
    assert row["draft"]["origin"]=="unknown"
    assert row["draft"]["bearing_ref"] is None and not row["draft"]["ports"]
    # housing_volume is a derived property, not a serialized key. Verify
    # every independent cavity and the derived property.
    assert all(row["draft"][k] is None for k in ("bearing_volume","housing_left_volume","housing_right_volume","seal_left_volume","seal_right_volume"))
    assert Assembly.model_validate(row["draft"]).housing_volume is None
    assert row["draft"]["end_cover"]=="unknown" and row["draft"]["seal"]=="unknown"
    assert not any(r["housing"]=="SES518-615-L" for r in rows)
