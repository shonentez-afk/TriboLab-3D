"""Draft storage is not a calculation or an immutable report."""
from copy import deepcopy
import json
import sqlite3
import pytest
from tribolab.draft_store import DraftPayload,DraftStore,DraftImport,RecoveryWrite,DraftId,pack_draft,import_draft
from tribolab.multicalc import BEARINGS,GREASES,MultiInput
from tribolab.desktop import DesktopService
from tribolab.protocol import canonical

def sample():
    b=deepcopy(BEARINGS[0]);b.update(designation='',bore_mm=None,outer_mm=0,width_mm=-1,reference='')
    g=deepcopy(GREASES[0]);g.update(name='',density=None,reference='')
    return dict(version=1,name='Неполный узел',operation='relube',input=dict(bearing=b,grease=g,rpm=None,temperature_c=None,same_grease=True,grease_compatible=True,assembly=None,methods=[dict(id='Q-SKF-SIDE',params={},conditions_confirmed=True)]))

def payload(**kw):
    return DraftPayload.model_validate({**sample(),**kw})

def test_incomplete_draft_separate_from_calculation():
    p=pack_draft(payload())
    assert p['draft']['input']['bearing']['bore_mm'] is None
    assert p['draft']['input']['bearing']['outer_mm']==0
    assert p['draft']['input']['bearing']['width_mm']==-1
    assert p['draft']['input']['same_grease'] is None
    assert p['draft']['input']['grease_compatible'] is None
    assert p['draft']['input']['methods'][0]['conditions_confirmed'] is False
    with pytest.raises(ValueError):MultiInput.model_validate(p['draft']['input'])
    assert import_draft(DraftImport(raw=json.dumps(p)))==p

@pytest.mark.parametrize('mutation',[
    lambda p:p['draft']['input']['bearing'].update(designation='tamper'),
    lambda p:p['draft']['input']['methods'][0].update(conditions_confirmed=True),
    lambda p:p['draft']['input'].update(results=[]),
    lambda p:p.update(sha256='0'*64),
])
def test_draft_import_tamper(mutation):
    p=pack_draft(payload());mutation(p)
    with pytest.raises(ValueError):import_draft(DraftImport(raw=json.dumps(p)))

def test_recovery_cas_and_checkpoints(tmp_path):
    a=DraftStore(tmp_path/'drafts.sqlite3')
    assert a.recovery()=={'entry':None}
    original=a.put(RecoveryWrite(expected_sha256=None,draft=payload()))
    b=DraftStore(a.path)
    assert b.recovery()['entry']==original
    assert a.put(RecoveryWrite(expected_sha256=original['sha256'],draft=payload()))==original
    checkpoint=a.checkpoint(payload())
    replacement=b.put(RecoveryWrite(expected_sha256=original['sha256'],draft=payload(name='changed')))
    with pytest.raises(ValueError,match='другим экземпляром'):
        a.put(RecoveryWrite(expected_sha256=original['sha256'],draft=payload(name='stale')))
    assert a.recovery()['entry']==replacement
    assert b.load(DraftId(id=checkpoint['id']))==checkpoint
    assert len(b.list())==1
    assert b.list()[0]['sha256']==checkpoint['sha256']

def test_corrupt_recovery_is_not_overwritten(tmp_path):
    a=DraftStore(tmp_path/'drafts.sqlite3');old=a.put(RecoveryWrite(expected_sha256=None,draft=payload()))
    with sqlite3.connect(a.path) as c:c.execute("UPDATE drafts SET digest=? WHERE id='active'",('0'*64,))
    with pytest.raises(ValueError):a.recovery()
    with pytest.raises(ValueError):a.put(RecoveryWrite(expected_sha256=old['sha256'],draft=payload()))
    with sqlite3.connect(a.path) as c:assert c.execute("SELECT digest FROM drafts WHERE id='active'").fetchone()[0]=='0'*64

@pytest.mark.parametrize('bad',[
    lambda d:d['input']['bearing'].update(bore_mm=float('inf')),
    lambda d:d['input']['bearing'].update(bore_mm=True),
    lambda d:d['input'].update(methods=d['input']['methods']*2),
    lambda d:d['input']['methods'][0]['params'].update(a={'nested':1}),
])
def test_draft_shape_guard(bad):
    d=sample();bad(d)
    with pytest.raises(ValueError):DraftPayload.model_validate(d)

def test_draft_protocol_and_archive_separation(tmp_path):
    a=DesktopService(tmp_path)
    def call(method,params):
        return a.handle(canonical(dict(protocol=1,request_id='draft-test',method=method,params=params)))
    before=call('backup.export',{})['result']
    out=call('draft.recovery.put',dict(expected_sha256=None,draft=sample()))
    assert out['ok']
    assert call('draft.checkpoint',sample())['ok']
    assert call('report.list',{})['result']==[]
    assert call('backup.export',{})['result']==before
    b=DesktopService(tmp_path)
    assert b.dispatch('draft.recovery.get',{})['entry']==out['result']
    assert not call('draft.load',{'id':'../../arbitrary-file'})['ok']
    assert not call('draft.unknown',{})['ok']

def test_corrupt_or_future_draft_db_does_not_disable_archive(tmp_path):
    with sqlite3.connect(tmp_path/'drafts.sqlite3') as c:c.execute('PRAGMA user_version=99')
    service=DesktopService(tmp_path)
    assert service.dispatch('report.list',{})==[]
    assert service.dispatch('desktop.hello',{})['transport']=='stdio'
    response=service.handle(canonical(dict(protocol=1,request_id='draft-future',method='draft.recovery.get',params={})))
    assert not response['ok']
    with sqlite3.connect(tmp_path/'drafts.sqlite3') as c:assert c.execute('PRAGMA user_version').fetchone()[0]==99

def test_checkpoint_and_payload_limits_preserve_existing(tmp_path,monkeypatch):
    from tribolab import draft_store
    store=DraftStore(tmp_path/'drafts.sqlite3')
    active=store.put(RecoveryWrite(expected_sha256=None,draft=payload()))
    monkeypatch.setattr(draft_store,'MAX_CHECKPOINTS',1)
    first=store.checkpoint(payload())
    with pytest.raises(ValueError):store.checkpoint(payload(name='another'))
    assert store.load(DraftId(id=first['id']))==first
    monkeypatch.setattr(draft_store,'MAX_DRAFT',256)
    with pytest.raises(ValueError):pack_draft(payload())
    monkeypatch.setattr(draft_store,'MAX_DRAFT',256*1024)
    assert store.recovery()['entry']==active

def test_comparison_flags_persist_independently_and_preserve_old_format(tmp_path):
    old=pack_draft(payload())
    assert 'comparison_ids' not in old['draft']
    assert pack_draft(payload(comparison_ids=[]))==old
    assert import_draft(DraftImport(raw=json.dumps(old)))==old
    flags=['T-SKF','Q-SKF-RING']
    store=DraftStore(tmp_path/'drafts.sqlite3')
    active=store.put(RecoveryWrite(expected_sha256=None,draft=payload(comparison_ids=flags)))
    assert active['draft']['comparison_ids']==flags
    assert [s['id'] for s in active['draft']['input']['methods']]==['Q-SKF-SIDE']
    assert all(not s['conditions_confirmed'] for s in active['draft']['input']['methods'])
    assert 'results' not in active['draft']
    assert DraftStore(store.path).recovery()['entry']==active
    checkpoint=store.checkpoint(payload(comparison_ids=flags))
    assert store.load(DraftId(id=checkpoint['id']))==checkpoint
    package={k:active[k] for k in ('schema','draft','sha256')}
    assert import_draft(DraftImport(raw=json.dumps(package)))==package
    package['draft']['comparison_ids'].append('Q-FILL')
    with pytest.raises(ValueError):import_draft(DraftImport(raw=json.dumps(package)))
    for bad in (['X','X'],[''],['a'*65],[str(i) for i in range(101)]):
        with pytest.raises(ValueError):payload(comparison_ids=bad)
