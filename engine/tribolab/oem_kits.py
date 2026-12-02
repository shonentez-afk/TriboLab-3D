"""Exact, source-scoped assembly rows. No inferred fit or operating route.

Catalogue compatibility applies only to the recorded manufacturer's row and
edition. Selecting it creates an unconfirmed installation draft. It is not a
CAD asset, a source of free volumes, a lubricant approval, or a new method.
"""
from copy import deepcopy
from .multicalc import Bearing
from .assembly import Assembly

UC='https://www.skf.com/binaries/pub12/Images/0901d19680bd1e86-17273_2-EN---SKF-insert-bearing-units-UC-range_Asia_tcm_12-568178.pdf'
SNL='https://www.tpsbearing.com/catalog/ebook-new/SKF-bearing-housings/files/basic-html/page100.html'
SNL_DIM='https://www.mana-omerzu.si/datoteke/katalogKategorija/SKF_housings_catalogue.pdf#page=101'
INDEX='https://cdn.skfmediahub.skf.com/api/public/0901d196803969af/pdf_preview_medium/13186_1_EN_SKF_bearing_housings_and_roller_bearing_units_pdf_preview_medium.pdf'
SRB='https://www.skf.com/group/products/rolling-bearings/roller-bearings/spherical-roller-bearings/productid-'
COMBO='https://www.skf.com/group/products/mounted-bearings/bearing-housings/split-pillow-block-housings-snl-2-3-5-6-series/productid-SNL%20528%20%2B%2022228%20CCK%2FW33%20%2B%20H%203128?Information=true'

def uc():
    # The SKF UC range edition is not the generic UCP205 mesh. B is 34.0
    # (not 34.1 from another brand or an illustrative CAD envelope).
    ref=f'SKF 17273/2 EN, pp.4–6, 8–9; {UC}'
    bearing=Bearing(designation='UC 205',family='ball',bore_mm=25,outer_mm=52,width_mm=34,
                    construction='sealed',metal_cage=False,reference=ref)
    return dict(id='skf-ucp205-17273-2-v1',manufacturer='SKF',designation='UCP 205',
                housing='P 205',family='pillow',bearing=bearing.model_dump(mode='json'),
                shaft_mm=25,seat='Цилиндрическая; крепление установочными винтами',
                adapter=None,locating_ring=None,ring_count=None,
                seals=['Встроенные уплотнения UC и защитные кольца'],end_cover=None,
                dimensions_mm=dict(L=139.7,H=70.64,H1=36.5,H2=15.88,A=38.1,A1=21.27,J=105,N=18,N1=13,B=34),
                source_level='page_reviewed',edition='SKF 17273/2 EN, UC range',
                sources=[dict(url=UC,locator='pp.4–6, 8–9; pages 6, 8, 9 visually reviewed')],
                seal_note='Встроенное уплотнение подшипника; фактическое состояние и смазку уточнить.',
                geometry_note='Справочный UCP205 из handoff не аттестован как SKF этого исполнения.',
                checked='2026-12-02')

def snl(designation,width,adapter,ring):
    code=designation.replace(' ','%20').replace('/','%2F')
    sources=[dict(url=SNL,locator='SKF 13186/1 EN, p.96, shaft 125 mm; row and footnotes (HTML transcription)'),
             dict(url=SNL_DIM,locator='SKF 13186/1 EN, p.97, shaft 125 mm; housing dimensions (indexed text)'),
             dict(url=INDEX+'#page=768',locator='bearing index p.764 (indexed OEM text; 23228 row)'),
             dict(url=SRB+code+'?failover=true',locator='Exact bearing dimensions / properties')]
    if designation.startswith('22228'):
        sources.append(dict(url=COMBO,locator='Exact combination page; indexed OEM dimensions/components'))
    ref=f'SKF {designation}, d/D/B=140/250/{width} mm; {SRB+code}'
    bearing=Bearing(designation=designation,family='spherical',bore_mm=140,outer_mm=250,width_mm=width,construction='open',reference=ref)
    return dict(id='skf-snl528-'+designation[:5]+'-k-13186-1-v1',manufacturer='SKF',
                designation=f'SNL 528 + {designation} + {adapter}',housing='SNL 528',family='split',
                bearing=bearing.model_dump(mode='json'),shaft_mm=125,seat='Коническое отверстие 1:12; закрепительная втулка',
                adapter=adapter,locating_ring=ring,ring_count=2,
                seals=['TSN 528 L','TSN 528 A','TSN 528 C','TSN 528 S','TSN 528 ND'],end_cover='ASNH 528',
                dimensions_mm=dict(L=500,H=302,H1=150,H2=50,A=205,A1=150,Ca=98,Da=250,J=420,N=42,N1=35),
                source_level='text_reviewed',edition='SKF 13186/1 EN, p.96–97 (historical row, not current assortment approval)',
                sources=sources,
                seal_note='Список вариантов для корпуса/вала в этой таблице; конкретное уплотнение не выбрано. Кольца только для фиксирующей опоры.',
                geometry_note='В handoff нет внутренней геометрии SNL/SNV; только условная G1.',
                checked='2026-12-02')

def snl520(adapter_mounted):
    # Distinct rows in SKF 13186/1 EN (2015), pp.94 and 134.
    # The common housing shell does not make the shaft/seal variants interchangeable.
    h='SNL 520-617'
    designation='22220 EK' if adapter_mounted else '22220 E'
    shaft=90 if adapter_mounted else 100
    adapter='H 320' if adapter_mounted else None
    page=98 if adapter_mounted else 138
    url=INDEX+f'#page={page}'
    source_dim='https://cdn.skfmediahub.skf.com/api/public/0901d196801106cc/pdf_preview_medium/0901d196801106cc_pdf_preview_medium.pdf#page=76'
    source_bearing='https://cdn.skfmediahub.skf.com/api/public/0901d196808a4ad1/pdf_preview_medium/0901d196808a4ad1_pdf_preview_medium.pdf#page=25'
    b=Bearing(designation=designation,family='spherical',bore_mm=100,outer_mm=180,width_mm=46,
              construction='open',reference=f'SKF {designation}; 100/180/46 mm; {source_bearing}')
    prefix='TSN 520' if adapter_mounted else 'TSN 220'
    alternatives=['L','A','C','S','ND'] if adapter_mounted else ['L','A','S','ND']
    return dict(id='skf-520-22220ek-h320' if adapter_mounted else 'skf-520-22220e',
                manufacturer='SKF',designation=h+' + '+designation+(' + '+adapter if adapter else ''),
                housing=h,family='split',bearing=b.model_dump(mode='json'),shaft_mm=shaft,
                seat='Коническое отверстие 1:12; закрепительная втулка' if adapter_mounted else 'Цилиндрическое отверстие; прямая посадка',
                adapter=adapter,locating_ring='FRB 12/180',ring_count=2,
                seals=[prefix+' '+x for x in alternatives],end_cover='ASNH 520-617',
                dimensions_mm=dict(Da=180,L=380,J=320,H1=112,H=218,A1=110,A=160,H2=40),
                source_level='text_reviewed',edition='SKF 13186/1 EN (2015), p.'+str(page-4)+'; historical row',
                sources=[dict(url=url,locator=f'Printed p.{page-4}, PDF p.{page}; shaft {shaft} mm; exact row, alternatives and ring footnote (indexed OEM text)'),
                         dict(url=source_dim,locator='SKF 6112/1 EN, PDF p.76; same housing external dimensions, not shaft/seal equivalence'),
                         dict(url=source_bearing,locator='SKF spherical roller bearings, PDF p.25: both basic designations and boundary dimensions')],
                seal_note='Варианты для конкретной посадки; фактическое уплотнение и крышка не выбраны. Два кольца только при фиксирующей опоре.',
                geometry_note='В архиве отсутствует точная CAD-геометрия SNL 520-617 и 22220 E/EK. Только условная G1; свободный объём неизвестен.',
                checked='2026-12-02')

def make_assembly(row):
    # Text snapshot in the existing immutable report/assembly reference
    # contract. Preserve complete row provenance without changing old hashes.
    b=row['bearing']
    adapter=row['adapter'] or 'не предусмотрена'
    rings=(str(row['ring_count'])+' × '+row['locating_ring']) if row['locating_ring'] else 'не предусмотрены'
    seals=' / '.join(row['seals'])
    dims=', '.join(f'{k}={v}' for k,v in row['dimensions_mm'].items())
    url=row['sources'][0]['url']
    reference=(f"OEM:{row['id']} | SKF {row['designation']} | вал {row['shaft_mm']} мм; отверстие {b['bore_mm']:g} мм; "
               f"{row['seat']}; втулка {adapter}; кольца {rings}; уплотнения (каталожные варианты): {seals}; опция крышки {row['end_cover'] or 'не предусмотрена'}; "
               f"габариты мм: {dims}; {row['edition']}; {url}. Каталожная строка, не подтверждение фактического монтажа.")
    return Assembly(family=row['family'],designation=row['housing'],origin='unknown',reference=reference).model_dump(mode='json')

def node_kits():
    rows=[uc(),snl('22228 CCK/W33',68,'H 3128','FRB 15/250'),snl('23228 CCK/W33',88,'H 2328','FRB 5/250'),snl520(False),snl520(True)]
    for r in rows:r['draft']=make_assembly(r)
    return deepcopy(rows)
