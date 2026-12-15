"""Independent zone inventory and a conservative whole-assembly balance.

This is mass/volume accounting, not an OEM recommendation or a fluid model.
No capacity is derived from a render mesh. Unknown != zero. Old report
revisions never call these helpers or use these optional inputs.
"""
from math import isclose
from .engineering_validation import ASSEMBLY_FILL, BEARING_INITIAL

GENERAL=frozenset(('Q-ASSEMBLY-FILL','Q-RENEW-ASSEMBLY'))
ZONES=(('housing_left','Корпус слева'),('housing_right','Корпус справа'),('seal_left','Уплотнение слева'),('seal_right','Уплотнение справа'))
DETAIL_KEYS=tuple(z+'_'+k for z,_ in ZONES for k in ('volume','fraction'))
DETAIL_META=('zones_reference','zones_confirmed')
AGG_KEYS=('housing_volume','housing_fraction','additional_mass')


def current_fields(card,num,choice,field_text):
    """New optional mode on the existing two generic cards, not another method."""
    fields=[{**f,'optional':True} if f['key'] in AGG_KEYS else dict(f) for f in card['fields']]
    fields.append({**choice('fill_mode','Расчёт полостей',['aggregate','zones']),'optional':True})
    for z,label in ZONES:
        fields.extend(({**num(z+'_volume',label+' — свободный объём','cm3',0,1e8),'optional':True},
                       {**num(z+'_fraction',label+' — заполнение','%',0,100),'optional':True}))
    fields.extend(({**field_text('zones_reference','Источник объёмов и границ полостей (или явное учебное допущение)'),'optional':True},
                   {**choice('zones_confirmed','Все смазываемые зоны указаны без пересечений',['no','yes']),'optional':True}))
    return fields


def prepare_fill(card,p,rho,require,Missing):
    if card['id'] not in GENERAL:return p
    p=dict(p)
    detail=any(k in p for k in DETAIL_KEYS+DETAIL_META)
    mode=p.get('fill_mode')
    if mode=='aggregate':require(not detail,'Удалите раздельные поля или выберите расчёт по зонам')
    if mode=='zones' or detail:
        if rho is None:raise Missing('Плотность смазки')
        for k in DETAIL_KEYS+DETAIL_META:
            if k not in p:raise Missing('Укажите все зоны, включая подтверждённое отсутствие (0): '+k)
        require(p['zones_confirmed']=='yes','Подтвердите границы и отсутствие двойного учёта всех зон')
        for z,label in ZONES:
            require(p[z+'_volume']>0 or p[z+'_fraction']==0,label+': при отсутствии полости заполнение должно быть 0%')
        h=p['housing_left_volume']+p['housing_right_volume']
        fill=sum(p[z+'_volume']*p[z+'_fraction']/100 for z in ('housing_left','housing_right'))
        extra=rho*sum(p[z+'_volume']*p[z+'_fraction']/100 for z in ('seal_left','seal_right'))
        derived=dict(housing_volume=h,housing_fraction=100*fill/h if h else 0.,additional_mass=extra)
        for k,v in derived.items():
            if k in p:require(isclose(p[k],v,rel_tol=1e-9,abs_tol=1e-8),'Суммарное поле противоречит раздельным зонам: '+k)
        p.update(derived,fill_mode='zones')
    else:
        for k in AGG_KEYS:
            if k not in p:raise Missing('Не задано суммарное поле '+k+'; заполните его или переключитесь на раздельные зоны')
    return p


def check_zones(card,p,assembly,rho,require,Missing):
    if card['id'] not in ASSEMBLY_FILL or assembly is None:return
    if p.get('fill_mode')=='zones':
        for z,label in ZONES:
            actual=getattr(assembly,z+'_volume')
            if actual is None:raise Missing('Подтвердите отдельную свободную полость в карточке узла: '+label)
            require(isclose(p[z+'_volume'],actual,rel_tol=1e-9,abs_tol=1e-8),'Раздельный объём не совпадает с карточкой узла: '+label)
        if assembly.seal=='none':require(p['seal_left_volume']==p['seal_right_volume']==0,'В карточке узла нет уплотнений; проверьте границы полостей')
    elif 'additional_mass' in p and rho is not None:
        vs=[assembly.seal_left_volume,assembly.seal_right_volume]
        if assembly.seal=='none':
            require(not any(v is not None and v>0 for v in vs),'Противоречие: полости уплотнений при их отсутствии')
            vs=[0.,0.]
        if all(v is not None for v in vs):
            require(p['additional_mass']<=rho*sum(vs)+1e-8,'Дополнительная смазка превышает вместимость указанных отдельных полостей; уточните состав зон')


def _zone(id,label,capacity,fraction,rho,*,mass=None):
    filled=capacity*fraction/100 if capacity is not None and fraction is not None else mass/rho if mass is not None and rho else None
    if mass is None and filled is not None and rho is not None:mass=rho*filled
    return dict(id=id,label=label,capacity_cm3=capacity,fraction_percent=fraction,filled_cm3=filled,mass_g=mass,
                unfilled_cm3=max(0.,capacity-filled) if capacity is not None and filled is not None else None)


def balance(card,p,rho,value,*,assembly=None,node=None):
    """Return zone inventory. Whole-node totals only with all zones accounted for."""
    mid=card['id']
    if mid not in ASSEMBLY_FILL:return None
    bf=100. if mid not in GENERAL else p['bearing_fraction']
    hf=40. if mid=='Q-HOUSING-SIDE' else 20. if mid=='Q-HOUSING-RING' else p['housing_fraction']
    zones=[_zone('bearing_internal','Подшипник',p['bearing_volume'],bf,rho)]
    detailed=p.get('fill_mode')=='zones'
    if detailed:
        zones += [_zone(z,label,p[z+'_volume'],p[z+'_fraction'],rho) for z,label in ZONES]
    else:
        left=getattr(assembly,'housing_left_volume',None);right=getattr(assembly,'housing_right_volume',None)
        if left is not None and right is not None:
            zones += [_zone('housing_left','Корпус слева',left,hf,rho),_zone('housing_right','Корпус справа',right,hf,rho)]
        else:zones.append(_zone('housing','Корпус вне подшипника (сумма)',p['housing_volume'],hf,rho))
        vs=[getattr(assembly,'seal_left_volume',None),getattr(assembly,'seal_right_volume',None)]
        if assembly is not None and assembly.seal=='none' and not any(v is not None and v>0 for v in vs):vs=[0.,0.]
        cap=sum(vs) if all(v is not None for v in vs) else None
        extra=p.get('additional_mass')
        # SKF 20/40 cards have no term for a separately serviced seal. Don't
        # infer that a real seal contains zero grease, or assume where it is.
        if extra is None and cap==0:extra=0.
        if cap is not None and extra is not None and rho:
            f=100*extra/(rho*cap) if cap else 0.
            zones.append(_zone('additional','Отдельные дополнительные полости (сумма)',cap,f,rho,mass=extra))
        else:zones.append(_zone('additional','Отдельные дополнительные полости (не распределены)',cap,None,rho,mass=extra))
    accounted=all(z['capacity_cm3'] is not None and z['filled_cm3'] is not None and z['mass_g'] is not None for z in zones)
    # Formula-only arithmetic without a selected single assembled support is
    # not a complete physical inventory, even if numeric inputs are supplied.
    mounted=assembly is not None and assembly.family not in ('bare','unknown') or node in ('split','custom','insert')
    total=accounted and mounted and rho is not None and isclose(sum(z['mass_g'] for z in zones),value,rel_tol=1e-9,abs_tol=1e-7)
    capacity=sum(z['capacity_cm3'] for z in zones) if total else None
    filled=sum(z['filled_cm3'] for z in zones) if total else None
    return dict(scope='assembly',status='complete_balance' if total else 'partial_balance',detailed=detailed,zones=zones,
                calculated_mass_g=value,total_mass_g=value if total else None,total_capacity_cm3=capacity,total_filled_cm3=filled,
                remaining_cm3=max(0.,capacity-filled) if total else None,total_fraction_percent=100*filled/capacity if total and capacity else None,
                note='Баланс заданных полостей, не норма OEM и не реальное распределение.' if total else 'Не все отдельные полости и их заполнение подтверждены. Число относится к рассчитанным зонам, а не гарантированно ко всему узлу.')
