"""Persistence contract only; no production norms or automatic activation."""
from copy import deepcopy
import pytest
from tribolab.desktop import DesktopService
from tribolab.protocol import canonical
from tribolab.quick_draft_store import QuickDraft, pack_quick, planning_context


def rpc(service,method,params=None,ok=True):
    response=service.handle(canonical(dict(protocol=1,request_id='planning-qa',method=method,params=params or {})))
    assert response['ok'] is ok,response
    return response['result'] if ok else response['error']


def draft_for(service):
    grease=next(g for g in rpc(service,'catalog.list')['grease'] if g['name']=='Shell Gadus S2 V220 2')
    return dict(version=1,id='PLAN-AUTO',shared=dict(bore_mm=100,outer_mm=180,width_mm=46,rpm=900,
        temperature_c=70,family='spherical',density=grease['density']),local={
        'T-SKF':dict(base_interval=700,bf=2,environment_factor=1,allow_cold_extension='no')},
        origins={'T-SKF':{'base_interval':'QA synthetic reading; not OEM'}},greaseProfile=grease,
        selectedBearing=None,selectedHousing=None,node='bare',housing='bare',manualName='QA 22220 E',
        housingName='',axialWidth=None,marked=[],fitConditions=dict(construction='open',serviceable='yes',
        route='side',metalCage='unknown'),manualDgbb=dict(confirmed=False,brand=''))


def with_intents(service,draft):
    d=deepcopy(draft)
    cards={m['id']:m for m in rpc(service,'method.list')}
    specs={s['id']:s for s in rpc(service,'method.quick.specs')}
    context=planning_context(QuickDraft.model_validate(d)).model_dump(mode='json',exclude_unset=True)
    d['planningIntents']={'version':1}
    for key,mid in [('dose','Q-SKF-SIDE'),('interval','T-SKF')]:
        spec=specs[mid]
        r=rpc(service,'method.quick.calculate',dict(id=mid,shared={f['key']:d['shared'].get(f['key']) for f in spec['shared']},
            params={f['key']:d['local'].get(mid,{}).get(f['key']) for f in spec['local']}))
        assert r['status']=='arithmetic'
        d['planningIntents'][key]=dict(mid=mid,revision=cards[mid]['revision'],
            **{k:r[k] for k in ('kind','basis','unit','value','source_url','source_location')},
            **r['input'],origins=d['origins'].get(mid,{}),context=deepcopy(context),
            catalogue={'node_revision':'a'*64,'grease_revision':'b'*64})
    return d


def save(service,draft,previous=None):
    return rpc(service,'quick.draft.recovery.put',dict(expected_sha256=previous,draft=draft))


def preview(service,entry,current,ok=True):
    return rpc(service,'quick.draft.planning.preview',dict(expected_sha256=entry['sha256'],current=current),ok)


def test_old_draft_pack_does_not_add_intent_fields(tmp_path):
    s=DesktopService(tmp_path)
    d=draft_for(s)
    row=save(s,d)
    assert 'planningIntents' not in row['draft']
    assert row['sha256']==pack_quick(QuickDraft.model_validate(d))['sha256']
    assert rpc(DesktopService(tmp_path),'quick.draft.recovery.get')['entry']==row
    result=preview(s,row,d)
    assert all(v['state']=='absent' for v in result['checks'].values())
    assert not result['links_activated']
    assert rpc(s,'quick.draft.recovery.get')['entry']==row


def test_replay_exact_sources_after_restart_without_touching_archives(tmp_path):
    s=DesktopService(tmp_path)
    archive=rpc(s,'backup.export')
    d=with_intents(s,draft_for(s));row=save(s,d)
    assert row['draft']['marked']==[] and 'savedResults' not in row['draft']
    s=DesktopService(tmp_path)
    assert rpc(s,'quick.draft.recovery.get')['entry']==row
    current=deepcopy(d);current['id']='PLAN-FEED-DAILY';current['marked']=['PLAN-AUTO']
    r=preview(s,row,current)
    assert r['scope']=='planning_intent_arithmetic_check_only' and r['source_sha256']==row['sha256']
    assert all(r[k] is False for k in ('catalogue_verified','links_activated','production_approved','applicability_verified','report_compatible'))
    assert [(r['checks'][k]['state'],r['checks'][k]['value']) for k in ('dose','interval')]==[('arithmetic_match',41.4),('arithmetic_match',700)]
    assert r['checks']['dose']['catalogue']==d['planningIntents']['dose']['catalogue']
    assert r['checks']['dose']['reason']=='catalogue_and_explicit_confirmation_required'
    current['local']['T-SKF']['base_interval']=800
    r=preview(s,row,current)
    assert r['checks']['dose']['state']=='arithmetic_match'
    assert r['checks']['interval']['reason']=='source_inputs_or_origins_changed' and r['checks']['interval']['value'] is None
    current=deepcopy(d);current['origins']['T-SKF']['base_interval']='other reading'
    assert preview(s,row,current)['checks']['interval']['reason']=='source_inputs_or_origins_changed'
    for field,value in [('rpm',901),('temperature_c',75),('density',1.2)]:
        current=deepcopy(d);current['shared'][field]=value
        assert all(v['reason']=='context_changed' and v['value'] is None for v in preview(s,row,current)['checks'].values())
    current=deepcopy(d);current['fitConditions']['route']='ring'
    assert all(v['state']=='stale' for v in preview(s,row,current)['checks'].values())
    current=deepcopy(d);current['greaseProfile']['reference']='other edition'
    assert all(v['state']=='stale' for v in preview(s,row,current)['checks'].values())
    assert rpc(s,'backup.export')==archive
    assert rpc(s,'quick.draft.recovery.get')['entry']==row
    assert rpc(s,'report.list')==[]
    assert rpc(s,'quick.draft.planning.preview',dict(expected_sha256='0'*64,current=d),False)


@pytest.mark.parametrize('field,value,reason',[('value',999,'recalculation_mismatch'),('revision','old-revision','source_revision_or_metadata'),('source_location','other page','source_revision_or_metadata')])
def test_stale_source_is_independent(tmp_path,field,value,reason):
    s=DesktopService(tmp_path);d=with_intents(s,draft_for(s));d['planningIntents']['interval'][field]=value
    row=save(s,d);r=preview(s,row,d)
    assert r['checks']['dose']['state']=='arithmetic_match'
    assert r['checks']['interval']['state']=='stale' and r['checks']['interval']['reason']==reason
    assert r['checks']['interval']['value'] is None


@pytest.mark.parametrize('change',[{'mid':'Q-HOUSING-SIDE'},{'mid':'T-SKF','kind':'relube_interval','basis':'interval:open:manual','unit':'h'},{'unit':'h'},{'basis':'open:ring'},{'value':0},{'value':True},{'value':float('inf')},{'approved':True},{'shared':{'unrecognized':1}}])
def test_reject_malformed_intent(tmp_path,change):
    s=DesktopService(tmp_path);d=with_intents(s,draft_for(s));d['planningIntents']['dose'].update(change)
    with pytest.raises(ValueError):QuickDraft.model_validate(d)


def test_catalogue_hash_and_context_shape_strict(tmp_path):
    s=DesktopService(tmp_path);d=with_intents(s,draft_for(s))
    bad=deepcopy(d);bad['planningIntents']['dose']['context']['objectRevision']=1
    with pytest.raises(ValueError):QuickDraft.model_validate(bad)
    bad=deepcopy(d);bad['planningIntents']['dose']['catalogue']['node_revision']='not a digest'
    with pytest.raises(ValueError):QuickDraft.model_validate(bad)
    bad=deepcopy(d);bad['planningIntents']['version']=2
    with pytest.raises(ValueError):QuickDraft.model_validate(bad)


def test_compatible_arithmetic_not_approval_and_removal_cas(tmp_path):
    s=DesktopService(tmp_path);d=draft_for(s);d['fitConditions']['route']='ring';d=with_intents(s,d)
    row=save(s,d);r=preview(s,row,d)
    assert r['checks']['dose']['reason']=='route_conflict'
    assert r['checks']['interval']['state']=='arithmetic_match'
    assert not r['links_activated']
    current=deepcopy(d);current['planningIntents']['interval']=None
    rpc(s,'quick.draft.recovery.put',dict(expected_sha256=None,draft=current),False)
    new=save(s,current,row['sha256'])
    assert preview(s,new,current)['checks']['interval']['state']=='absent'
    assert preview(s,row,current,False)
    assert rpc(s,'quick.draft.recovery.get')['entry']==new


def test_previous_release_exact_digest():
    # Recorded from the unmodified CI 212 wheel, not recomputed from new code.
    old=dict(version=1,id='Q-SKF-SIDE',shared={'outer_mm':180,'width_mm':None,'density':None},
             local={},origins={},greaseProfile=None,selectedBearing=None,selectedHousing=None,
             node='bare',housing='split',manualName='',housingName='',axialWidth=None,marked=['Q-SKF-RING'])
    assert pack_quick(QuickDraft.model_validate(old))['sha256']=='213a660507daf92ca24ad23648ea3b2aba1cabc5ea028143ea48dcafb09da521'


def test_ring_and_checked_interval(tmp_path):
    s=DesktopService(tmp_path);d=draft_for(s)
    spec=next(x for x in rpc(s,'method.quick.specs') if x['id']=='T-SKF-CHECKED')
    example=spec['example'];d['shared'].update(example['shared']);d['local']['T-SKF-CHECKED']=example['params']
    d['fitConditions']['route']='ring'
    context=planning_context(QuickDraft.model_validate(d)).model_dump(mode='json',exclude_unset=True)
    cards={m['id']:m for m in rpc(s,'method.list')}
    d['planningIntents']={'version':1}
    for key,mid,request in [('dose','Q-SKF-RING',dict(shared={'outer_mm':180,'width_mm':46},params={})),
                           ('interval','T-SKF-CHECKED',dict(shared=example['shared'],params=example['params']))]:
        r=rpc(s,'method.quick.calculate',dict(id=mid,**request));assert r['status']=='arithmetic'
        d['planningIntents'][key]=dict(mid=mid,revision=cards[mid]['revision'],
            **{k:r[k] for k in ('kind','basis','unit','value','source_url','source_location')},**r['input'],
            origins={},context=deepcopy(context),catalogue={'node_revision':'a'*64,'grease_revision':'b'*64})
    row=save(s,d);r=preview(s,row,d)
    assert [(r['checks'][k]['state'],r['checks'][k]['value']) for k in ('dose','interval')]==[('arithmetic_match',16.56),('arithmetic_match',1000)]
    assert r['catalogue_verified'] is False and r['links_activated'] is False


def test_planning_preview_http_matches_stdio_and_preserves_state(tmp_path):
    """The diagnostic browser route has the same read-only contract as native."""
    from http.client import HTTPConnection
    from threading import Thread
    from tribolab.local_app import LocalServer
    from tribolab.stand import ProjectStore
    from tribolab.protocol import parse

    native=DesktopService(tmp_path/'native')
    d=with_intents(native,draft_for(native))
    saved=save(native,d)
    expected=preview(native,saved,d)
    route='/api/quick-draft-planning-preview'
    with LocalServer(ProjectStore(tmp_path/'http'/'projects.sqlite3')) as server:
        t=Thread(target=server.serve_forever,daemon=True);t.start()
        def request(path,data=None,headers=None):
            c=HTTPConnection('127.0.0.1',server.server_port,timeout=10)
            h={'X-Tribolab-Token':server.token,'Content-Type':'application/json'}
            h.update(headers or {})
            try:
                c.request('GET' if data is None else 'POST',path,None if data is None else canonical(data),h)
                r=c.getresponse()
                return r.status,parse(r.read())
            finally:c.close()
        try:
            status,archive=request('/api/backup-export',{});assert status==200
            status,row=request('/api/quick-draft-recovery',dict(expected_sha256=None,draft=d))
            assert status==200 and row['sha256']==saved['sha256']
            payload=dict(expected_sha256=row['sha256'],current=d)
            assert request(route,payload)==(200,expected)
            assert request(route,payload,{'X-Tribolab-Token':'wrong'})[0]==403
            assert request(route,payload,{'Origin':'https://example.invalid'})[0]==403
            assert request(route,payload,{'Content-Type':'text/plain'})[0]==415
            assert request(route)[0]==404
            assert request(route,{**payload,'expected_sha256':'0'*64})[0]==400
            assert request(route,{**payload,'activate':True})[0]==400
            changed=deepcopy(d);changed['local']['T-SKF']['base_interval']=800
            status,result=request(route,{**payload,'current':changed})
            assert status==200 and result==preview(native,saved,changed)
            assert result['checks']['dose']['state']=='arithmetic_match'
            assert result['checks']['interval']['state']=='stale'
            assert request('/api/quick-draft-recovery')==(200,{'entry':row})
            assert request('/api/backup-export',{})==(200,archive)
            assert request('/api/calculations')==(200,[])
        finally:
            server.shutdown();t.join(timeout=3)


@pytest.mark.parametrize('field,value',[('construction','unknown'),('construction','sealed'),('serviceable','unknown'),('serviceable','no'),('route','unknown')])
def test_restore_never_promotes_unconfirmed_maintenance_arithmetic(tmp_path,field,value):
    s=DesktopService(tmp_path)
    draft=draft_for(s)
    draft['fitConditions'][field]=value
    d=with_intents(s,draft)
    row=save(s,d)
    checks=preview(s,row,d)['checks']
    for key in ('dose','interval'):
        assert checks[key]['state']=='stale'
        assert checks[key]['reason']=='incompatible_identity'
        assert checks[key]['value'] is None
