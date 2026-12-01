from copy import deepcopy
import json
from hashlib import sha256
from pathlib import Path
import pytest
from tribolab.project_bundle import ProjectPack,ProjectImport,pack_project,open_project
from tribolab.protocol import canonical
from tribolab.stand import StandInput,make_stand
from tribolab.desktop import DesktopService
from tribolab.workspace import sweep,calendar
from test_workspace import report,request,plan_request,PLAN

def payload():
    base=report('T-NKE-LIFE',{'series':'spherical:222'})
    other=report('PLAN-WORK',PLAN)
    old=json.loads((Path(__file__).parent/'fixtures/p2_dev3_reference.json').read_text(encoding='utf-8'))
    return dict(current=base,A=old,B=other,stand=make_stand(StandInput()),
                sweep=sweep(request(base)),calendar=None)

def test_full_active_bundle_old_revision_and_no_database_writes(tmp_path):
    svc=DesktopService(tmp_path)
    p=payload()
    bundle=svc.dispatch('project.pack',p)
    assert svc.dispatch('project.import',{'raw':canonical(bundle).decode()})==bundle
    for k in p:assert bundle[k]==p[k]
    assert not svc.engineering.list() and not svc.stand.list()
    assert bundle['A']['sha256']==p['A']['sha256']

def test_bundle_calendar_and_optional_slots():
    base=report('PLAN-WORK',PLAN)
    p=dict(current=base,A=None,B=None,stand=None,sweep=None,calendar=calendar(plan_request(base)))
    bundle=pack_project(ProjectPack.model_validate(p))
    assert open_project(ProjectImport(raw=canonical(bundle).decode()))==bundle
    with pytest.raises(ValueError):pack_project(ProjectPack.model_validate({**p,'current':None}))
    with pytest.raises(ValueError):pack_project(ProjectPack.model_validate({**p,'calendar':None,'current':None}))

def test_bundle_rejects_tamper_even_with_recomputed_outer_hash():
    bundle=pack_project(ProjectPack.model_validate(payload()))
    for mutate in ('value','study','approved','schema','extra'):
        bad=deepcopy(bundle)
        if mutate=='value':bad['A']['results'][0]['value']=999
        if mutate=='study':bad['sweep']['points'][2]['report']['results'][0]['value']=999
        if mutate=='approved':bad['approved']=True
        if mutate=='schema':bad['schema']='tribolab-project/99'
        if mutate=='extra':bad['unknown']='unexpected'
        bad['sha256']=sha256(canonical({k:v for k,v in bad.items() if k!='sha256'})).hexdigest()
        with pytest.raises(ValueError):open_project(ProjectImport(raw=canonical(bad).decode()))
    with pytest.raises(ValueError):open_project(ProjectImport(raw='{"schema":1,"schema":2}'))

def test_bundle_refuses_wrong_base():
    p=payload();p['current']=p['B']
    with pytest.raises(ValueError):pack_project(ProjectPack.model_validate(p))
