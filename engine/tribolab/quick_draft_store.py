"""Separate quick calculator recovery, with exact CAS. Optional arithmetic snapshots; no reports or approvals."""
from datetime import datetime, timezone
from hashlib import sha256
from typing import Annotated, Literal
from pydantic import Field, model_validator, ConfigDict
from .draft_store import DraftStore, DraftGrease, DraftAssembly, Key, Param, Text, MAX_DRAFT
from .units import StrictModel
from .protocol import canonical, parse
from .stand import _same_json
from .quick_methods import SHARED_FIELDS, quick_spec, calculate_quick
from .multicalc import METHODS

SCHEMA='tribolab-quick-draft/1'
QUICK_DRAFT_METHODS=frozenset(('quick.draft.recovery.get','quick.draft.recovery.put','quick.draft.pack','quick.draft.planning.preview'))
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

# These are source intentions, not saved results or permissions to apply them.
# The immutable report/backup schemas do not use these models.
PLAN_SOURCES={
    'Q-SKF-SIDE':('dose','relube_mass','open:side','g'),
    'Q-SKF-RING':('dose','relube_mass','open:ring','g'),
    'T-SKF':('interval','relube_interval','interval:open:manual','h'),
    'T-SKF-CHECKED':('interval','relube_interval','T-SKF-CHECKED','h'),
}
Digest=Annotated[str,Field(pattern=r'^[0-9a-f]{64}$')]

class PlanningReferenceSnapshot(ReferenceSnapshot):
    # The new context must not silently discard unknown reference fields.
    model_config=ConfigDict(extra='forbid')

class PlanningContext(StrictModel):
    # The same stable physical context as the quick draft, without its UI
    # selection, comparison marks, arithmetic caches or session revision.
    shared:Values
    greaseProfile:DraftGrease|None
    selectedBearing:PlanningReferenceSnapshot|None
    selectedHousing:PlanningReferenceSnapshot|None
    node:Literal['bare','split','insert','multi','machine','custom']
    housing:Literal['bare','split','pillow','flange2','flange4','take_up','machine','unknown']
    manualName:Text
    housingName:Text
    axialWidth:float|None
    fitConditions:QuickFitConditions
    manualDgbb:ManualDgbb

    @model_validator(mode='after')
    def known_fields(self):
        if set(self.shared)-set(SHARED_FIELDS):raise ValueError('Unknown planning context field')
        return self

class PlanningCatalogueIdentity(StrictModel):
    # Claims to compare against live exact catalogue revisions in the UI.
    # The arithmetic preview does not certify these fingerprints.
    node_revision:Digest
    grease_revision:Digest

class PlanningIntent(StrictModel):
    mid:Literal['Q-SKF-SIDE','Q-SKF-RING','T-SKF','T-SKF-CHECKED']
    revision:Annotated[str,Field(min_length=1,max_length=128)]
    kind:Literal['relube_mass','relube_interval']
    basis:Literal['open:side','open:ring','interval:open:manual','T-SKF-CHECKED']
    unit:Literal['g','h']
    value:float=Field(gt=0,allow_inf_nan=False)
    shared:Values
    params:Values
    origins:dict[Key,Text]=Field(max_length=128)
    source_url:Text|None
    source_location:Text
    context:PlanningContext
    catalogue:PlanningCatalogueIdentity

    @model_validator(mode='after')
    def source_contract(self):
        _,kind,basis,unit=PLAN_SOURCES[self.mid]
        if (self.kind,self.basis,self.unit)!=(kind,basis,unit):raise ValueError('Wrong planning source operation or unit')
        if set(self.shared)-set(SHARED_FIELDS):raise ValueError('Unknown planning source shared field')
        return self

class PlanningIntents(StrictModel):
    version:Literal[1]
    dose:PlanningIntent|None=None
    interval:PlanningIntent|None=None

    @model_validator(mode='after')
    def slots(self):
        for key in ('dose','interval'):
            intent=getattr(self,key)
            if intent is not None and PLAN_SOURCES[intent.mid][0]!=key:raise ValueError('Wrong planning source slot')
        return self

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
    planningIntents:PlanningIntents|None=None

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

class PlanningPreviewRequest(StrictModel):
    expected_sha256:Digest
    current:QuickDraft


def planning_context(draft):
    # Preserve optional-field presence and numeric equality as in quick.pack.
    raw=draft.model_dump(mode='json',exclude_unset=True)
    return PlanningContext.model_validate({k:raw[k] for k in PlanningContext.model_fields if k in raw})


def planning_source_shared(mid,context,spec):
    shared={f['key']:context.shared.get(f['key']) for f in spec['shared'] if f.get('when')!='hot' or (context.shared.get('temperature_c') is not None and isinstance(context.shared['temperature_c'],(int,float)) and context.shared['temperature_c']>70)}
    # SKF 17000/1 EN B.4: use the full axial T/H for these two replenishment cards.
    # Do not recover a legacy B-based intention or use B when axialWidth is unknown.
    if mid in ('Q-SKF-SIDE','Q-SKF-RING') and context.shared.get('family') in ('tapered','thrust'):
        shared['width_mm']=context.axialWidth
    return shared


def check_planning_intent(intent,current):
    """Recompute one source. Never return an active link or a passport."""
    def unavailable(state,reason):
        return dict(state=state,reason=reason,mid=intent.mid if intent else None,value=None)
    if intent is None:return unavailable('absent','no_intent')
    card=METHODS.get(intent.mid)
    if not card or any(card.get(k)!=getattr(intent,k) for k in ('revision','kind','basis','unit','source_url','source_location')):
        return unavailable('stale','source_revision_or_metadata')
    spec=quick_spec(card)
    if not spec['enabled'] or spec['scope_info']['object']!='bearing':return unavailable('stale','source_scope')
    try:context=planning_context(current)
    except ValueError:return unavailable('missing','context_incomplete')
    if not _same_json(context.model_dump(mode='json',exclude_unset=True),intent.context.model_dump(mode='json',exclude_unset=True)):
        return unavailable('stale','context_changed')
    fit=context.fitConditions; bearing=context.selectedBearing; grease=context.greaseProfile
    if not (bearing.designation if bearing else context.manualName).strip() or grease is None or not grease.name.strip():
        return unavailable('missing','identity_incomplete')
    if context.node not in ('bare','split') or fit.construction in ('sealed','shielded') or fit.serviceable=='no' or fit.route=='other' or (bearing and bearing.construction in ('sealed','shielded')):
        return unavailable('stale','incompatible_identity')
    route={'Q-SKF-SIDE':'side','Q-SKF-RING':'ring'}.get(intent.mid)
    if route and fit.route not in ('unknown',route):return unavailable('stale','route_conflict')
    # Identical projection to the supported source cards in the quick UI;
    # parameters are not recovered from a dependent saved result.
    shared=planning_source_shared(intent.mid,context,spec)
    local=current.local.get(intent.mid,{})
    params={f['key']:f.get('min') if f['type']=='number' and f.get('min')==f.get('max') else local.get(f['key']) for f in spec['local']}
    request=dict(shared=shared,params=params)
    if not _same_json(request,dict(shared=intent.shared,params=intent.params)) or not _same_json(current.origins.get(intent.mid,{}),intent.origins):
        return unavailable('stale','source_inputs_or_origins_changed')
    exact=bool(bearing and bearing.manufacturer.strip() and bearing.source_url.strip() and bearing.source_locator.strip())
    limits=[v for v in (bearing.grease_limit_rpm,bearing.mechanical_limit_rpm) if v is not None and 0<v<=1e7] if exact else []
    physical=dict(node=context.node,designation=bearing.designation if bearing else context.manualName,family=context.shared.get('family') or '',construction=fit.construction,base_oil=grease.base_oil,metal_cage={'yes':True,'no':False}.get(fit.metalCage),speed_limit=min(limits) if limits else None)
    try:result=calculate_quick(dict(id=intent.mid,context=physical,**request))
    except (ValueError,TypeError,OverflowError):return unavailable('missing','recalculation_rejected')
    if result.get('status')!='arithmetic':return unavailable('missing','recalculation_unavailable')
    if (result.get('method_id')!=intent.mid or result.get('scope')!='formula_only' or
        any(result.get(k) is not False for k in ('production_approved','applicability_verified','report_compatible')) or
        any(result.get(k)!=getattr(intent,k) for k in ('kind','basis','unit','source_url','source_location')) or
        not _same_json(result.get('value'),intent.value) or not _same_json(result.get('input'),request)):
        return unavailable('stale','recalculation_mismatch')
    return dict(state='arithmetic_match',reason='catalogue_and_explicit_confirmation_required',mid=intent.mid,
                revision=intent.revision,kind=intent.kind,basis=intent.basis,unit=intent.unit,value=result['value'],
                input=result['input'],origins=intent.origins,catalogue=intent.catalogue.model_dump(mode='json'))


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
        if method=='quick.draft.planning.preview':
            request=PlanningPreviewRequest.model_validate(p)
            entry=self.recovery()['entry']
            if entry is None or entry['sha256']!=request.expected_sha256:
                raise ValueError('Быстрый черновик изменён; сначала загрузите сохранённую редакцию.')
            intents=QuickDraft.model_validate(entry['draft']).planningIntents
            return dict(scope='planning_intent_arithmetic_check_only',source_sha256=entry['sha256'],
                        catalogue_verified=False,links_activated=False,production_approved=False,
                        applicability_verified=False,report_compatible=False,
                        checks={key:check_planning_intent(getattr(intents,key) if intents else None,request.current)
                                for key in ('dose','interval')})
        raise ValueError('Unsupported quick draft operation')
