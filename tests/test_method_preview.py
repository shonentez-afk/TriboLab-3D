from copy import deepcopy
from tribolab.method_preview import method_preview
from tribolab.multicalc import BEARINGS,GREASES,METHODS,NKE_SERIES,MultiInput,make_report
from tribolab.assembly import Assembly

def sample(mid='Q-SKF-SIDE',params=None,confirmed=True):
    b=deepcopy(BEARINGS[0]);b.update(construction='open',serviceable=True,side=True,ring=True)
    return dict(bearing=b,grease=deepcopy(GREASES[0]),rpm=500,temperature_c=70,same_grease=True,
                grease_compatible=True,assembly=Assembly().model_dump(mode='json'),
                methods=[dict(id=mid,params=params or {},conditions_confirmed=confirmed)])

def test_preview_registry_no_numeric_evaluation(monkeypatch):
    from tribolab import multicalc
    def forbidden(*args,**kw):raise AssertionError('Preview must not evaluate a method')
    for key in ('run_one','make_report','handbook_execute'):monkeypatch.setattr(multicalc,key,forbidden)
    result=method_preview(sample())
    assert len(result['checks'])==len(METHODS)==100
    assert sum(c['state']=='blocked' for c in result['checks'].values())==11
    assert result['checks']['Q-SKF-SIDE']['state']=='known'
    assert result['scope']=='common_only' and result['approved'] is False
    assert all(set(c)=={'state','reason','target','field'} for c in result['checks'].values())

def test_preview_incomplete_and_density_scope():
    d=sample();d['grease']['density']=None
    assert method_preview(d)['checks']['Q-SKF-SIDE']['state']=='known'
    f=method_preview(d)['checks']['Q-FILL']
    assert f['state']=='missing' and f['target']=='grease' and f['field']=='Плотность, г/см³'
    d['bearing']['width_mm']=None
    p=method_preview(d)
    assert p['checks']['Q-SKF-SIDE']['field']=='B, мм'
    assert p['checks']['Q-STLE-W']['state']=='blocked'

def test_nke_rows_and_rejection_match_core():
    d=sample('T-NKE-LIFE',{'series':'spherical:223'})
    p=method_preview(d)
    assert p['nke_expected']=='spherical:222'
    assert {r['key']:(r['a'],r['b']) for r in p['nke_rows']}==NKE_SERIES
    assert p['checks']['T-NKE-LIFE']['state']=='incompatible'
    assert p['checks']['T-NKE-LIFE']['field']=='series'
    assert make_report(MultiInput.model_validate(d))['results'][0]['status']=='out_of_domain'
    d['methods'][0]['params']['series']='spherical:222'
    assert method_preview(d)['checks']['T-NKE-LIFE']['state']=='known'
    assert make_report(MultiInput.model_validate(d))['results'][0]['value']==3300

def test_preview_never_changes_input():
    d=sample(confirmed=False);before=deepcopy(d)
    assert method_preview(d)['checks']['Q-SKF-SIDE']['field']=='confirmation'
    assert d==before
