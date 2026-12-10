"""Conservative NKE fifth-edition table 9.5 designation/domain checks.

Recognize only explicit conventional basic designation shapes. This is not
an OEM catalogue decoder: ambiguous, inch, special and proprietary codes
are not silently assigned coefficients. Original calculation revisions
must never call these new guards.
"""
import re
from typing import Literal
from pydantic import Field
from .units import StrictModel

# The selected family is part of the row key, not inferred from a substring.
# Basic designation followed by ordinary letter/space/slash/hyphen suffix.
ROWS={
 'ball:160/60/62':r'(?:160|60|62)[0-9]{2}',
 'ball:63':r'63[0-9]{2}',
 'ball:64':r'64[0-9]{2}',
 'angular:72 B':r'72[0-9]{2}\s*B',
 'angular:73 B/32/33':r'(?:73[0-9]{2}\s*B|3[23][0-9]{2})',
 'angular:QJ2':r'QJ\s*2[0-9]{2}',
 'angular:QJ3':r'QJ\s*3[0-9]{2}',
 'self_aligning:12/22':r'(?:12|22)[0-9]{2}',
 'self_aligning:13/23':r'(?:13|23)[0-9]{2}',
 'cylindrical:N10/N2/N2E':r'N(?:UP|U|J|F)?\s*(?:10|2)[0-9]{2}',
 'cylindrical:N3/N3E':r'N(?:UP|U|J|F)?\s*3[0-9]{2}',
 'cylindrical:N4':r'N(?:UP|U|J|F)?\s*4[0-9]{2}',
 'tapered:302/320/322':r'(?:302|320|322)[0-9]{2}',
 'tapered:303/313':r'(?:303|313)[0-9]{2}',
 'tapered:323':r'323[0-9]{2}',
 'spherical:222':r'222[0-9]{2}',
 'spherical:223':r'223[0-9]{2}',
}
# A suffix cannot begin with a digit. In particular 222200 must not be
# mistaken for 22220. Full designation remains stored and user-confirmed.
SUFFIX=r'(?:[A-Z][A-Z0-9 ./+-]*|[ /-][A-Z][A-Z0-9 ./+-]*)?'
MINERAL={'минеральное','минеральное масло','минеральное базовое масло','mineral','mineral oil','mineral base oil','mineralöl'}

def series_candidates(designation,family):
    """Single classifier for both the existing report guard and the UI hint."""
    value=designation.strip().upper()
    return [row for row,pattern in ROWS.items()
            if row.split(':')[0]==family and re.fullmatch(pattern+SUFFIX,value)]

class SeriesHintRequest(StrictModel):
    designation:str=Field(min_length=1,max_length=100)
    family:Literal['ball','angular','self_aligning','cylindrical','spherical','tapered','needle','thrust']

def suggest_series(data):
    q=SeriesHintRequest.model_validate(data)
    candidates=series_candidates(q.designation,q.family)
    return dict(status='matched' if len(candidates)==1 else 'ambiguous' if candidates else 'unrecognized',
                candidates=candidates,designation=q.designation,family=q.family,
                scope='designation_hint_only',applicability_verified=False,production_approved=False)

def check_series(designation,family,selected,require,Missing):
    candidates=series_candidates(designation,family)
    if not candidates:raise Missing('NKE: точная серия обозначения не распознана по таблице 9.5; нужен стандартный основной код и подтверждение исполнения')
    require(len(candidates)==1 and selected==candidates[0],
            'NKE: выбранная строка таблицы 9.5 не соответствует обозначению ('+', '.join(candidates)+')')
    return candidates[0]

def check_mineral(base_oil,require,Missing):
    v=' '.join(base_oil.casefold().split())
    if v in MINERAL:return
    if any(s in v for s in ('синтет','synthetic','pao','пао','ester','эстер','silicone','силикон','pag','паг')):
        require(False,'NKE: температурное правило выше 70°C не подтверждено для неминеральной основы')
    raise Missing('NKE: выше 70°C нужна подтверждённая минеральная основа по паспорту смазки')

def check_displacement(assembly,p,require,Missing):
    if assembly.family=='unknown':raise Missing('NKE: уточните тип узла и способ вытеснения')
    if p['displacement']=='outlet':
        if assembly.family!='bare':
            state=assembly.state('escape')
            require(None if state=='unknown' else state=='installed','NKE: подтверждённый действующий отвод старой смазки')
    else:
        require(assembly.family!='bare','NKE: приёмная полость требует корпус')
        if assembly.housing_volume is None:raise Missing('NKE: укажите свободный объём приёмной полости корпуса')
        require(assembly.housing_volume>0,'NKE: отсутствует свободный объём приёмной полости')
    # The reference documents a real procedure/capacity. G1 is never a
    # volume source, and the above check is not a pressure/flow simulation.
