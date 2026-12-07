from copy import deepcopy
import pytest
from tribolab.desktop import DesktopService
from tribolab.quick_draft_store import QuickDraftStore, QuickDraft, pack_quick
from tribolab.draft_store import DraftStore

def sample():
    return dict(version=1,id='Q-SKF-SIDE',shared={'outer_mm':180,'width_mm':None,'density':None},local={},origins={},greaseProfile=None,selectedBearing=None,selectedHousing=None,node='bare',housing='split',manualName='',housingName='',axialWidth=None,marked=['Q-SKF-RING'])

def test_quick_recovery_independent_restart_and_cas(tmp_path):
    a=DesktopService(tmp_path)
    assert a.dispatch('quick.draft.recovery.get',{})=={'entry':None}
    d=sample()
    saved=a.dispatch('quick.draft.recovery.put',{'expected_sha256':None,'draft':d})
    assert saved['schema']=='tribolab-quick-draft/1'
    assert saved['draft']['shared']==d['shared']
    assert a.dispatch('quick.draft.pack',d)['sha256']==saved['sha256']
    b=DesktopService(tmp_path)
    assert b.dispatch('quick.draft.recovery.get',{})['entry']==saved
    assert b.dispatch('draft.recovery.get',{})=={'entry':None}
    assert b.dispatch('quick.draft.recovery.put',{'expected_sha256':saved['sha256'],'draft':d})==saved
    edit=deepcopy(d);edit['shared']['width_mm']=46
    with pytest.raises(ValueError):b.dispatch('quick.draft.recovery.put',{'expected_sha256':None,'draft':edit})
    assert b.dispatch('quick.draft.recovery.get',{})['entry']==saved
    new=b.dispatch('quick.draft.recovery.put',{'expected_sha256':saved['sha256'],'draft':edit})
    assert new['sha256']!=saved['sha256']
    assert new['draft']['shared']['width_mm']==46

@pytest.mark.parametrize('bad',[{'results':{}},{'shared':{'density':float('nan')}},{'shared':{'unknown':1}},{'id':'unknown'},{'marked':['Q-SKF-SIDE','Q-SKF-SIDE']}])
def test_bad_quick_draft_rejected(bad):
    d=sample();d.update(bad)
    with pytest.raises(ValueError):pack_quick(QuickDraft.model_validate(d))

def test_corrupt_quick_store_never_overwritten(tmp_path):
    s=QuickDraftStore(tmp_path/'quick.sqlite')
    d=sample()
    row=s.dispatch('quick.draft.recovery.put',{'expected_sha256':None,'draft':d})
    with s.connect() as c:c.execute("UPDATE drafts SET digest='bad' WHERE id='active'")
    with pytest.raises(ValueError):s.dispatch('quick.draft.recovery.get',{})
    with pytest.raises(ValueError):s.dispatch('quick.draft.recovery.put',{'expected_sha256':row['sha256'],'draft':d})
    assert DraftStore(tmp_path/'other.sqlite').recovery()=={'entry':None}

def test_fit_context_roundtrip_old_digest_and_invalid(tmp_path):
    old=sample()
    packed=pack_quick(QuickDraft.model_validate(old))
    assert packed['draft']==old
    store=QuickDraftStore(tmp_path/'quick.sqlite')
    saved=store.dispatch('quick.draft.recovery.put',{'expected_sha256':None,'draft':old})
    assert saved['sha256']==packed['sha256']
    new=deepcopy(old)
    new['fitConditions']={'construction':'open','serviceable':'unknown','route':'side','metalCage':'unknown'}
    edited=store.dispatch('quick.draft.recovery.put',{'expected_sha256':saved['sha256'],'draft':new})
    assert QuickDraftStore(store.path).dispatch('quick.draft.recovery.get',{})['entry']==edited
    assert edited['draft']['fitConditions']==new['fitConditions']
    new['fitConditions']['construction']='assumed_open'
    with pytest.raises(ValueError):pack_quick(QuickDraft.model_validate(new))

def test_formula_snapshot_optional_and_exact_recovery(tmp_path):
    d=sample()
    d['id']='Q-SKF-RING'
    d['shared']={'outer_mm':180,'width_mm':46}
    d['savedResults']={'Q-SKF-RING':dict(revision='test',shared=d['shared'],params={},value=16.56,unit='g',context='qa',step=False)}
    store=QuickDraftStore(tmp_path/'quick.sqlite')
    row=store.put(__import__('tribolab.quick_draft_store',fromlist=['RecoveryWrite']).RecoveryWrite(expected_sha256=None,draft=QuickDraft.model_validate(d)))
    assert QuickDraftStore(store.path).recovery()['entry']==row
    assert row['draft']['savedResults']['Q-SKF-RING']['value']==16.56
    assert 'savedResults' not in pack_quick(QuickDraft.model_validate(sample()))['draft']
    bad=deepcopy(d);bad['savedResults']['Q-SKF-RING']['value']=float('nan')
    with pytest.raises(ValueError):QuickDraft.model_validate(bad)
    bad=deepcopy(d);bad['savedResults']['Q-SKF-SIDE']=bad['savedResults'].pop('Q-SKF-RING')
    with pytest.raises(ValueError):QuickDraft.model_validate(bad)
