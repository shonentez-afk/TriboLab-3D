"""Supplemental exact SKF product evidence for mass-based cavity estimates.

Not a nominal-size table or a set of OEM free-volume measurements.
Manufacturer product pages verified 2026-12-06. For three taper-bore
designations, the SKF India metric product page supplies net mass and
geometry; the same designation's SKF US specification printout (hosted by
Motion) confirms sheet-metal cage, CN clearance, and no seals.
"""
from copy import deepcopy

_ROWS=(
    ("22208 E", "spherical", 40, 80, 23, 0.521, 98.5, 91.5, 8000, 11000, "https://www.skf.com/group/products/rolling-bearings/roller-bearings/spherical-roller-bearings/productid-22208%20E?Information=true", None),
    ("22208 EK", "spherical", 40, 80, 23, 0.509, 98.5, 91.5, 8000, 11000, "https://www.emarketplace.in.skf.com/spherical-roller-bearing/22208-ek", "https://storage.googleapis.com/motion-industries/Live/Assets/Spherical%20Roller%20Bearings/Documents/SKF_22208_EK_Specification_Sheet.pdf#page=2"),
    ("22210 EK", "spherical", 50, 90, 23, 0.603, 107, 108, 7000, 9500, "https://www.skf.com/group/products/rolling-bearings/roller-bearings/spherical-roller-bearings/productid-22210%20EK?failover=true", None),
    ("22212 E", "spherical", 60, 110, 28, 1.14, 159, 166, 5600, 7500, "https://www.skf.com/my/products/rolling-bearings/roller-bearings/spherical-roller-bearings/productid-22212%20E", None),
    ("22212 EK", "spherical", 60, 110, 28, 1.12, 159, 166, 5600, 7500, "https://www.skf.com/group/products/rolling-bearings/roller-bearings/spherical-roller-bearings/productid-22212%20EK?failover=true", None),
    ("22215 EK", "spherical", 75, 130, 31, 1.65, 217, 240, 4800, 6300, "https://www.skf.com/africa/en/products/rolling-bearings/roller-bearings/spherical-roller-bearings/productid-22215%20EK", None),
    ("22218 EK", "spherical", 90, 160, 40, 3.329, 331, 375, 3800, 5300, "https://www.emarketplace.in.skf.com/spherical-roller-bearing/22218-ek", "https://storage.googleapis.com/motion-industries/Live/Assets/Spherical%20Roller%20Bearings/Documents/SKF_22218_EK_Specification_Sheet.pdf#page=2"),
    ("22220 EK", "spherical", 100, 180, 46, 4.736, 433, 490, 3400, 4500, "https://www.emarketplace.in.skf.com/spherical-roller-bearing/22220-ek", "https://storage.googleapis.com/motion-industries/Live/Assets/Spherical%20Roller%20Bearings/Documents/SKF_22220_EK_Specification_Sheet.pdf#page=2"),
    ("22222 EK", "spherical", 110, 200, 53, 6.87, 572, 640, 3000, 4000, "https://www.skf.com/uk/products/rolling-bearings/roller-bearings/spherical-roller-bearings/productid-22222%20EK", None),
    ("6204", "ball", 20, 47, 14, 0.102, 13.5, 6.55, 32000, 20000, "https://www.skf.com/hr/products/rolling-bearings/ball-bearings/deep-groove-ball-bearings/productid-6204", None),
    ("6205", "ball", 25, 52, 15, 0.125, 14.8, 7.8, 28000, 18000, "https://www.skf.com/dk/products/rolling-bearings/ball-bearings/deep-groove-ball-bearings/productid-6205", None),
    ("6206", "ball", 30, 62, 16, 0.193, 20.3, 11.2, 24000, 15000, "https://www.skf.com/si/products/rolling-bearings/ball-bearings/deep-groove-ball-bearings/productid-6206", None),
    ("6306", "ball", 30, 72, 19, 0.34, 29.6, 16, 20000, 13000, "https://www.skf.com/group/products/rolling-bearings/ball-bearings/deep-groove-ball-bearings/productid-6306", None),
    ("6308", "ball", 40, 90, 23, 0.611, 42.3, 24, 17000, 11000, "https://www.skf.com/id/products/rolling-bearings/ball-bearings/deep-groove-ball-bearings/productid-6308", None),
)

def capacity_oem_rows():
    result=[]
    for code,family,d,D,B,mass,C,C0,nref,nlim,url,proof in _ROWS:
        bore='Конус 1:12' if code.endswith(' EK') else 'Цилиндрическое отверстие'
        row=dict(id='oem:SKF:'+code,kind='bearing',manufacturer='SKF',
                 designation=code,family=family,width_kind='B',construction='open',metal_cage=True,
                 dimensions_mm=dict(bore_mm=d,outer_mm=D,width_mm=B),mass_kg=mass,
                 reference_rpm=nref,mechanical_limit_rpm=nlim,
                 source_level='manufacturer_web_text',source_url=url,checked='2026-12-06',
                 source_locator='SKF product page: Dimensions, Properties, Product net weight',
                 note=bore+'; CN; металлический сепаратор; без уплотнений. Масса отдельного подшипника, не комплекта с втулкой. Оценка по номинальному d не является измеренной ёмкостью.')
        if proof:
            row['source_locator']='SKF India: Technical specification (metric net weight); SKF US product sheet dated 24.10.2025, p. 2 (cage, CN, sealing)'
            row['capacity_evidence_url']=proof
            row['note']+=' Масса и размеры — SKF India, конструкция сепаратора — спецификация SKF того же обозначения. Для 22218 EK сверено также изображение страницы; для 22208 EK и 22220 EK доступен текст страницы, изображение не получено.'
        else:
            row['dynamic_kn']=C
            row['static_kn']=C0
        result.append(row)
    return deepcopy(result)
