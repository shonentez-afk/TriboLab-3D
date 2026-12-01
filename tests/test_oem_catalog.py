from tribolab.oem_catalog import housing_references
from tribolab.assembly import Assembly
from tribolab.engineering_store import EngineeringStore,SaveCatalog
from tribolab.desktop import DesktopService

def test_exact_oem_reference_values_not_inferred():
    rows=housing_references()
    assert [r['designation'] for r in rows]==['SNL 512-610 VU','SNL 513-611','SNL 511-609','SNL 532']
    assert [(r['dimensions_mm']['seat_diameter'],r['dimensions_mm']['seat_width']) for r in rows]==[(110,48),(120,51),(100,44),(290,114)]
    assert [(r['fill']['housing_fraction_20'],r['fill']['housing_fraction_40']) for r in rows]==[(80,135),(100,160),(55,90),(1300,2000)]
    assert [(r['historical']['housing_fraction_20'],r['historical']['housing_fraction_40']) for r in rows]==[(90,150),(110,180),(60,100),(1300,2000)]
    assert rows[0]['catalog_escape_hole']['actual_state']=='unknown'
    assert all(r['catalog_escape_hole'] is None for r in rows[1:])
    assert [(r['dimensions_mm']['overall_length'],r['dimensions_mm']['overall_width'],r['dimensions_mm']['overall_height']) for r in rows[2:]]==[(255,95,127),(550,235,344)]
    assert len({r['designation'] for r in rows})==len(rows)
    for r in rows:
        a=Assembly.model_validate(r['draft'])
        assert a.origin=='unknown' and a.bearing_ref is None and a.ports=={}
        assert a.bearing_volume is None and a.housing_volume is None and a.seal=='unknown'
        assert a.preferred_route=='unknown' and not r['historical']['equivalent_current_variant_confirmed']
        assert r['fill']['operation']=='initial_assembly_fill'
    rows[0]['fill']['housing_fraction_20']=999
    assert housing_references()[0]['fill']['housing_fraction_20']==80

def test_reference_inventory_is_read_only_and_not_backup(tmp_path):
    svc=DesktopService(tmp_path)
    catalog=svc.dispatch('catalog.list',{})
    assert catalog['oem_housings']==housing_references()
    assert catalog['revisions']==[]
    assert svc.dispatch('catalog.export',{})['items']==[]
    # Only an explicitly saved draft becomes a user revision.
    data=Assembly.model_validate(catalog['oem_housings'][0]['draft']).model_dump(mode='json')
    svc.dispatch('catalog.save',dict(kind='assembly',data=data))
    out=svc.dispatch('catalog.export',{})
    assert len(out['items'])==1 and out['items'][0]['data']['bearing_ref'] is None
    assert out['items'][0]['data']['ports']=={}
