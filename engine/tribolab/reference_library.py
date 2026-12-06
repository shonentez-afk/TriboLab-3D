"""Read-only combined reference layer; existing nominal catalogue and backups unchanged."""
from copy import deepcopy
from .reference_library_data import DATA
from .oem_catalog import housing_references
from .reference_capacity_oem import capacity_oem_rows

def reference_library():
    result=deepcopy(DATA)
    # Supplemental exact-product evidence, not a change to the nominal catalogue.
    result['records'].append(dict(id='oem:SKF:22216 EK',kind='bearing',manufacturer='SKF',designation='22216 EK',family='spherical',width_kind='B',construction='open',metal_cage=True,dimensions_mm=dict(bore_mm=80,outer_mm=140,width_mm=33),mass_kg=2.05,dynamic_kn=243,static_kn=270,reference_rpm=4300,mechanical_limit_rpm=6000,source_level='manufacturer_web_text',source_url='https://www.skf.com/ng/products/rolling-bearings/roller-bearings/spherical-roller-bearings/productid-22216%20EK',source_locator='SKF 22216 EK product page: Dimensions, Properties, Product net weight',checked='2026-12-06',note='Подшипник отдельно: d=80 мм, конус 1:12, металлический сепаратор, без уплотнений, масса 2,05 кг. Не масса узла или втулки. Формула SKF по номинальному d даёт приближённую, не измеренную ёмкость.'))
    result['records'].extend(capacity_oem_rows())
    for r in housing_references():
        qs=[]
        if r['fill']:
            for p in (20,40):
                qs.append(dict(value=r['fill'][f'housing_fraction_{p}'],unit='g',operation='initial',scope='assembly',housing_fill_percent=p))
        result['records'].append(dict(id='existing:'+r['manufacturer']+':'+r['designation'],kind='housing',
            manufacturer=r['manufacturer'],designation=r['designation'],family=r['family'],dimensions_mm=r['dimensions_mm'],
            source_url=r['source_url'],source_locator=r['source_locator'],source_level=r['review'],
            checked=r['checked'],quantities=qs,note=r['applicability']))
    result['counts']={level:sum(r['source_level']==level for r in result['records']) for level in sorted({r['source_level'] for r in result['records']})}
    return result
