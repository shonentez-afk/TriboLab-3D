from tribolab.shell_gadus_catalog import shell_gadus_greases,shell_gadus_metadata
from tribolab.multicalc import Grease

def test_gadus_coverage_and_no_invented_values():
    rows=shell_gadus_greases()
    meta=shell_gadus_metadata()
    assert len(rows)==45==len(meta)
    assert len({r['name'] for r in rows})==len(rows)
    by_name={r['name']:r for r in rows}
    for r in rows:
        Grease.model_validate(r)
        m=meta[r['name']]
        assert m['sources'] and m['evidence_note'] and r['reference']
        assert m['category']=='bearing'
        assert m['level']!='secondary_name'
        assert r['penetration'] is None
        if m['level'] in ('name_only','secondary_name'):
            assert r['density'] is None and r['nu40'] is None and r['nu100'] is None
        if r['density'] is not None:assert m['density_temperature_c']==15
        if m['declared_nlgi'] in ('1.5','2.5','0/00','00/000'):assert r['nlgi'] is None
    for series,grades in [('S2 V220',('00','0','1','2','3')),('S2 V100',('1','2','3')),('S2 V220AC',('0','1','1.5','2','3')),('S2 V220AD',('1','2')),('S3 V220C',('1','2'))]:
        for g in grades:assert 'Shell Gadus '+series+' '+g in by_name
    q=by_name['Shell Gadus S2 V220 2']
    assert (q['density'],q['nu40'],q['nu100'],q['t_max'])==(1,220,19,100)
    assert by_name['Shell Gadus S2 V220 00']['penetration_min']==400
    assert by_name['Shell Gadus S2 V220AC 2']['penetration_min'] is None
    assert by_name['Shell Gadus S3 V220C 2']['density']==1
    assert by_name['Shell Gadus S5 V100 2']['density']==.9
    for name in ('S4 OG Multi-Season','S3 Wirerope T','S3 High Speed Coupling Grease','Fifth Wheel Grease','S2 A320 2','S5 V142W 00','Rail S3 EU','Rail S4 WFB 000'):
        assert 'Shell Gadus '+name not in by_name
    assert meta['Shell Gadus S5 V460KP 1.5']['level']=='manufacturer_family'
    assert by_name['Shell Gadus S5 V42P 2.5']['nlgi'] is None
    assert by_name['Shell Gadus S5 V460C 00']['t_max']==80
    assert by_name['Shell Gadus S5 U150X 1.5']['base_oil']=='PFPE (перфторполиэфир)'
    assert by_name['Shell Gadus Rail S2 Traction Motor Bearing Grease']['nlgi']=='3'
    assert 'Shell Gadus S3 V460DM 2' in by_name
