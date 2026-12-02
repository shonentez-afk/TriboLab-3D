"""Small, explicitly scoped OEM reference snapshots; NOT a calculation catalogue.

Only individual published product facts are recorded, not OEM drawings or
full tables. Historic family-level facts are separate and must never be
silently transferred to a current exact variant. No inferred geometry,
bearing fit approval, route state, grease volume or approved maintenance norm.
"""
from copy import deepcopy

OLD='https://cdn.skfmediahub.skf.com/api/public/0901d196801106cc/pdf_preview_medium/0901d196801106cc_pdf_preview_medium.pdf#page=28'
NEW_CONTEXT='https://cdn.skfmediahub.skf.com/api/public/0901d196803969af/pdf_preview_medium/0901d196803969af_pdf_preview_medium.pdf#page=82'

def record(designation,url,seat_d,seat_w,center,L,W,H,J,foot_h,fill20,fill40,old_name,old20,old40,escape):
    return dict(manufacturer='SKF',designation=designation,family='split',
                checked='2026-12-01',source_url=url,source_locator='Product page, Dimensions / Mounting information',
                review='manufacturer_web_text',
                dimensions_mm=dict(seat_diameter=seat_d,seat_width=seat_w,center_height=center,
                                   overall_length=L,overall_width=W,overall_height=H,bolt_centres=J,foot_height=foot_h),
                relube_thread='1/8-27 NPSF',included_fitting='AH 1/8-27 PTF',
                catalog_escape_hole=escape,
                fill=dict(operation='initial_assembly_fill',unit='g',housing_fraction_20=fill20,housing_fraction_40=fill40),
                historical=dict(designation=old_name,source_url=OLD,edition='SKF SNL plummer block housings 6112/1 EN',
                                locator='p.28, table 1; visually reviewed',unit='g',housing_fraction_20=old20,housing_fraction_40=old40,
                                equivalent_current_variant_confirmed=False),
                context=dict(source_url=NEW_CONTEXT,edition='SKF PUB BU/P1 13186/1 EN, February 2015',locator='p.78, table 11 and text',
                             review='manufacturer_pdf_indexed_text; image unavailable',
                             density_g_cm3=.95,description='Контекст рекомендаций SNL/SE: открытый подшипник, стандартные уплотнения; лабиринтные и taconite не включены, закрытые подшипники требуют корректировки. Не подтверждение применимости к точной установленной сборке.'),
                applicability='Только справочные данные указанного корпуса. 20%/40% относятся к свободному пространству корпуса, а массы — к первоначальной заправке узла, не к дозе пополнения. Подтвердить подшипник, уплотнения, монтаж, смазку и действующий путь. Отверстие не означает установленную тавотницу или свободный отвод. Не вычислять свободный объём из массы или внешних размеров.',
                draft=dict(family='split',designation=designation,origin='unknown',
                           reference=url+' — каталожные данные корпуса; реальная сборка, каналы, уплотнения и объёмы требуют подтверждения.'))

RECORDS=(
    record('SNL 512-610 VU','https://www.skf.com/group/products/mounted-bearings/bearing-housings/split-pillow-block-housings-snl-2-3-5-6-series/productid-SNL%20512-610%20VU?failover=true',
           110,48,70,255,105,134,210,30,80,135,'SNL 512-610',90,150,
           dict(thread='1/8-27 NPSF',J_V_mm=37,H_V_mm=24,actual_state='unknown')),
    record('SNL 513-611','https://www.skf.com/ee/products/mounted-bearings/bearing-housings/split-pillow-block-housings-snl-2-3-5-6-series/productid-SNL%20513-611',
           120,51,80,275,110,149,230,30,100,160,'SNL 513-611',110,180,None),
    record('SNL 511-609','https://www.skf.com/id/products/mounted-bearings/bearing-housings/split-pillow-block-housings-snl-2-3-5-6-series/productid-SNL%20511-609',
           100,44,70,255,95,127,210,28,55,90,'SNL 511-609',60,100,None),
    record('SNL 532','https://www.skf.com/ke/products/mounted-bearings/bearing-housings/split-pillow-block-housings-snl-2-3-5-6-series/productid-SNL%20532',
           290,114,170,550,235,344,470,60,1300,2000,'SNL 532',1300,2000,None),
)

def ses518_reference():
    # No SKF-shaped fill values or guessed port geometry. Exact isolated
    # dimensions from the two facing manufacturer table pages.
    url='https://www.schaeffler.com/remotemedien/media/_shared_media/08_media_library/01_publications/schaeffler_2/tpi/downloads_8/tpi_247_de_en.pdf#page=40'
    return dict(manufacturer='FAG',designation='SES518-615-L',family='split',
                checked='2026-12-02',source_url=url,source_locator='Schaeffler TPI 247 pp.40-41, both visually reviewed',
                review='manufacturer_pdf_page_reviewed',
                dimensions_mm=dict(seat_diameter=160,seat_width=65,center_height=100,
                                   overall_length=345,overall_width=140,overall_height=194,
                                   bolt_centres=290,base_width=100,foot_height=35,slot_width=22,slot_length=28),
                relube_thread=None,included_fitting=None,catalog_escape_hole=None,fill=None,historical=None,context=None,
                applicability='Exact housing dimensions only. No full installed assembly, fill quantity, route or volume is approved. Do not substitute SNV160-F-L or SNL 518-615 merely by seat diameter.',
                draft=dict(family='split',designation='SES518-615-L',origin='unknown',reference=url+' ; exact housing dimensions only, installation unconfirmed.'))

def housing_references():
    return deepcopy([*RECORDS,ses518_reference()])
