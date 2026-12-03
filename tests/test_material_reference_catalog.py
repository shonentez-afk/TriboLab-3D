from tribolab.material_reference_catalog import additional_greases
from tribolab.multicalc import GREASES,Grease
from tribolab.engineering_store import EngineeringStore
from tribolab.protocol import canonical,MAX_LINE

def test_independent_public_material_records():
    rows=additional_greases()
    assert len(rows)==12 and len({r['name'] for r in rows})==12
    assert all(r['density'] is None and r['penetration'] is None for r in rows)
    assert all('https://' in r['reference'] and '2026-12-03' in r['reference'] for r in rows)
    for r in rows:Grease.model_validate(r)
    by_name={r['name'].split(' — ')[0]:r for r in rows}
    assert by_name['SKF LGHB 2']['nu100']==27.5
    assert by_name['SKF LGEV 2']['nu100']==47
    assert by_name['SKF LGWM 2']['base_oil']=='Минеральное/синтетическое PAO'
    assert by_name['SKF LGWM 2']['penetration_min']==280
    assert by_name['Mobilux EP 2']['nu40']==160
    assert by_name['Mobil Polyrex EM']['t_max'] is None
    assert by_name['Mobil Polyrex EM 103']['nlgi']=='3'
    assert by_name['Mobilith SHC 220']['base_oil']=='Синтетическое'
    assert by_name['Mobilith SHC 220']['t_min']==-40
    assert all(r['penetration_min'] is None and r['penetration_max'] is None for r in rows if not r['name'].startswith('SKF '))

def test_material_catalog_does_not_change_frozen_rows_or_user_schema(tmp_path):
    store=EngineeringStore(tmp_path/'catalog.sqlite')
    lib=store.catalog()
    assert len(GREASES)==6
    assert lib['grease'][:6]==GREASES
    assert lib['grease'][6:18]==additional_greases()
    from tribolab.shell_gadus_catalog import shell_gadus_greases,shell_gadus_metadata
    assert lib['grease'][18:]==shell_gadus_greases()
    assert lib['shell_gadus_meta']==shell_gadus_metadata()
    assert len(canonical(lib))<MAX_LINE
    assert store.export_catalog()=={'schema_version':1,'items':[]}
