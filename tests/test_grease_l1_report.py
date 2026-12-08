from copy import deepcopy
from math import pi
import json
import subprocess
import sys
import pytest
from tribolab.desktop import DesktopService
from tribolab.protocol import canonical
from tribolab.grease_l1_report import build,validate,_calc,assessment
from test_grease_cycles import cycle_fixture
from test_grease_fits import fit_fixture

def request():
    c=cycle_fixture()['context']
    c['operating'].update(rpm=1500,temperature_C=60)
    manual={
        'density':dict(inputs=dict(rho=900,Tref=20,beta=.0006,T=60,Tmin=20,Tmax=80),source='QA',result=dict(density_kg_m3=900/1.024)),
        'penetration':dict(inputs=dict(before=280,after=295),source='QA',result=dict(delta_01mm=15,approved=False)),
        'pipe':dict(inputs=dict(R=1,L=1,dp=1,tau=0,K=10,n=1),source='QA',result=dict(flow_ml_min=pi*.001**4*1e5/(8*10)*6e7,start_Pa=0,wall_Pa=50,plug_fraction=0)),
        'heat':dict(inputs=dict(T0=20,Ta=20,rpm=0,M=0,other=10,H=0,C=100,seconds=50),source='QA',result=dict(temperature_C=25,power_W=10,input_J=500,stored_J=500,loss_J=0,balance_J=0,approved=False)),
        'ehl':dict(inputs=dict(U=1e-10,G=1000,W=1e-5,k=1,Rx=10,rq1=.1,rq2=.2),source='QA',result=None),
    }
    # Independent reference checks of pipe, density and energy above; EHL
    # value independently compared by the JS-to-Python browser regression.
    manual['ehl']['result']=_calc('ehl',manual['ehl']['inputs'])
    flow=dict(model='Bingham',T=25,tau=100,K=10,n=None,gamma_min=1,gamma_max=100,source='QA',points=[])
    for i in range(41):
        g=100**(i/40)
        flow['points'].append(dict(g=g,t=100+10*g,mu=(100+10*g)/g))
    return dict(spec=dict(context=c,material_b=None,guide='normal',compatibility=dict(status='unknown',reference=''),manual=manual,flow=flow),fit_links={},cycle_link=None)

def linked(svc):
    req=request();c=req['spec']['context'];fit=fit_fixture();fit['material']=c['material']
    entry=svc.dispatch('grease.fit.save',{'evidence':fit})['record']
    req['fit_links']['Aa']={k:entry[k] for k in ('id','digest')}
    cy=cycle_fixture();cy['context']=c
    row=svc.dispatch('grease.cycle.save',{'name':'QA cycle','report':cy})
    req['cycle_link']={k:row[k] for k in ('id','digest')}
    return req

def test_independent_l1_and_blocked_assessment():
    req=request()
    r=build(req['spec'],{},None)
    assert r['assessment']['A']['status']=='calculated'
    assert r['assessment']['A']['result']['nu_mm2_s']<110
    assert r['assessment']['B']['status']=='missing'
    assert r['spec']['manual']['pipe']['result']['flow_ml_min']==pytest.approx(.235619449)
    assert validate(r)==r
    req['spec']['context']['operating']['rpm']=0
    assert build(req['spec'],{},None)['assessment']['A']['reason']=='outside_model_domain'

@pytest.mark.parametrize('bad',['manual','curve','approved','units','assessment','guide','unknown','compatibility'])
def test_report_rejects_tampering(bad):
    r=build(request()['spec'],{},None)
    if bad=='manual':r['spec']['manual']['density']['result']['density_kg_m3']+=1
    elif bad=='curve':r['spec']['flow']['points'][20]['mu']+=1
    elif bad=='approved':r['approved']=True
    elif bad=='units':r['output_units']['density_kg_m3']='g/cm3'
    elif bad=='assessment':r['assessment']['A']['result']['kappa']+=1
    elif bad=='guide':r['guide_result']['nlgi']='6'
    elif bad=='unknown':r['spec']['manual']['invented']={}
    elif bad=='compatibility':r['spec']['compatibility']=dict(status='compatible_statement',reference='no second material')
    with pytest.raises(ValueError):validate(r)

def test_report_archive_portable_self_contained_and_restart(tmp_path):
    a=DesktopService(tmp_path/'a');before=a.engineering.export_catalog();req=linked(a)
    report=a.dispatch('grease.l1.prepare',req)
    obj=json.loads(report['raw'])
    assert obj['fit_records']['Aa']['digest']==req['fit_links']['Aa']['digest']
    assert obj['cycle_record']['digest']==req['cycle_link']['digest']
    assert a.dispatch('grease.l1.inspect',{'raw':report['raw']})==report
    saved=a.dispatch('grease.l1.save',{'raw':report['raw'],'name':'QA L1'})
    assert a.dispatch('grease.l1.save',{'raw':report['raw'],'name':'QA L1'})==saved
    proc=subprocess.run([sys.executable,'-m','tribolab.desktop','--db-root',str(tmp_path/'a')],
        input=canonical(dict(protocol=1,request_id='l1',method='grease.l1.load',params={'id':saved['id']}))+b'\n',
        capture_output=True,timeout=60,check=True)
    wire=json.loads(proc.stdout);assert wire['ok'],wire
    assert wire['result']==report
    assert DesktopService(tmp_path/'a').engineering.export_catalog()==before
    b=DesktopService(tmp_path/'b')
    assert b.dispatch('grease.fit.find',{'material':req['spec']['context']['material']})==[]
    assert b.dispatch('grease.cycle.list',{})==[]
    assert b.dispatch('grease.l1.inspect',{'raw':report['raw']})==report
    imported=b.dispatch('grease.l1.save',{'raw':report['raw'],'name':'Imported'})
    assert b.dispatch('grease.l1.load',{'id':imported['id']})==report
    with b.engineering.connect() as c:c.execute('UPDATE grease_l1_reports SET digest=?',('0'*64,))
    with pytest.raises(ValueError):b.dispatch('grease.l1.load',{'id':imported['id']})

def test_reference_mismatch_and_embedded_tampering(tmp_path):
    a=DesktopService(tmp_path/'a');req=linked(a)
    good=a.dispatch('grease.l1.prepare',req)
    bad=deepcopy(req);bad['fit_links']['Aa']['digest']='0'*64
    with pytest.raises(ValueError):a.dispatch('grease.l1.prepare',bad)
    bad=deepcopy(req);bad['spec']['context']['material']['reference']='other'
    with pytest.raises(ValueError):a.dispatch('grease.l1.prepare',bad)
    bad=deepcopy(req);bad['spec']['context']['operating']['rpm']=1800
    with pytest.raises(ValueError):a.dispatch('grease.l1.prepare',bad)
    r=json.loads(good['raw']);r['fit_records']['Aa']['digest']='0'*64
    with pytest.raises(ValueError):validate(r)
    r=json.loads(good['raw']);r['cycle_record']['digest']='0'*64
    with pytest.raises(ValueError):validate(r)
