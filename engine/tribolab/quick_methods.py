"""Read-only, formula-only arithmetic. Never a Report, scene or approved norm."""
from types import SimpleNamespace
from typing import Literal
from pydantic import Field
from math import isfinite
from .units import StrictModel
from .multicalc import METHODS, NKE_SERIES, ASSEMBLY_REV, params, evaluate_formula, Missing, Domain, require
from .method_scope import method_scope
from .engineering_validation import QuickEngineeringContext, quick_precheck, check_initial_capacity
from .fill_balance import prepare_fill, balance
from .quick_contract import SHARED, OPTIONAL_DENSITY, WIDTH_B, CONFIRM_ONLY

SCOPE='formula_only'
FAMILIES={
 'ball':'Шариковый','angular':'Радиально-упорный','self_aligning':'Самоустанавливающийся',
 'cylindrical':'Цилиндрический','spherical':'Сферический роликовый','tapered':'Конический',
 'needle':'Игольчатый','thrust':'Упорный',
}
SHARED_FIELDS={
 'bore_mm':dict(label='Внутренний диаметр d',unit='мм',type='number',min=.000001,max=5000),
 'outer_mm':dict(label='Наружный диаметр D',unit='мм',type='number',min=.000001,max=6000),
 'width_mm':dict(label='Ширина B',unit='мм',type='number',min=.000001,max=3000),
 'rpm':dict(label='Частота вращения n',unit='об/мин',type='number',min=0,max=1e7),
 'temperature_c':dict(label='Рабочая температура T',unit='°C',type='number',min=-100,max=500),
 'density':dict(label='Плотность смазки ρ',unit='г/см³',type='number',min=.01000001,max=10),
 'family':dict(label='Тип подшипника',type='choice',options=list(FAMILIES),option_labels=FAMILIES),
 'base_oil':dict(label='Базовое масло (при T > 70 °C)',type='choice',options=['Минеральное','Синтетическое'],when='hot'),
}
NEEDS={
 'open_serviceable':'Открытое обслуживаемое исполнение',
 'sealed_spherical':'Уплотнённый обслуживаемый сферический подшипник',
 'sealed_ball':'Закрытый однорядный радиальный шариковый подшипник',
 'density':'Плотность должна соответствовать выбранному материалу',
 'rpm_positive':'Положительная рабочая скорость',
 'same_grease':'Та же заводская смазка',
 'grease_compatible':'Материал должен соответствовать модели',
 'side':'Действительная боковая подача',
 'ring':'Действительная подача через кольцо',
 'metal_cage':'Металлический сепаратор',
 'housing_applicable':'Подтверждённая конструкция корпуса',
}
PROOF_TEXT=frozenset(('reading_ref','basis_ref','displacement_ref','equipment'))

class Sparse(StrictModel):
    bore_mm:float|None=Field(default=None,gt=0,le=5000)
    outer_mm:float|None=Field(default=None,gt=0,le=6000)
    width_mm:float|None=Field(default=None,gt=0,le=3000)
    rpm:float|None=Field(default=None,ge=0,le=1e7)
    temperature_c:float|None=Field(default=None,ge=-100,le=500)
    density:float|None=Field(default=None,gt=.01,le=10)
    family:Literal['ball','angular','self_aligning','cylindrical','spherical','tapered','needle','thrust']|None=None
    base_oil:Literal['Минеральное','Синтетическое']|None=None

class QuickRequest(StrictModel):
    id:str=Field(min_length=1,max_length=64)
    shared:Sparse
    params:dict=Field(default_factory=dict,max_length=128)
    context:QuickEngineeringContext|None=None

def is_proof(c,f):
    k=f['key']
    return k in PROOF_TEXT or k in CONFIRM_ONLY or (c['handler']=='NKE-dose' and k=='displacement')

def quick_spec(c):
    mid=c['id']
    if c['review']=='blocked_source':
        return dict(id=mid,enabled=False,shared=[],local=[],conditions=[],nke_rows={},scope_info=method_scope(c))
    shared=[]
    for k in SHARED[mid]:
        f={**SHARED_FIELDS[k],'key':k,'optional':k=='density' and mid in OPTIONAL_DENSITY}
        if k=='rpm' and 'rpm_positive' in c['needs']:f['min']=.000001
        if k=='width_mm' and mid not in WIDTH_B:f['label']='Ширина B (по обозначению формулы)'
        shared.append(f)
    local=[]
    conditions=[NEEDS.get(k,k) for k in c['needs']]
    for f in c['fields']:
        if is_proof(c,f):
            conditions.append(f['label'])
        else:
            local.append({**f,'default':f['min'] if f['type']=='number' and f['min']==f['max'] else None})
    if mid.startswith('T-NKE-'):
        conditions.append('Строка таблицы должна соответствовать точному обозначению подшипника; при переданном контексте проверяются распознанные серии.')
    if mid in WIDTH_B:conditions.append('В формуле используется именно ширина B, не T или H.')
    conditions.append('Проверить оригинальную редакцию, рабочий диапазон смазки и фактическую конструкцию перед применением.')
    return dict(id=mid,enabled=True,shared=shared,local=local,conditions=list(dict.fromkeys(conditions)),scope_info=method_scope(c),
                nke_rows={k:list(v) for k,v in NKE_SERIES.items()} if mid.startswith('T-NKE-') else {})

def quick_specs():
    # Keep examples outside the method registry and immutable report schema.
    from .teaching_examples import example_request
    specs=[]
    for c in METHODS.values():
        s=quick_spec(c)
        q=example_request(s)
        if q is not None:
            r=calculate_quick(q)
            if r['status']=='arithmetic':
                s['example']=dict(shared=q['shared'],params=q['params'],value=r['value'],unit=r['unit'],
                    kind=r['kind'],basis=r['basis'],scope='synthetic_teaching_only',production_approved=False)
        specs.append(s)
    return specs

def calculate_quick(data):
    q=QuickRequest.model_validate(data)
    c=METHODS.get(q.id)
    if c is None:raise ValueError('Неизвестная методика')
    spec=quick_spec(c)
    raw=q.shared.model_dump(exclude_unset=True)
    res=dict(method_id=q.id,scope=SCOPE,status='arithmetic',value=None,kind=c['kind'],basis=c['basis'],
             unit=c['unit'],formula=c['formula'],source_url=c['source_url'],source_location=c['source_location'],
             review=c['review'],notes=[c['notes']],conditions=spec['conditions'],trace=[],
             production_approved=False,applicability_verified=False,report_compatible=False,
             input=dict(shared=raw,params=q.params))
    if not spec['enabled']:return {**res,'status':'blocked_source'}
    keys={f['key'] for f in spec['shared']}
    if set(raw)-keys:raise ValueError('Переданы общие поля, не относящиеся к методике')
    try:
        for f in spec['shared']:
            k=f['key'];v=raw.get(k)
            if f.get('optional') or (f.get('when')=='hot' and (q.shared.temperature_c is None or q.shared.temperature_c<=70)):continue
            if v is None:raise Missing(f['label'])
            if k=='rpm' and 'rpm_positive' in c['needs']:require(v>0,'Нужна положительная рабочая скорость')
        d,D=q.shared.bore_mm,q.shared.outer_mm
        if d is not None and D is not None:require(D>d,'Наружный диаметр должен превышать внутренний')
        p=params({**c,'fields':spec['local']},q.params)
        p=prepare_fill(c,p,q.shared.density,require,Missing)
        family=q.shared.family
        if q.id.startswith('T-NKE-'):family=p['series'].split(':')[0]
        width_kind={'tapered':'T','thrust':'H'}.get(family,'B')
        b=SimpleNamespace(bore_mm=d,outer_mm=D,width_mm=q.shared.width_mm,family=family,width_kind=width_kind)
        g=SimpleNamespace(density=q.shared.density,base_oil=q.shared.base_oil or '')
        x=SimpleNamespace(bearing=b,grease=g,rpm=q.shared.rpm,temperature_c=q.shared.temperature_c)
        if q.context is not None:quick_precheck(q.context,c,p,x,res,require,Missing)
        elif q.id=='T-SKF' and p.get('n_limit_verified') is not None:require(x.rpm<=p['n_limit_verified'],'SKF: рабочие обороты выше подтверждённого предела точной карточки')
        value=evaluate_formula(x,c,p,res,ASSEMBLY_REV,formula_only=True)
        if q.context is not None:check_initial_capacity(c,value,q.shared.density,q.context.bearing_capacity,require)
        require(type(value) in (float,int) and isfinite(value) and value>=0,'Некорректный численный результат')
        res['value']=value
        if q.context is not None or p.get('fill_mode')=='zones':
            a=None
            if q.context is not None and q.context.node in ('split','custom','insert'):
                a=SimpleNamespace(family=q.context.node,seal=q.context.seal,**{z+'_volume':getattr(q.context,z+'_volume') for z in ('housing_left','housing_right','seal_left','seal_right')})
            fb=balance(c,p,q.shared.density,value,assembly=a,node=q.context.node if q.context is not None else None)
            if fb is not None:res['fill_balance']=fb;res['notes'].append(fb['note'])
    except Missing as e:res['status']='missing_input';res['notes'].append(str(e))
    except (Domain,ZeroDivisionError,OverflowError) as e:
        res['status']='out_of_domain';res['notes'].append(str(e))
    if res['status']!='arithmetic':
        for k in ('planning','mass_equivalent_g'):res.pop(k,None)
        res['value']=None
    return res
