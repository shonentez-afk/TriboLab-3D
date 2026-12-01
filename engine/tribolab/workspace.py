"""Versioned scenario studies, separate from immutable calculation passports.
No manual chart readings are reused at changed conditions.
"""
from copy import deepcopy
from datetime import date,timedelta
from fractions import Fraction
from hashlib import sha256
from typing import Literal
from pydantic import Field
from .units import StrictModel
from .protocol import canonical,MAX_LINE,parse
from .stand import _same_json
from .multicalc import MultiInput,make_report,verify_report
from .assembly import ASSEMBLY_REV,ASSEMBLY_REVISIONS

SWEEP_AXES={
    'T-NKE-LIFE':('rpm',),
    'T-NKE-INITIAL':('rpm','temperature_c'),
    'T-STLE-CATEGORIES':('rpm','housing_temp'),
    'L-NSK-GENERAL':('rpm','temperature_c'),
    'L-NSK-WIDE':('rpm','temperature_c'),
    'L-NACHI':('rpm','temperature_c'),
    'L-JTEKT':('rpm','temperature_c'),
}
class SweepRequest(StrictModel):
    report:dict
    method_id:str=Field(max_length=64)
    axis:Literal['rpm','temperature_c','housing_temp']
    start:float
    end:float
    points:int=Field(ge=2,le=31)
    range_confirmed:bool=False

class CalendarRequest(StrictModel):
    report:dict
    last_service_date:str=Field(pattern=r'^\d{4}-\d{2}-\d{2}$')
    horizon_days:int=Field(ge=1,le=3660)
    mode:Literal['interval','ppr']='interval'
    assumptions_confirmed:bool=False

def signed(obj):
    raw=canonical(obj)
    if len(raw)>MAX_LINE-2048:raise ValueError('Слишком большой сценарий; уменьшите число точек/горизонт')
    return {**obj,'sha256':sha256(raw).hexdigest()}

def source(report,mid,replay=False):
    report=verify_report(report)
    selection=next((x for x in report['input']['methods'] if x['id']==mid),None)
    result=next((x for x in report['results'] if x['method_id']==mid),None)
    if selection is None or result is None or result['status']!='conditional' or result['value'] is None:
        raise ValueError('Нужен успешный исходный расчёт выбранной методики')
    if report['revision'] not in (ASSEMBLY_REVISIONS if replay else (ASSEMBLY_REV,)):raise ValueError('Исторический паспорт сохраните без изменения; создайте новый расчёт для исследования')
    return report,selection,result

def sweep(request,*,replay=False):
    if request.axis not in SWEEP_AXES.get(request.method_id,()):
        raise ValueError('Нет независимой формулы для этой оси; пересчитывайте ручные номограммы отдельно')
    if not request.range_confirmed:raise ValueError('Подтвердите неизменность прочих условий и применимость источника в исследуемом диапазоне')
    base,selection,result=source(request.report,request.method_id,replay)
    lo,hi=(0,1e7) if request.axis=='rpm' else (-100,500)
    if not lo<=request.start<request.end<=hi:raise ValueError('Некорректный диапазон оси')
    start,end=Fraction(str(request.start)),Fraction(str(request.end))
    points=[]
    for i in range(request.points):
        x=float(start+(end-start)*i/(request.points-1))
        inp=deepcopy(base['input']);inp['methods']=[deepcopy(selection)]
        if request.axis=='housing_temp':inp['methods'][0]['params']['housing_temp']=x
        else:inp[request.axis]=x
        r=make_report(MultiInput.model_validate(inp),base['revision'])
        points.append({'x':x,'report':r})
    return signed(dict(schema='tribolab-sweep/1',base_sha256=base['sha256'],revision=base['revision'],
                       method_id=request.method_id,kind=result['kind'],basis=result['basis'],unit=result['unit'],
                       axis=request.axis,axis_unit='rpm' if request.axis=='rpm' else 'degC',
                       assumptions='Остальные параметры фиксированы. Условная чувствительность, не норма OEM и не прогноз течения.',
                       approved=False,points=points))

def calendar(request,*,replay=False):
    if not request.assumptions_confirmed:raise ValueError('Подтвердите модель равномерной наработки и исходную дату обслуживания')
    base,selection,result=source(request.report,'PLAN-WORK',replay)
    p=selection['params'];d0=date.fromisoformat(request.last_service_date)
    interval,hours_day,dose,ppr=map(lambda k:Fraction(str(p[k])),('interval','hours_day','dose','ppr_days'))
    supports=int(p['supports'])
    days=interval/hours_day
    if request.mode=='ppr':
        cycles=days//ppr
        if cycles<1:raise ValueError('Цикл ППР длиннее интервала; нельзя назначать более позднюю операцию')
        days=cycles*ppr
    count=int(Fraction(request.horizon_days)//days)
    if count>1000:raise ValueError('Более 1000 событий; сократите горизонт')
    events=[]
    for i in range(1,count+1):
        elapsed=days*i
        scheduled=d0+timedelta(days=int(elapsed))
        events.append(dict(number=i,date=scheduled.isoformat(),elapsed_days=float(elapsed),
                           operating_hours=float(elapsed*hours_day),dose_per_support_g=float(dose),
                           total_g=float(dose*supports),cumulative_g=float(dose*supports*i)))
    return signed(dict(schema='tribolab-calendar/1',base_sha256=base['sha256'],revision=base['revision'],
                       mode=request.mode,last_service_date=d0.isoformat(),horizon_days=request.horizon_days,
                       interval_h=float(interval),hours_per_day=float(hours_day),schedule_spacing_days=float(days),
                       ppr_days=float(ppr),supports=supports,dose_per_support_g=float(dose),
                       events_per_support=count,total_operations=count*supports,total_g=float(dose*supports*count),
                       modeled_hours=float(hours_day*request.horizon_days),annual_hours_reference=p['annual_hours'],
                       source_note=p['basis_ref'],approved=False,
                       assumptions='Равномерная наработка по календарным дням; начало отсчёта — дата последнего обслуживания. Дробные дни условны, простоев и сменного графика нет. События до конца горизонта включительно. Не задание на реальном оборудовании.',
                       events=events))

class StudyImport(StrictModel):
    report:dict
    raw:str=Field(max_length=768*1024)

def import_study(request):
    """Reconstruct only with the recorded base and known v1 study semantics.
    Never treat imported calculated numbers or a hash alone as authority."""
    base=verify_report(request.report)
    obj=parse(request.raw.encode('utf-8'))
    if not isinstance(obj,dict) or obj.get('base_sha256')!=base['sha256']:
        raise ValueError('Исследование относится к другому паспорту')
    try:
        if obj.get('schema')=='tribolab-sweep/1':
            pts=obj['points']
            if not isinstance(pts,list) or not 2<=len(pts)<=31:raise ValueError('Некорректное число точек')
            expected=sweep(SweepRequest(report=base,method_id=obj['method_id'],axis=obj['axis'],
                            start=pts[0]['x'],end=pts[-1]['x'],points=len(pts),range_confirmed=True),replay=True)
        elif obj.get('schema')=='tribolab-calendar/1':
            expected=calendar(CalendarRequest(report=base,last_service_date=obj['last_service_date'],
                              horizon_days=obj['horizon_days'],mode=obj['mode'],assumptions_confirmed=True),replay=True)
        else:
            raise ValueError('Неизвестная версия исследования')
    except (KeyError,TypeError,IndexError) as e:
        raise ValueError('Повреждённая структура исследования') from e
    if not _same_json(obj,expected):
        raise ValueError('Содержимое или контрольная сумма исследования не совпадают')
    return expected
