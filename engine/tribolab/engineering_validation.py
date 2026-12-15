"""Dev6 engineering guards. Never run these when replaying a historical passport.

Known conflicts are refusals; missing provenance is not silently made known.
The sparse calculator may still be used for clearly labelled formula arithmetic.
"""
import re
from math import pi, isclose
from typing import Literal
from pydantic import Field
from .units import StrictModel
from .method_scope import method_scope
from .nke_domain import check_series

ASSEMBLY_FILL = frozenset(('Q-HOUSING-SIDE','Q-HOUSING-RING','Q-SNL-LOW','Q-SNV-FILL','Q-SNCD-FILL','Q-ASSEMBLY-FILL','Q-RENEW-ASSEMBLY'))
BEARING_INITIAL = frozenset(('Q-FILL','Q-RENEW','Q-NSK-INIT','Q-SNR-FILL','Q-NACHI-FILL','Q-JTEKT-FILL','Q-JTEKT-FILL-LOW','Q-NACHI-INIT','Q-NACHI-INIT-CONVERT','Q-SNR-INIT','Q-SNR-INIT-VOLUME','Q-NTN-INIT','Q-SKF-PRECISION-MANUAL'))
SKF_ROWS_BY_SERIES = {
    '213':'srb_213_222_238_239','222':'srb_213_222_238_239','238':'srb_213_222_238_239','239':'srb_213_222_238_239',
    **{s:'srb_223_230_231_232_240_248_249' for s in ('223','230','231','232','240','248','249')},'241':'srb_241',
}
SKF_LARGE_ROWS = {s:'srb_large_238_239' for s in ('238','239')}
SKF_LARGE_ROWS.update({s:'srb_large_230_231_232_240_248_249' for s in ('230','231','232','240','248','249')})
SKF_LARGE_ROWS['241']='srb_large_241'
SUFFIX=r'(?:[A-Z][A-Z0-9 ./+-]*|[ /-][A-Z][A-Z0-9 ./+-]*)?'

class QuickEngineeringContext(StrictModel):
    """Optional physical context, separate from the unchanged formula inputs."""
    node:Literal['bare','split','insert','multi','machine','custom']='bare'
    designation:str=Field(default='',max_length=100)
    housing_designation:str=Field(default='',max_length=100)
    construction:Literal['unknown','open','sealed','shielded']='unknown'
    family:str=Field(default='',max_length=30)
    bore_mm:float|None=Field(default=None,gt=0,le=5000)
    outer_mm:float|None=Field(default=None,gt=0,le=6000)
    width_mm:float|None=Field(default=None,gt=0,le=3000)
    base_oil:str=Field(default='',max_length=150)
    metal_cage:bool|None=None
    bearing_capacity:float|None=Field(default=None,gt=0,le=1e8)
    housing_left_volume:float|None=Field(default=None,ge=0,le=1e8)
    housing_right_volume:float|None=Field(default=None,ge=0,le=1e8)
    seal_left_volume:float|None=Field(default=None,ge=0,le=1e8)
    seal_right_volume:float|None=Field(default=None,ge=0,le=1e8)
    seal:Literal['none','contact','labyrinth','unknown']='unknown'
    speed_limit:float|None=Field(default=None,gt=0,le=1e7)


def oil_class(text):
    value=(text or '').casefold()
    mineral=any(s in value for s in ('минераль','mineral','mineralöl'))
    synthetic=any(s in value for s in ('синтет','synthetic','pao','пао','ester','эстер','silicone','силикон','pag','паг','pfpe','пфпэ'))
    if mineral==synthetic or any(s in value for s in ('полусинтет','semi-synthetic','semisynthetic','semi synthetic')):return None
    return 'mineral' if mineral else 'synthetic'


def _get(obj,key,default=None):return getattr(obj,key,default) if obj is not None else default


def guard_application(mid,p,*,designation='',family='',base_oil='',metal_cage=None,deep_groove=None,d=None,D=None,B=None,rpm=None,speed_limit=None,strict=False,require,Missing,notes):
    code=(designation or '').strip().upper()
    if mid=='T-SKF-CHECKED' and p['row'].startswith('srb_') and p['row']!='srb_axial':
        match=re.fullmatch(r'(213|222|223|230|231|232|238|239|240|241|248|249)[0-9]{2}'+SUFFIX,code)
        if match and d is not None and D is not None:
            table=SKF_LARGE_ROWS if (d+D)/2>800 else SKF_ROWS_BY_SERIES
            expected=table.get(match.group(1))
            require(expected is not None and p['row']==expected,'SKF: выбранная строка b_f не соответствует серии '+code)
        elif strict:raise Missing('SKF: точная серия сферического подшипника не распознана; нужна подтверждённая строка таблицы')
        else:notes.append('SKF: соответствие строки точной серии не проверено; только арифметика.')
    if mid in ('Q-NTN-VOL','Q-NTN-INIT'):
        excluded=(family=='ball' and re.fullmatch(r'160[0-9]{2}'+SUFFIX,code)) or (family=='cylindrical' and re.fullmatch(r'(?:NU|N)\s*4[0-9]{2}'+SUFFIX,code))
        require(not excluded,'NTN: серия исключена из таблицы 11.4 (160, NU4 или N4)')
        k=p['k_space']
        if family=='ball':require(deep_groove is not False,'NTN: K=61 только радиальный шариковый с соответствующим сепаратором')
        if family=='cylindrical':
            nu=re.fullmatch(r'NU\s*[0-9]{3,4}'+SUFFIX,code)
            n=re.fullmatch(r'N\s*[0-9]{3,4}'+SUFFIX,code)
            if nu:require(k in (50,36,33),'NTN: K не соответствует типу NU')
            if n:require(k in (55,37,34,35),'NTN: K не соответствует типу N')
        metal_only=family in ('ball','spherical','tapered') or family=='angular' and k==54 or family=='cylindrical' and k in (50,36,55,37,34)
        if metal_only:require(metal_cage is not False,'NTN: выбранная строка K требует металлического сепаратора')
        # G1/EA, press/machined, and exact catalogue identity cannot be inferred
        # from a family or a numerical coefficient. Keep source confirmation.
        notes.append('NTN 2203E, табл. 11.4: сверить конкретный каталожный тип и исполнение сепаратора (в т.ч. EA/G1), не только K.')
    if mid in ('L-NSK-GENERAL','L-NSK-WIDE'):
        expected='mineral' if mid=='L-NSK-GENERAL' else 'synthetic'
        oil=oil_class(base_oil)
        if oil is None:raise Missing('NSK: укажите подтверждённый тип базового масла (минеральное или синтетическое)')
        require(oil==expected,'NSK: базовое масло не соответствует выбранной модели ресурса')
    if mid.startswith('T-NKE-') and not strict and designation and family:
        # A selected conventional designation must not silently take a different row.
        from .nke_domain import series_candidates
        candidates=series_candidates(designation,family)
        if candidates:check_series(designation,family,p['series'],require,Missing)
    limits=[v for v in (speed_limit,p.get('n_limit_verified')) if v is not None]
    if mid in ('T-SKF','T-SKF-CHECKED') and limits and rpm is not None:
        require(rpm<=min(limits),'SKF: рабочие обороты выше подтверждённого предела точной карточки')
    if mid=='T-SKF':
        notes.append('Непроверенный перенос номограммы: t0 и b_f заданы вручную; для проверки скоростной области и строки используйте T-SKF-CHECKED.')
    if mid in ('T-SKF','T-SKF-CHECKED','T-NKE-INITIAL','T-NKE-LIFE') and not strict and not designation:
        notes.append('Точное обозначение не задано; выбор строки и исходного графика не подтверждён.')


def bearing_envelope(d,D,B):
    return pi*B*(D*D-d*d)/4000 if all(v is not None for v in (d,D,B)) and D>d and d>0 and B>0 else None


def check_bearing_capacity(card,p,d,D,B,actual,require):
    mid=card['id'];key=method_scope(card)['volume_inputs'];envelope=bearing_envelope(d,D,B)
    for k,zone in key.items():
        if zone!='bearing' or k not in p:continue
        capacity=p[k]
        if envelope is not None:require(capacity<envelope,'Свободный объём подшипника не может достигать или превышать его габаритное кольцо; не вводить объём корпуса')
        if actual is not None:require(isclose(capacity,actual,rel_tol=1e-9,abs_tol=1e-8),'Свободный объём подшипника не совпадает с подтверждённой отдельной полостью')


def check_initial_capacity(card,value,rho,capacity,require):
    if card['id'] not in BEARING_INITIAL or capacity is None:return
    volume=value if card['unit']=='cm3' else value/rho if card['unit']=='g' and rho else None
    if volume is not None:
        require(volume<=capacity+1e-8,'Первичная заправка превышает подтверждённую вместимость подшипника; уточнить область заправки, не увеличивать объём произвольно')


def check_housing_designation(mid,designation,require):
    expected={'Q-SNL-LOW':'SNL','Q-SNV-FILL':'SNV','Q-SNCD-FILL':'SNCD'}.get(mid)
    known=re.match(r'^(SNL|SNV|SNCD|SAF)(?=\s|[-0-9]|$)',(designation or '').strip().upper())
    if expected and known:require(known.group(1)==expected,'Выбранная OEM-методика относится к другой серии корпуса')


def full_precheck(x,c,p,res,require,Missing):
    b,g,a=x.bearing,x.grease,x.assembly
    guard_application(c['id'],p,designation=b.designation,family=b.family,base_oil=g.base_oil,metal_cage=b.metal_cage,deep_groove=b.single_row_deep_groove,d=b.bore_mm,D=b.outer_mm,B=b.width_mm,rpm=x.rpm,strict=True,require=require,Missing=Missing,notes=res['notes'])
    check_housing_designation(c['id'],_get(a,'designation'),require)
    if c['id'] in ASSEMBLY_FILL and b.construction in ('sealed','shielded'):
        require(False,'Для закрытого исполнения нужна точная инструкция OEM; общая заправка открытого подшипника неприменима')
    check_bearing_capacity(c,p,b.bore_mm,b.outer_mm,b.width_mm,_get(a,'bearing_volume'),require)
    if a is not None and a.family not in ('bare','unknown') and c['id'] in BEARING_INITIAL:
        res['notes'].append('ЧАСТИЧНЫЙ РАСЧЁТ: только подшипник; полости корпуса и уплотнений не рассчитаны. Для полной заправки выберите Q-ASSEMBLY-FILL или метод точного узла.')


def quick_precheck(ctx,c,p,x,res,require,Missing):
    b=x.bearing
    def pick(k):return _get(ctx,k) if _get(ctx,k) is not None else _get(b,k)
    # The explicit context may supply fields intentionally absent from a sparse formula.
    d,D,B=map(pick,('bore_mm','outer_mm','width_mm'))
    for k in ('bore_mm','outer_mm','width_mm'):
        a,raw=_get(ctx,k),_get(b,k)
        if a is not None and raw is not None:require(isclose(a,raw,rel_tol=1e-9),'Геометрия расчёта не совпадает с выбранным узлом')
    if ctx.family and b.family:require(ctx.family==b.family,'Тип подшипника не совпадает с выбранной строкой или формулой')
    check_housing_designation(c['id'],ctx.housing_designation,require)
    if c['id'] in ASSEMBLY_FILL:
        require(ctx.node!='multi','Для нескольких подшипников нужна отдельная ведомость полостей и точная инструкция; одна опора не равна всему узлу')
        require(ctx.construction not in ('sealed','shielded'),'Для закрытого исполнения нужна точная инструкция OEM; общая заправка открытого подшипника неприменима')
        for z in ('housing_left','housing_right','seal_left','seal_right'):
            key=z+'_volume'; actual=getattr(ctx,key)
            if key in p and actual is not None:require(isclose(p[key],actual,rel_tol=1e-9,abs_tol=1e-8),'Раздельный объём не совпадает с карточкой узла: '+z)
        if ctx.housing_left_volume is not None and ctx.housing_right_volume is not None:
            require(isclose(p['housing_volume'],ctx.housing_left_volume+ctx.housing_right_volume,rel_tol=1e-9,abs_tol=1e-8),'Суммарный объём корпуса не совпадает с карточкой узла')
        vs=[ctx.seal_left_volume,ctx.seal_right_volume]
        if ctx.seal=='none':
            require(not any(v is not None and v>0 for v in vs),'Противоречие: полости уплотнений при их отсутствии')
            if p.get('fill_mode')=='zones':require(p['seal_left_volume']==p['seal_right_volume']==0,'В карточке узла нет уплотнений')
            vs=[0.,0.]
        if 'additional_mass' in p and x.grease.density is not None and all(v is not None for v in vs):
            require(p['additional_mass']<=x.grease.density*sum(vs)+1e-8,'Дополнительная смазка превышает вместимость указанных отдельных полостей')
    guard_application(c['id'],p,designation=ctx.designation,family=ctx.family or b.family,base_oil=ctx.base_oil or x.grease.base_oil,metal_cage=ctx.metal_cage,d=d,D=D,B=B,rpm=x.rpm,speed_limit=ctx.speed_limit,strict=False,require=require,Missing=Missing,notes=res['notes'])
    check_bearing_capacity(c,p,d,D,B,ctx.bearing_capacity,require)
    if ctx.node!='bare' and c['id'] in BEARING_INITIAL:
        res['notes'].append('ЧАСТИЧНЫЙ РАСЧЁТ: только подшипник; весь узел не рассчитан. Выберите общую заправку узла.')
    if ctx.node=='bare' and c['id'] in ASSEMBLY_FILL:
        res['notes'].append('Учебная арифметика узла: корпус не выбран; для полного инженерного расчёта укажите точный узел.')


def cross_capacity_warnings(x,results):
    """Estimates from different methods are not measurements. Keep both numbers,
    but flag a same-bearing capacity conflict rather than averaging them."""
    capacities=[r for r in results if r['kind']=='free_volume' and r['unit']=='cm3' and r['value'] is not None and r['method_id'] in ('Q-SKF-VOL','Q-NTN-VOL')]
    for r in results:
        if r['method_id'] not in BEARING_INITIAL or r['value'] is None:continue
        rho=x.grease.density;volume=r['value'] if r['unit']=='cm3' else r['value']/rho if r['unit']=='g' and rho else None
        if volume is None:continue
        for cap in capacities:
            if volume>cap['value']+1e-8:
                r['notes'].append('ПРОТИВОРЕЧИЕ ОЦЕНОК: заправка %.4g см³ превышает %.4g см³ (%s). Сверить одну и ту же полость, фактическое исполнение и источник; не назначать норму.'%(volume,cap['value'],cap['method_id']))
