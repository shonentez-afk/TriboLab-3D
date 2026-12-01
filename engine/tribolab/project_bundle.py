"""Portable verified active workspace, not a database backup.
No writes or file paths are accepted. Old reports retain original revisions.
"""
from hashlib import sha256
from .units import StrictModel
from .protocol import canonical,parse
from .stand import check_stand,_same_json
from .multicalc import verify_report
from .workspace import StudyImport,import_study
from pydantic import Field

SCHEMA='tribolab-project/1'
# JSON embedded in a JSONL request must also fit the 1 MiB transport.
MAX_PROJECT=400*1024

class ProjectPack(StrictModel):
    current:dict|None
    A:dict|None
    B:dict|None
    stand:dict|None
    sweep:dict|None
    calendar:dict|None

class ProjectImport(StrictModel):
    raw:str=Field(max_length=MAX_PROJECT)

def pack_project(p:ProjectPack):
    current,A,B=(verify_report(v) if v is not None else None for v in (p.current,p.A,p.B))
    stand=check_stand(p.stand) if p.stand is not None else None
    if not any(v is not None for v in (current,A,B,stand)):raise ValueError('Нет проверенных снимков для переноса')
    def checked(study,schema):
        if study is None:return None
        if current is None or study.get('schema')!=schema:raise ValueError('Исследование требует своего текущего паспорта и правильного типа')
        return import_study(StudyImport(report=current,raw=canonical(study).decode()))
    payload=dict(schema=SCHEMA,current=current,A=A,B=B,stand=stand,
                 sweep=checked(p.sweep,'tribolab-sweep/1'),calendar=checked(p.calendar,'tribolab-calendar/1'),
                 approved=False)
    raw=canonical(payload)
    if len(raw)>MAX_PROJECT-128:raise ValueError('Пакет превышает 400 КиБ; экспортируйте паспорта и исследования отдельно')
    return {**payload,'sha256':sha256(raw).hexdigest()}

def open_project(p:ProjectImport):
    raw=p.raw.encode('utf-8')
    if len(raw)>MAX_PROJECT:raise ValueError('Пакет превышает 400 КиБ')
    obj=parse(raw)
    if not isinstance(obj,dict) or obj.get('schema')!=SCHEMA:raise ValueError('Неизвестный формат пакета проекта')
    fields={k:v for k,v in obj.items() if k not in ('schema','approved','sha256')}
    expected=pack_project(ProjectPack.model_validate(fields))
    if not _same_json(obj,expected):raise ValueError('Пакет проекта изменён или повреждён')
    return expected
