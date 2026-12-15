"""Non-numerical, read-only applicability preview. Never create a report.

Share the original common guards, parameter validation and assembly predicates.
Special numerical/domain checks still run only on explicit calculation.
"""
from pydantic import ValidationError
from .draft_store import DraftInput
from .multicalc import METHODS,NKE_SERIES,MultiInput,Selection,Missing,Domain,params,require,check_common_needs
from .assembly import check_context
from .nke_domain import check_series,check_mineral
from .fill_balance import prepare_fill,check_zones
from .engineering_validation import full_precheck

COMMON={
 'bearing.designation':'Обозначение','bearing.family':'Тип','bearing.bore_mm':'d, мм',
 'bearing.outer_mm':'D, мм','bearing.reference':'Источник, исполнение и ревизия',
 'grease.name':'Марка','grease.reference':'Паспорт / TDS / источник','grease.density':'Плотность, г/см³',
 'rpm':'Обороты, об/мин','temperature_c':'Рабочая T, °C',
 'grease.penetration_min':'Паспортная пенетрация от, 0,1 мм',
 'grease.penetration_max':'Паспортная пенетрация до, 0,1 мм',
 'grease.t_min':'Мин. T, °C','grease.t_max':'Макс. T, °C',
 'bearing':'Тип','grease':'Паспорт / TDS / источник','assembly':'Источник узла / допущение'}
NEEDS={
 'Открытое исполнение':('node','Исполнение'),'Уплотнённое исполнение':('node','Исполнение'),
 'Закрытое исполнение':('node','Исполнение'),'Обслуживаемый узел':('node','Обслуживаемый'),
 'Обслуживаемое исполнение':('node','Обслуживаемый'),'Сферический подшипник':('node','Тип'),
 'Шариковый подшипник':('node','Тип'),'Однорядный радиальный шариковый':('node','Однорядный радиальный шариковый'),
 'Плотность смазки':('grease','Плотность, г/см³'),'Нужна положительная рабочая скорость':('grease','Обороты, об/мин'),
 'same_grease':('grease','Та же заводская смазка'),'grease_compatible':('grease','Материал применим к модели'),
 'side':('node','Боковая подача'),'ring':('node','Подача через кольцо'),
 'metal_cage':('node','Металлический сепаратор'),'housing_applicable':('node','Применима норма корпуса SKF'),
 'Температура вне указанного рабочего диапазона смазки':('grease','Рабочая T, °C')}
PORTS={'side_left':'Боковой вход · левый','side_right':'Боковой вход · правый','ring':'Через кольцо',
       'seal_left':'Левое уплотнение','seal_right':'Правое уплотнение','escape':'Отвод старой смазки'}

def status(state,reason,target=None,field=None):
    return dict(state=state,reason=reason,target=target,field=field)

def failure(e,target,field=None):
    return status('missing' if isinstance(e,Missing) else 'incompatible',str(e),target,field)

def common_failure(e,draft):
    error=e.errors(include_url=False,include_context=False,include_input=False)[0]
    loc='.'.join(map(str,error['loc']))
    target='grease' if loc.startswith('grease') or loc in ('rpm','temperature_c') else 'node'
    field=COMMON.get(loc)
    if loc=='bearing.width_mm':field=draft.bearing.width_kind+', мм'
    if loc.startswith('assembly.ports.') and len(loc.split('.'))>=3:
        field='Источник: '+PORTS.get(loc.split('.')[2],loc.split('.')[2])
    return status('missing','Уточните значение и ограничения: '+(field or loc or 'исходные данные'),target,field)

def assembly_field(reason):
    for k,label in PORTS.items():
        if reason.endswith(' '+k) or (' '+k+' ') in reason:return 'Состояние: '+label
    if 'bearing_volume' in reason:return 'Свободный объём подшипника, см³'
    if 'housing_volume' in reason:return 'Полость корпуса слева, см³'
    if 'маршрут' in reason or 'вход' in reason:return 'Предпочтительный маршрут к подшипнику'
    if 'уплотн' in reason:return 'Уплотнения корпуса'
    return 'Источник узла / допущение'

def preview_one(x,c,s):
    try:check_common_needs(x,c)
    except (Missing,Domain) as e:
        target,field=NEEDS.get(str(e),('node',None))
        return failure(e,target,field)
    try:p=prepare_fill(c,params(c,s.params),x.grease.density,require,Missing)
    except (Missing,Domain,ValueError) as e:
        field=next((f['key'] for f in c['fields'] if str(e).startswith(f['label'])),None)
        return failure(e,'method',field)
    try:
        if x.assembly is None:raise Missing('Контекст узла не задан')
        check_context(x.assembly,x.bearing,c,s.model_copy(update={'params':p}),require,Missing)
        full_precheck(x,c,p,{'notes':[]},require,Missing)
        check_zones(c,p,x.assembly,x.grease.density,require,Missing)
    except (Missing,Domain) as e:return failure(e,'grease' if str(e).startswith('NSK:') else 'node',None if str(e).startswith('NSK:') else assembly_field(str(e)))
    if s.id in ('T-NKE-LIFE','T-NKE-INITIAL'):
        try:
            require(p['series'].split(':')[0]==x.bearing.family,'Серия не соответствует типу')
            check_series(x.bearing.designation,x.bearing.family,p['series'],require,Missing)
        except (Missing,Domain) as e:return failure(e,'method','series')
        try:
            if s.id=='T-NKE-LIFE':require(x.temperature_c<=70,'Базовая оценка только при T≤70°C')
            elif x.temperature_c>70:check_mineral(x.grease.base_oil,require,Missing)
        except (Missing,Domain) as e:return failure(e,'grease','Рабочая T, °C' if s.id=='T-NKE-LIFE' else 'Базовое масло')
    if not s.conditions_confirmed and c['review']!='analytical':
        return status('missing','Подтвердите применимость исходной методики к сценарию','method','confirmation')
    return status('known','Известные общие условия и поля пройдены; специальные ограничения проверяет расчёт')

def method_preview(data):
    draft=DraftInput.model_validate(data)
    selections={s.id:s for s in draft.methods};base_error=None;x=None
    try:
        common=draft.model_dump(mode='json')
        common['methods']=[dict(id='Q-FILL',params={},conditions_confirmed=False)]
        x=MultiInput.model_validate(common)
    except ValidationError as e:base_error=common_failure(e,draft)
    checks={}
    for mid,c in METHODS.items():
        if c['review']=='blocked_source':
            checks[mid]=status('blocked','Первоисточник не подтверждён; вычисление заблокировано')
        elif base_error:checks[mid]=base_error
        else:
            local=selections.get(mid)
            s=Selection.model_validate(local.model_dump(mode='json')) if local else Selection(id=mid,params={f['key']:f['default'] for f in c['fields']},conditions_confirmed=False)
            checks[mid]=preview_one(x,c,s)
    expected=None
    for key in NKE_SERIES:
        try:
            expected=check_series(draft.bearing.designation,draft.bearing.family,key,require,Missing)
            break
        except (Missing,Domain):pass
    rows=[dict(key=key,family=key.split(':')[0],series=key.split(':')[1],a=v[0],b=v[1]) for key,v in NKE_SERIES.items()]
    return dict(checks=checks,nke_rows=rows,nke_expected=expected,scope='common_only',approved=False)
