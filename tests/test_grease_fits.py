from copy import deepcopy
from math import sqrt
import pytest
from tribolab.desktop import DesktopService
from tribolab.grease_fits import validate_evidence,material_key
from test_grease_observations import fixture

def fit_fixture(T=25,tau=210,K=31,n=.66):
    material=fixture()['context']['material']
    gs=[.1,.5,1,5,20,100,500]
    return dict(schema='tribolab.hb-fit',version=1,approved=False,material=material,temperature_C=T,
        source='Synthetic independent QA',points=[[g,tau+K*g**n] for g in gs],
        fit=dict(tau=tau,K=K,n=n,rmse_Pa=0,gamma_min=min(gs),gamma_max=max(gs),points=len(gs),approved=False))

def test_fit_persistent_exact_snapshot_and_idempotent(tmp_path):
    a=DesktopService(tmp_path/'db');e=fit_fixture();before=a.engineering.export_catalog()
    r=a.dispatch('grease.fit.save',{'evidence':e})
    assert r['evidence']==e and r['record']['material_sha256']==material_key(e['material'])
    assert a.dispatch('grease.fit.save',{'evidence':e})==r
    b=DesktopService(tmp_path/'db')
    assert b.dispatch('grease.fit.find',{'material':e['material']})==[r['record']]
    assert b.dispatch('grease.fit.load',{'id':r['record']['id'],'material':e['material']})==r
    changed=deepcopy(e['material']);changed['reference']='New TDS'
    assert b.dispatch('grease.fit.find',{'material':changed})==[]
    with pytest.raises(ValueError):b.dispatch('grease.fit.load',{'id':r['record']['id'],'material':changed})
    changed=deepcopy(e['material']);changed['density_kg_m3']=900.0
    assert b.dispatch('grease.fit.find',{'material':changed})==[r['record']]
    assert before==b.engineering.export_catalog()
    with b.engineering.connect() as c:c.execute('UPDATE grease_fits SET digest=?',('0'*64,))
    with pytest.raises(ValueError):b.dispatch('grease.fit.load',{'id':r['record']['id'],'material':e['material']})

@pytest.mark.parametrize('bad',['approved','source','temperature','duplicate','range','rmse','forged_fit','shape','missing_material','unit'])
def test_reject_fit_invalid_or_inconsistent(bad):
    e=fit_fixture()
    if bad=='approved':e['approved']=True
    elif bad=='source':e['source']=''
    elif bad=='temperature':e['temperature_C']=301
    elif bad=='duplicate':e['points']=[e['points'][0]]*7
    elif bad=='range':e['fit']['gamma_max']=50
    elif bad=='rmse':e['fit']['rmse_Pa']=10
    elif bad=='forged_fit':
        e['fit']['K']=40
        f=e['fit'];e['fit']['rmse_Pa']=sqrt(sum((f['tau']+f['K']*g**f['n']-s)**2 for g,s in e['points'])/len(e['points']))
    elif bad=='shape':e['points'][0].append(99)
    elif bad=='missing_material':e['material']['name']=''
    elif bad=='unit':e['points'][0][0]=-1
    with pytest.raises(ValueError):validate_evidence(e)

def test_linear_reference():
    # Independent exact Bingham reference with n free.
    e=fit_fixture(T=40,tau=20,K=5,n=1)
    assert validate_evidence(e)==material_key(e['material'])

def test_fit_real_stdio_process_restart(tmp_path):
    import subprocess,sys,json
    from tribolab.protocol import canonical
    def rpc(method,params):
        request=dict(protocol=1,request_id='fit-qa',method=method,params=params)
        proc=subprocess.run([sys.executable,'-m','tribolab.desktop','--db-root',str(tmp_path/'restart')],
            input=canonical(request)+b'\n',capture_output=True,timeout=60,check=True)
        result=json.loads(proc.stdout)
        assert result['ok'],result
        return result['result']
    e=fit_fixture()
    saved=rpc('grease.fit.save',{'evidence':e})
    assert rpc('grease.fit.find',{'material':e['material']})==[saved['record']]
    assert rpc('grease.fit.load',{'id':saved['record']['id'],'material':e['material']})==saved
