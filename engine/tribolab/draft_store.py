"""Editable draft recovery; separate from immutable calculation/passport stores.

The draft contract permits incomplete and domain-invalid *finite* form inputs.
It validates their shape, never invokes make_report and never grants approval.
No user-controlled filesystem paths. All changes to the recovery row are CAS
transactions; named checkpoints are append-only and separately portable.
"""
from contextlib import contextmanager
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
import sqlite3
from typing import Annotated, Literal
from uuid import UUID, uuid4
from pydantic import Field, model_validator
from .units import StrictModel
from .protocol import canonical, parse
from .stand import _same_json

SCHEMA='tribolab-draft/1'
MAX_DRAFT=256*1024
MAX_CHECKPOINTS=100
DRAFT_METHODS=frozenset(('draft.recovery.get','draft.recovery.put','draft.list','draft.checkpoint','draft.load','draft.pack','draft.import'))
Text=Annotated[str,Field(max_length=4096)]
Short=Annotated[str,Field(max_length=100)]
Key=Annotated[str,Field(min_length=1,max_length=100)]
Param=float|Text|None
Tri=bool|None

class DraftBearing(StrictModel):
    designation:Short
    family:Literal['','ball','angular','self_aligning','cylindrical','spherical','tapered','needle','thrust']
    bore_mm:float|None
    outer_mm:float|None
    width_mm:float|None
    width_kind:Literal['B','T','H']
    construction:Literal['open','sealed','unknown']
    serviceable:Tri
    side:Tri
    ring:Tri
    metal_cage:Tri
    housing_applicable:Tri
    single_row_deep_groove:Tri
    reference:Text

class DraftGrease(StrictModel):
    name:Short
    nlgi:Literal['000','00','0','1','2','3','4','5','6','1-2','2-3']|None
    penetration:float|None
    penetration_min:float|None=None
    penetration_max:float|None=None
    penetration_standard:Text=''
    density:float|None
    base_oil:Text
    thickener:Text
    nu40:float|None
    nu100:float|None
    t_min:float|None
    t_max:float|None
    reference:Text

class DraftBearingRef(StrictModel):
    designation:Short
    family:Short
    bore_mm:float
    outer_mm:float
    width_mm:float

class DraftPort(StrictModel):
    state:Literal['unknown','installed','plugged','prepared','not_present']
    reference:Text
    position_mm:list[float]|None=Field(default=None,min_length=3,max_length=3)
    axis:list[float]|None=Field(default=None,min_length=3,max_length=3)

class DraftAssembly(StrictModel):
    family:Literal['unknown','bare','split','pillow','flange2','flange4','take_up','machine']
    designation:Short
    bearing_ref:DraftBearingRef|None
    reference:Text
    origin:Literal['unknown','assumed','user','manufacturer','measured']
    seal:Literal['none','contact','labyrinth','unknown']
    end_cover:Literal['none','left','right','unknown']
    preferred_route:Literal['side_left','side_right','ring','unknown']
    seal_zone:Literal['seal_left','seal_right','unknown']
    ports:dict[Literal['side_left','side_right','ring','seal_left','seal_right','escape'],DraftPort]=Field(max_length=6)
    bearing_volume:float|None
    housing_left_volume:float|None
    housing_right_volume:float|None
    seal_left_volume:float|None
    seal_right_volume:float|None

class DraftSelection(StrictModel):
    id:Annotated[str,Field(min_length=1,max_length=64)]
    params:dict[Key,Param]=Field(max_length=128)
    conditions_confirmed:bool

class DraftInput(StrictModel):
    bearing:DraftBearing
    grease:DraftGrease
    rpm:float|None
    temperature_c:float|None
    same_grease:Tri
    grease_compatible:Tri
    methods:list[DraftSelection]=Field(max_length=64)
    assembly:DraftAssembly|None=None
    @model_validator(mode='after')
    def unique(self):
        if len({s.id for s in self.methods})!=len(self.methods):raise ValueError('Duplicate method in draft')
        return self

class DraftPayload(StrictModel):
    version:Literal[1]
    name:Annotated[str,Field(max_length=200)]
    operation:Literal['','initial','relube','renewal','interval','life','auto']
    input:DraftInput
    # Optional UI flags, not method selections or calculation authorization.
    comparison_ids:list[Annotated[str,Field(min_length=1,max_length=64)]]=Field(default_factory=list,max_length=100)
    @model_validator(mode='after')
    def unique_comparison(self):
        if len(set(self.comparison_ids))!=len(self.comparison_ids):raise ValueError('Duplicate comparison ID in draft')
        return self

class RecoveryWrite(StrictModel):
    expected_sha256:Annotated[str,Field(pattern=r'^[0-9a-f]{64}$')]|None
    draft:DraftPayload

class DraftId(StrictModel):
    id:str

class DraftImport(StrictModel):
    raw:str=Field(max_length=MAX_DRAFT)

def normalized_draft(draft:DraftPayload):
    data=draft.model_dump(mode='json')
    # Preserve the exact canonical body/hash of all existing v1 drafts.
    if not data['comparison_ids']:data.pop('comparison_ids')
    # Never persist an authorization to calculate, irrespective of revision.
    data['input']['same_grease']=None
    data['input']['grease_compatible']=None
    for s in data['input']['methods']:s['conditions_confirmed']=False
    body=canonical(data)
    if len(body)>MAX_DRAFT-256:raise ValueError('Черновик превышает 256 КиБ; сохранённые данные не изменены')
    return data

def pack_draft(draft:DraftPayload):
    body=dict(schema=SCHEMA,draft=normalized_draft(draft))
    return {**body,'sha256':sha256(canonical(body)).hexdigest()}

def import_draft(request:DraftImport):
    raw=request.raw.encode('utf-8')
    if len(raw)>MAX_DRAFT:raise ValueError('Файл черновика превышает 256 КиБ')
    obj=parse(raw)
    if not isinstance(obj,dict) or obj.get('schema')!=SCHEMA or set(obj)!={'schema','draft','sha256'}:raise ValueError('Неизвестный формат черновика')
    expected=pack_draft(DraftPayload.model_validate(obj['draft']))
    if not _same_json(expected,obj):raise ValueError('Черновик изменён или повреждён; SHA-256 не совпадает')
    return expected

class DraftStore:
    def __init__(self,path):
        self.path=Path(path).resolve();self.path.parent.mkdir(parents=True,exist_ok=True)
        with self.connect() as c:
            c.execute('BEGIN IMMEDIATE')
            v=c.execute('PRAGMA user_version').fetchone()[0]
            if v==0:
                c.execute('CREATE TABLE IF NOT EXISTS drafts(id TEXT PRIMARY KEY, updated TEXT NOT NULL, digest TEXT NOT NULL, payload TEXT NOT NULL)')
                c.execute('PRAGMA user_version=1')
            elif v!=1:raise ValueError('Unsupported draft DB version')
    @contextmanager
    def connect(self):
        c=sqlite3.connect(self.path,timeout=5);c.row_factory=sqlite3.Row
        try:
            with c:yield c
        finally:c.close()
    @staticmethod
    def checked(row):
        if row is None:return None
        obj=parse(row['payload'].encode('utf-8'))
        packed=pack_draft(DraftPayload.model_validate(obj))
        if packed['sha256']!=row['digest'] or not _same_json(obj,packed['draft']):raise ValueError('Повреждённая запись черновика; не перезаписывать')
        return dict(id=row['id'],updated=row['updated'],**packed)
    def recovery(self):
        with self.connect() as c:
            return dict(entry=self.checked(c.execute("SELECT * FROM drafts WHERE id='active'").fetchone()))
    def put(self,p:RecoveryWrite):
        packed=pack_draft(p.draft)
        with self.connect() as c:
            c.execute('BEGIN IMMEDIATE')
            old=self.checked(c.execute("SELECT * FROM drafts WHERE id='active'").fetchone())
            if (old['sha256'] if old else None)!=p.expected_sha256:
                raise ValueError('Черновик изменён другим экземпляром. Сначала сохраните отдельную копию и загрузите восстановление.')
            if old and old['sha256']==packed['sha256']:return old
            updated=datetime.now(timezone.utc).isoformat()
            c.execute('INSERT INTO drafts VALUES(?,?,?,?) ON CONFLICT(id) DO UPDATE SET updated=excluded.updated,digest=excluded.digest,payload=excluded.payload',
                      ('active',updated,packed['sha256'],canonical(packed['draft']).decode()))
            return dict(id='active',updated=updated,**packed)
    def checkpoint(self,p:DraftPayload):
        packed=pack_draft(p)
        if not p.name.strip():raise ValueError('Укажите название черновика')
        with self.connect() as c:
            c.execute('BEGIN IMMEDIATE')
            if c.execute("SELECT count(*) FROM drafts WHERE id!='active'").fetchone()[0]>=MAX_CHECKPOINTS:
                raise ValueError('Достигнут предел 100 контрольных копий; экспортируйте их перед очисткой в будущей версии')
            id=str(uuid4());updated=datetime.now(timezone.utc).isoformat()
            c.execute('INSERT INTO drafts VALUES(?,?,?,?)',(id,updated,packed['sha256'],canonical(packed['draft']).decode()))
            return dict(id=id,updated=updated,**packed)
    def list(self):
        with self.connect() as c:
            rows=c.execute("SELECT * FROM drafts WHERE id!='active' ORDER BY updated DESC,id LIMIT 101").fetchall()
            if len(rows)>MAX_CHECKPOINTS:raise ValueError('Draft checkpoint limit exceeded')
            entries=[self.checked(row) for row in rows]
            return [dict(id=e['id'],name=e['draft']['name'],operation=e['draft']['operation'],updated=e['updated'],sha256=e['sha256']) for e in entries]
    def load(self,p:DraftId):
        id=str(UUID(p.id))
        with self.connect() as c:
            row=c.execute('SELECT * FROM drafts WHERE id=?',(id,)).fetchone()
            if row is None:raise KeyError(id)
            return self.checked(row)
    def dispatch(self,method,p):
        if method in ('draft.recovery.get','draft.list'):
            if p:raise ValueError('This operation accepts no parameters')
            return self.recovery() if method=='draft.recovery.get' else self.list()
        if method=='draft.recovery.put':return self.put(RecoveryWrite.model_validate(p))
        if method=='draft.checkpoint':return self.checkpoint(DraftPayload.model_validate(p))
        if method=='draft.load':return self.load(DraftId.model_validate(p))
        if method=='draft.pack':return pack_draft(DraftPayload.model_validate(p))
        if method=='draft.import':return import_draft(DraftImport.model_validate(p))
        raise ValueError('Unsupported draft operation')
