from copy import deepcopy
from math import exp,pi
from pathlib import Path
import json
import subprocess
import sys
import pytest
from tribolab.desktop import DesktopService
from tribolab.protocol import canonical
from tribolab.grease_cycles import recompute,validate,MODEL
from test_grease_observations import fixture

def cycle_fixture(oil=True,viscosity=False):
    c=fixture()['context']
    m=c['material']
    m['nu40_mm2_s']=110;m['nu100_mm2_s']=10
    v=dict(nu40=110,nu100=10,d=25,D=52,source=m['reference']) if viscosity else None
    p=dict(name='Work',seconds=100,rpm=600,Ta=20,torque_Nm=.2,other_W=0,H_W_K=.5,
           oilRates=[.01,.01,.01] if oil else None,rateSource='QA' if oil else None)
    o=dict(grease_kg=.01,oil_fraction=.8,reservoir_kg=0,contact_kg=0,source='QA') if oil else None
    s=dict(source='QA analytic',evidence='user_data' if viscosity else 'demonstration',T0=40,C_J_K=100,
           phases=[p,{**p,'name':'Stop','seconds':50,'rpm':0,'torque_Nm':0},{**p,'name':'Reverse','seconds':20,'rpm':-600}],
           oil=o,viscosity=v)
    return dict(schema='tribolab.grease-cycle-report',version=1,approved=False,context=c,result=recompute(s,16))

def test_reference_phase_heat_equal_rate_erlang_and_stop():
    o=cycle_fixture(viscosity=True)
    s=o['result']['segments'][0]
    T=20+(40-20)*exp(-.5)+(4*pi/.5)*(1-exp(-.5))
    assert s['end_C']==pytest.approx(T,abs=1e-10)
    assert s['oil_kg']==pytest.approx([.008*exp(-1),.008*exp(-1),.004*exp(-1),.008*(1-2.5*exp(-1))],abs=1e-12)
    assert o['result']['points'][17]['kappa'] is None
    assert o['result']['segments'][1]['end_C']<T
    assert validate(o)==o
    for p in o['result']['points']:assert abs(p['energy_balance_J'])<1e-8

def test_heat_only_report_and_legacy_import():
    o=cycle_fixture(oil=False,viscosity=True)
    assert o['result']['final']['oil_kg'] is None
    assert validate({'context':o['context'],'result':o['result']})==o

@pytest.mark.parametrize('bad',['approved','source','temperature','oil','power','clock','final','peak','viscosity','phase','energy','mass','version'])
def test_tampering_rejected_even_without_outer_digest(bad):
    o=cycle_fixture(viscosity=True);r=o['result'];p=r['points'][3]
    if bad=='approved':o['approved']=True
    elif bad=='source':r['sources']={**r['sources'],'thermal':'unknown'}
    elif bad=='temperature':p['T_C']+=1
    elif bad=='oil':p['oil_kg'][0]+=.001;p['oil_kg'][1]-=.001
    elif bad=='power':p['power_W']+=10
    elif bad=='clock':p['time_s']+=1
    elif bad=='final':r['final']={**r['final'],'T_C':42}
    elif bad=='peak':r['peak_C']+=1
    elif bad=='viscosity':r['spec']['viscosity']['nu40']=200
    elif bad=='phase':p['phase']=2
    elif bad=='energy':p['energy_balance_J']=1
    elif bad=='mass':r['initial_oil_kg']=.01
    elif bad=='version':r['version']=2
    with pytest.raises(ValueError):validate(o)

def test_cycle_archive_restarts_and_does_not_change_old_catalog(tmp_path):
    root=tmp_path/'db'
    a=DesktopService(root);before=a.engineering.export_catalog();o=cycle_fixture()
    saved=a.dispatch('grease.cycle.save',{'name':'AB cycle','report':o})
    assert a.dispatch('grease.cycle.save',{'name':'AB cycle','report':o})==saved
    assert a.dispatch('grease.cycle.inspect',{'report':o})['digest']==saved['digest']
    def rpc(method,params):
        req=dict(protocol=1,request_id='cycle-qa',method=method,params=params)
        proc=subprocess.run([sys.executable,'-m','tribolab.desktop','--db-root',str(root)],input=canonical(req)+b'\n',capture_output=True,timeout=60,check=True)
        result=json.loads(proc.stdout);assert result['ok'],result
        return result['result']
    assert rpc('grease.cycle.list',{})==[saved]
    loaded=rpc('grease.cycle.load',{'id':saved['id']})
    assert loaded=={'report':o,'digest':saved['digest']}
    assert DesktopService(root).engineering.export_catalog()==before
    with a.engineering.connect() as c:c.execute('UPDATE grease_cycles SET digest=?',('0'*64,))
    with pytest.raises(ValueError):a.dispatch('grease.cycle.load',{'id':saved['id']})
