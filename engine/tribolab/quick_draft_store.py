"""Separate quick calculator recovery, with exact CAS. Optional arithmetic snapshots; no reports or approvals."""
from datetime import datetime, timezone
from hashlib import sha256
from typing import Annotated, Literal
from pydantic import Field, model_validator, ConfigDict
from .draft_store import DraftStore, DraftGrease, DraftAssembly, Key, Param, Text, MAX_DRAFT
from .units import StrictModel
from .protocol import canonical, parse
from .stand import _same_json
from .quick_methods import SHARED_FIELDS
from .multicalc import METHODS

SCHEMA='tribolab-quick-draft/1'
QUICK_DRAFT_METHODS=frozenset(('quick.draft.recovery.get','quick.draft.recovery.put','quick.draft.pack'))
MethodId=Annotated[str,Field(min_length=1,max_length=64)]
Values=Annotated[dict[Key,Param],Field(max_length=128)]

class QuantitySnapshot(StrictModel):
    value:float
    unit:Text
    operation:Text
    scope:Text
    housing_fill_percent:float|None=None

class ReferenceSnapshot(StrictModel):
    # Project the public ReferenceRow contract; no extra fields enter recovery.
    model_config=ConfigDict(extra='ignore')
    id:Text
    kind:Literal['bearing','insert','unit','housing']
    manufacturer:Text
    designation:Text
    family:Text
    dimensions_mm:dict[Key,float]=Field(max_length=128)
    width_kind:Text|None=None
    mass_kg:float|None=None
    insert_mass_kg:float|None=None
    unit_mass_kg:float|None=None
    dynamic_kn:float|None=None
    static_kn:float|None=None
    grease_limit_rpm:float|None=None
    oil_limit_rpm:float|None=None
    mechanical_limit_rpm:float|None=None
    reference_rpm:float|None=None
    construction:Text|None=None
    metal_cage:bool|None=None
    insert_designation:Text|None=None
    adapter:Text|None=None
    housing_style:Text|None=None
    source_url:Text
    source_locator:Text
    source_level:Text
    checked:Text|None=None
    note:Text|None=None
    manual_url:Text|None=None
    quantities:list[QuantitySnapshot]|None=Field(default=None,max_length=128)
    user_assembly:DraftAssembly|None=None

class QuickFitConditions(StrictModel):
    construction:Literal['unknown','open','sealed','shielded']
    serviceable:Literal['unknown','yes','no']
    route:Literal['unknown','side','ring','other']
    metalCage:Literal['unknown','yes','no']

class ManualDgbb(StrictModel):
    confirmed:bool
    brand:Literal['','Timken','SKF','other']

class QuickSavedResult(StrictModel):
    revision:Text
    shared:Values
    params:Values
    value:float=Field(ge=0,allow_inf_nan=False)
    unit:Text
    context:Annotated[str,Field(max_length=8192)]
    step:bool
    reason:Text|None=None

class QuickDraft(StrictModel):
    version:Literal[1]
    id:MethodId
    shared:Values
    local:dict[MethodId,Values]=Field(max_length=100)
    origins:dict[MethodId,dict[Key,Text]]=Field(max_length=100)
    greaseProfile:DraftGrease|None
    selectedBearing:ReferenceSnapshot|None
    selectedHousing:ReferenceSnapshot|None
    node:Literal['bare','split','insert','multi','machine','custom']
    housing:Literal['bare','split','pillow','flange2','flange4','take_up','machine','unknown']
    manualName:Text
    housingName:Text
    axialWidth:float|None
    marked:list[MethodId]=Field(max_length=100)
    # Optional for backwards-compatible recovery of existing quick draft digests.
    fitConditions:QuickFitConditions|None=None
    manualDgbb:ManualDgbb|None=None
    savedResults:dict[MethodId,QuickSavedResult]|None=Field(default=None,max_length=100)

    @model_validator(mode='after')
    def known_keys(self):
        if set(self.shared)-set(SHARED_FIELDS):raise ValueError('Unknown quick shared field')
        ids={self.id,*self.local,*self.origins,*self.marked,*(self.savedResults or {})}
        if ids-set(METHODS):raise ValueError('Unknown quick method')
        if len(set(self.marked))!=len(self.marked):raise ValueError('Duplicate comparison method')
        if set(self.savedResults or {})-set([self.id,*self.marked]):raise ValueError('Quick result outside saved selection')
        if any(set(r.shared)-set(SHARED_FIELDS) for r in (self.savedResults or {}).values()):raise ValueError('Unknown quick result shared field')
        return self

class RecoveryWrite(StrictModel):
    expected_sha256:Annotated[str,Field(pattern=r'^[0-9a-f]{64}$')]|None
    draft:QuickDraft

def pack_quick(draft:QuickDraft):
    # Absence of optional catalogue properties is preserved.
    body=dict(schema=SCHEMA,draft=draft.model_dump(mode='json',exclude_unset=True))
    raw=canonical(body)
    if len(raw)>MAX_DRAFT-256:raise ValueError('Быстрый черновик превышает 256 КиБ')
    return {**body,'sha256':sha256(raw).hexdigest()}

class QuickDraftStore(DraftStore):
    # Dedicated DB path. No access to full draft checkpoints or passport archive.
    @staticmethod
    def checked(row):
        if row is None:return None
        obj=parse(row['payload'].encode('utf-8'))
        packed=pack_quick(QuickDraft.model_validate(obj))
        if packed['sha256']!=row['digest'] or not _same_json(obj,packed['draft']):
            raise ValueError('Повреждённая запись быстрого черновика; не перезаписывать')
        return dict(id=row['id'],updated=row['updated'],**packed)

    def put(self,p:RecoveryWrite):
        packed=pack_quick(p.draft)
        with self.connect() as c:
            c.execute('BEGIN IMMEDIATE')
            old=self.checked(c.execute("SELECT * FROM drafts WHERE id='active'").fetchone())
            if (old['sha256'] if old else None)!=p.expected_sha256:
                raise ValueError('Черновик изменён другим экземпляром. Сначала загрузите сохранённое восстановление.')
            if old and old['sha256']==packed['sha256']:return old
            updated=datetime.now(timezone.utc).isoformat()
            c.execute('INSERT INTO drafts VALUES(?,?,?,?) ON CONFLICT(id) DO UPDATE SET updated=excluded.updated,digest=excluded.digest,payload=excluded.payload',
                      ('active',updated,packed['sha256'],canonical(packed['draft']).decode()))
            return dict(id='active',updated=updated,**packed)

    def dispatch(self,method,p):
        if method=='quick.draft.recovery.get':
            if p:raise ValueError('This operation accepts no parameters')
            return self.recovery()
        if method=='quick.draft.recovery.put':return self.put(RecoveryWrite.model_validate(p))
        if method=='quick.draft.pack':return pack_quick(QuickDraft.model_validate(p))
        raise ValueError('Unsupported quick draft operation')
