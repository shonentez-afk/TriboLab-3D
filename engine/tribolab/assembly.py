"""P2-B G1 illustration context, not a CAD model or a source of physical volumes.

All authoritative dimensions and availability are explicit user/source inputs.
Template anchors are schematic only. A drawing never proves a real feed route.
"""
from typing import Literal
from math import isclose, sqrt
from pydantic import Field, model_validator
from .units import StrictModel

ASSEMBLY_V4_REV = 'p2-0.2.0-dev4'
ASSEMBLY_V5_REV = 'p2-0.2.0-dev5'
ASSEMBLY_REV = 'p2-0.2.0-dev6'
ASSEMBLY_REVISIONS = (ASSEMBLY_V4_REV, ASSEMBLY_V5_REV, ASSEMBLY_REV)
SCENE_REV = 'g1-assembly-1'
Family = Literal['bare','split','pillow','flange2','flange4','take_up','machine','unknown']
Route = Literal['side_left','side_right','ring','seal_left','seal_right','escape']
PortState = Literal['installed','plugged','prepared','not_present','unknown']
Origin = Literal['unknown','assumed','user','manufacturer','measured']
ROUTES = ('side_left','side_right','ring','seal_left','seal_right','escape')
HOUSINGS = {'split','pillow','flange2','flange4','take_up','machine'}
SPLIT_METHODS={'Q-HOUSING-SIDE','Q-HOUSING-RING','Q-SNL-LOW','Q-SNV-FILL','Q-SNCD-FILL','Q-NSK-SAF'}
HOUSING_METHODS=SPLIT_METHODS|{'Q-ASSEMBLY-FILL','Q-SNR-HOUSING-FILL','Q-RENEW-ASSEMBLY'}
INSERT_METHODS={'Q-KOYO-INSERT-FACTORY','T-KOYO-INSERT','T-NSK-SELF-LUBE'}
SEAL_METHODS={'Q-SEAL-FILL','Q-OEM-SEAL'}
PURGE_METHODS={'Q-PURGE','Q-KLUBER-PURGE-VOLUME','Q-FAG-STANDSTILL','Q-KLUBER-STANDSTILL'}
TEMPLATES = [dict(id=k,label=v,revision=SCENE_REV,geometry_level='G1',reference=s) for k,v,s in [
 ('bare','Отдельный подшипник','Условная модель подшипника, не OEM CAD'),
 ('split','Разъёмный стоечный корпус','Типовая схема по SKF 6112/1 EN, p.6 и p.29 fig.4–7; не точный OEM'),
 ('pillow','Неразъёмный стоечный / вставной','Собственная типовая схема, не точное исполнение UC'),
 ('flange2','Двухболтовый фланцевый','Собственная типовая схема'),
 ('flange4','Четырёхболтовый фланцевый','Собственная типовая схема'),
 ('take_up','Натяжной корпус','Собственная типовая схема'),
 ('machine','Условный корпус машины / двигателя','Собственная типовая схема; не подтверждённая конструкция двигателя'),
 ('unknown','Конструкция неизвестна','Без подтверждённого исполнения')]]

class Port(StrictModel):
    state:PortState='unknown'
    reference:str=Field(default='',max_length=1000)
    position_mm:list[float]|None=Field(default=None,min_length=3,max_length=3)
    axis:list[float]|None=Field(default=None,min_length=3,max_length=3)
    @model_validator(mode='after')
    def evidence(self):
        if self.state!='unknown' and not self.reference.strip():raise ValueError('Укажите источник/подтверждение состояния точки')
        if (self.position_mm is not None or self.axis is not None) and not self.reference.strip():raise ValueError('Координаты/ориентация точки требуют источника')
        if self.position_mm is not None and any(abs(v)>1e6 for v in self.position_mm):raise ValueError('Координаты вне диапазона')
        if self.axis is not None and not isclose(sqrt(sum(v*v for v in self.axis)),1,rel_tol=1e-5,abs_tol=1e-5):raise ValueError('Ось точки должна быть единичным вектором')
        return self

class BearingRef(StrictModel):
    designation:str=Field(min_length=1,max_length=100)
    family:str=Field(min_length=1,max_length=30)
    bore_mm:float=Field(gt=0,le=1e6)
    outer_mm:float=Field(gt=0,le=1e6)
    width_mm:float=Field(gt=0,le=1e6)
    @model_validator(mode='after')
    def dimensions(self):
        if self.outer_mm<=self.bore_mm:raise ValueError('Некорректные размеры связанного подшипника')
        return self

class Assembly(StrictModel):
    family:Family='bare'
    designation:str=Field(default='',max_length=100)
    bearing_ref:BearingRef|None=None
    reference:str=Field(default='',max_length=1000)
    origin:Origin='unknown'
    seal:Literal['none','contact','labyrinth','unknown']='unknown'
    end_cover:Literal['none','left','right','unknown']='unknown'
    preferred_route:Literal['side_left','side_right','ring','unknown']='unknown'
    seal_zone:Literal['seal_left','seal_right','unknown']='unknown'
    ports:dict[Route,Port]=Field(default_factory=dict,max_length=6)
    bearing_volume:float|None=Field(default=None,gt=0,le=1e8)
    housing_left_volume:float|None=Field(default=None,ge=0,le=1e8)
    housing_right_volume:float|None=Field(default=None,ge=0,le=1e8)
    seal_left_volume:float|None=Field(default=None,ge=0,le=1e8)
    seal_right_volume:float|None=Field(default=None,ge=0,le=1e8)
    @model_validator(mode='after')
    def evidence(self):
        has_data=any(getattr(self,k) is not None for k in ('bearing_volume','housing_left_volume','housing_right_volume','seal_left_volume','seal_right_volume'))
        if has_data and (self.origin=='unknown' or not self.reference.strip()):raise ValueError('Для свободных объёмов нужен источник/явное допущение')
        if self.family=='bare' and any(getattr(self,k) is not None for k in ('housing_left_volume','housing_right_volume','seal_left_volume','seal_right_volume')):raise ValueError('У отдельного подшипника нет полостей корпуса/его уплотнений')
        if self.family=='bare' and any(p.state=='installed' for p in self.ports.values()):raise ValueError('Точки корпуса нельзя назначить отдельному подшипнику')
        return self
    @property
    def housing_volume(self):
        return None if self.housing_left_volume is None or self.housing_right_volume is None else self.housing_left_volume+self.housing_right_volume
    def state(self,route):
        return self.ports.get(route,Port()).state

# The template describes an illustration, not equipment availability. For a method
# requiring a housing, a bare/unknown assembly stays a missing/invalid input.
def scene_binding(method):
    group=method['planned_scene'];mid=method['id']
    family=('split' if group in ('split_side','split_ring','split_fill','seal_zone','purge_outlet','limited_without_escape','renewal','automatic_feed') else 'pillow' if group=='insert_housing' else 'machine' if group=='machine_specific' else 'bare')
    route='ring' if group in ('bearing_ring','split_ring') else 'side_left' if group in ('bearing_side','split_side') else 'seal_left' if group=='seal_zone' else 'unknown'
    return dict(revision=SCENE_REV,group=group,template=family,illustrative_route=route,geometry_level='G1',research_only=group=='future_research')

def zone_fills(method, p, a):
    # Display only percentages explicitly present in an accepted initial-fill operation.
    mid=method['id'];h=method['handler'];out={}
    if mid in ('Q-HOUSING-SIDE','Q-HOUSING-RING'):
        out={'bearing_internal':100.0,'housing_left':40.0 if mid.endswith('SIDE') else 20.0,'housing_right':40.0 if mid.endswith('SIDE') else 20.0}
    elif h=='handbook:assembly':
        out={'bearing_internal':p['bearing_fraction'],'housing_left':p['housing_fraction'],'housing_right':p['housing_fraction']}
        if p.get('fill_mode')=='zones':
            out={'bearing_internal':p['bearing_fraction']}
            for z in ('housing_left','housing_right','seal_left','seal_right'):
                if p[z+'_volume']>0:out[z]=p[z+'_fraction']
    elif h=='handbook:oem_housing':
        out={'housing_left':p['housing_fraction'],'housing_right':p['housing_fraction']}
        if 'bearing_volume' in p:out['bearing_internal']=100.0
    elif h=='handbook:seal_fill':out={a.seal_zone:p['fraction']}
    elif h in ('handbook:fill','handbook:factoryfill') or mid in ('Q-FILL','Q-RENEW','Q-NTN-INIT'):
        out={'bearing_internal':p['fraction']}
    # Replenishment amount is not a fill ratio: initial inventory is unknown.
    return out

def check_context(a:Assembly, bearing, method, selection, require, Missing):
    """Assembly context shared by dev4 and later. Preserve replay predicates."""
    mid=method['id'];p=selection.params;group=method['planned_scene'];needs=method['needs']
    def housing(split=False):
        if a.family=='unknown':raise Missing('Тип корпуса неизвестен')
        require(a.family in ({'split'} if split else HOUSINGS),'Метод требует соответствующего корпуса')
        if not a.reference.strip() or a.origin=='unknown':raise Missing('Укажите исполнение узла и источник/допущение')
        if a.bearing_ref is None:raise Missing('Подтвердите связь корпуса с текущим подшипником')
        require(all(getattr(a.bearing_ref,k)==getattr(bearing,k) for k in ('designation','family','bore_mm','outer_mm','width_mm')),'Карточка корпуса относится к другому подшипнику')
    def port(route):
        if a.state(route)=='unknown':raise Missing('Подтвердите внутренний маршрут и состояние точки '+route)
        require(a.state(route)=='installed','Точка '+route+' не является действующим входом/выходом')
        return route
    def bearing_route(kind):
        if a.family=='bare':return kind
        housing()
        if kind=='ring':return port('ring')
        if kind=='side':
            if a.preferred_route in ('side_left','side_right'):return port(a.preferred_route)
            available=[r for r in ('side_left','side_right') if a.state(r)=='installed']
            if len(available)==1:return available[0]
            if len(available)>1:raise Missing('Выберите левый или правый вход')
            if all(a.state(r) not in ('unknown','installed') for r in ('side_left','side_right')):require(False,'Нет действующего бокового входа')
            raise Missing('Подтвердите боковой вход и маршрут')
        if a.preferred_route=='unknown':raise Missing('Выберите подтверждённый маршрут к подшипнику')
        return port(a.preferred_route)
    def matching(key,actual):
        if actual is None:raise Missing('Отдельная свободная полость не задана: '+key)
        val=p.get(key)
        if val is None:raise Missing('В методе не задан '+key)
        require(type(val) in (float,int) and isclose(val,actual,rel_tol=1e-9,abs_tol=1e-8),'Объём в методе не совпадает с карточкой узла: '+key)
    route='unknown'
    if mid in HOUSING_METHODS:
        housing(mid in SPLIT_METHODS)
        if 'bearing_volume' in p:matching('bearing_volume',a.bearing_volume)
        if 'housing_volume' in p:matching('housing_volume',a.housing_volume)
    if mid in INSERT_METHODS:
        housing();require(a.family in ('pillow','flange2','flange4','take_up'),'Требуется соответствующий вставной корпусный узел')
    if mid in SEAL_METHODS:
        housing();require(None if a.seal=='unknown' else a.seal!='none','Отдельная полость уплотнения')
        if a.seal_zone=='unknown':raise Missing('Выберите левое или правое уплотнение')
        route=a.seal_zone
        if mid=='Q-SEAL-FILL':matching('volume',getattr(a,route+'_volume'))
        else:port(route)
    if 'side' in needs:route=bearing_route('side')
    if 'ring' in needs:route=bearing_route('ring')
    if mid=='Q-NSK-SAF':route=bearing_route('unknown')
    if mid in PURGE_METHODS or p.get('escape_confirmed')=='yes':
        # For a removed bearing the user may confirm a free outlet explicitly
        # in the method; a housed assembly must independently confirm it.
        if a.family!='bare':housing();port('escape')
        elif mid in PURGE_METHODS:raise Missing('Для вытеснения укажите узел и подтверждённый отвод')
    if mid=='Q-FAG-LIMITED' and a.family!='bare':
        housing();state=a.state('escape');require(None if state=='unknown' else state!='installed','Для ограниченной подачи требуется отсутствие действующего отвода')
    if route=='unknown' and a.family in HOUSINGS and (method['kind'] in ('relube_mass','relube_volume','continuous_feed_mass','continuous_feed_volume','daily_feed_mass') or mid in PURGE_METHODS):
        route=bearing_route('unknown')
    return route
