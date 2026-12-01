import json, io, subprocess, sys, os
from copy import deepcopy
from pathlib import Path
import pytest
from tribolab.multicalc import METHODS, BEARINGS, GREASES, MultiInput, make_report, verify_report, Grease
from tribolab.desktop import DesktopService, serve
from tribolab.protocol import canonical
from tribolab.stand import make_stand, StandInput

BASE={"bearing":{**BEARINGS[0],"serviceable":True,"side":True,"ring":True,"metal_cage":True,"housing_applicable":True},"grease":GREASES[0],"rpm":500,"temperature_c":60,"same_grease":True,"grease_compatible":True}

def req(id,params=None,**changes):
    b=deepcopy(BASE);b.update(changes);b['methods']=[dict(id=id,params=params or {},conditions_confirmed=True)];return MultiInput.model_validate(b)

def result(id,params=None,**kw): return make_report(req(id,params,**kw))['results'][0]

@pytest.mark.parametrize('id,params,expected',[('Q-SKF-SIDE',{},41.4),('Q-SKF-RING',{},16.56),('Q-FILL',{'capacity':200,'fraction':30},54),('Q-HOUSING-SIDE',{'bearing_volume':200,'housing_volume':100},216),('Q-HOUSING-RING',{'bearing_volume':200,'housing_volume':100},198),('Q-NKE-W',{},16.56),('Q-NKE-M',{},24.84),('Q-NKE-Y',{},33.12),('T-NKE-LIFE',{'series':'spherical:222'},3300),('T-NKE-INITIAL',{'series':'spherical:222','initial_fraction':.5,'environment_factor':1,'reading_ref':'fixture'},1650),('T-STLE',{'f_temp':1,'f_dust':1,'f_moisture':1,'f_vibration':1,'f_position':1,'reading_ref':'fixture'},2400),('T-SKF',{'base_interval':1000,'bf':2,'environment_factor':1,'allow_cold_extension':'no','reading_ref':'fixture'},1000),('T-SNR',{'fb':2300,'te':.5,'ta':.8,'tt':.3,'reading_ref':'fixture'},276),('Q-RENEW',{'capacity':200,'fraction':30,'old_removed':'yes'},54),('PLAN-AUTO',{'dose':12,'interval':400,'operating_hours':8000,'cartridge':120,'stroke':1.2,'reading_ref':'fixture'},.03),('T-DUTY',{'share':60,'t1':2000,'t2':500,'reading_ref':'fixture'},1000/1.1),('T-JTEKT-MANUAL',{'base_interval':5000,'a':1,'reading_ref':'fixture'},5000)])
def test_golden(id,params,expected):
    r=result(id,params);assert r['status']=='conditional',r;assert r['value']==pytest.approx(expected);assert not r['production_approved']

def test_source_unit_and_block():
    for id in ('Q-STLE-W','Q-STLE-M','Q-STLE-Y','T-NTN','L-SKF-GPF','OEM'):
        r=result(id);assert r['status']=='blocked_source' and r['value'] is None

def test_scope():
    assert result('Q-SKF-SIDE',bearing={**BASE['bearing'],'side':False})['status']=='out_of_domain'
    assert result('Q-SKF-SIDE',bearing={**BASE['bearing'],'construction':'sealed'})['status']=='out_of_domain'
    assert result('Q-SKF-RING',bearing={**BASE['bearing'],'ring':None})['status']=='missing_input'
    assert result('Q-RENEW',{'capacity':200,'fraction':30,'old_removed':'no'})['status']=='out_of_domain'
    assert result('T-NKE-LIFE',{'series':'ball:160/60/62'})['status']=='out_of_domain'
    assert result('T-STLE',{'f_temp':1,'f_dust':1,'f_moisture':1,'f_vibration':1,'f_position':1,'reading_ref':'fixture'},rpm=2000)['status']=='out_of_domain'
    assert result('T-SKF',{'base_interval':1000,'bf':2,'environment_factor':1,'allow_cold_extension':'no'})['status']=='missing_input'
    assert result('T-JTEKT-MANUAL',{'base_interval':5000,'a':.5,'reading_ref':'fixture'})['status']=='out_of_domain'

def test_temp():
    assert result('T-NKE-INITIAL',{'series':'spherical:222','initial_fraction':.6,'environment_factor':1,'reading_ref':'fixture'},temperature_c=85)['value']==pytest.approx(990)
    assert result('T-SKF',{'base_interval':1200,'bf':2,'environment_factor':.8,'allow_cold_extension':'no','reading_ref':'fixture'},temperature_c=85)['value']==pytest.approx(480)
    assert result('T-SKF',{'base_interval':20000,'bf':2,'environment_factor':1,'allow_cold_extension':'yes','reading_ref':'fixture'},temperature_c=40)['status']=='out_of_domain'

def test_grease_and_volume():
    with pytest.raises(ValueError):Grease.model_validate({**GREASES[0],'penetration':320})
    assert result('Q-FILL',{'capacity':200,'fraction':30},grease={**GREASES[0],'density':None})['status']=='missing_input'
    assert result('Q-SKF-SIDE',grease={**GREASES[0],'penetration':265})['value']==result('Q-SKF-SIDE',grease={**GREASES[0],'penetration':295})['value']
    assert result('Q-SKF-VOL',{'mass_kg':1})['value']==pytest.approx(3.141592653589793*46*(180**2-100**2)/4000-1/.0078)
    assert result('Q-SKF-VOL',{'mass_kg':500})['status']=='out_of_domain'

def test_sealed():
    b={**BEARINGS[2],'construction':'sealed','single_row_deep_groove':True,'serviceable':False}
    for id in ('L-NSK-GENERAL','L-NSK-WIDE'):
        r=result(id,{'nmax':10000,'load_ratio':.08},bearing=b,rpm=2500,temperature_c=70);assert r['kind']=='sealed_grease_life';assert r['value']>0
    v=result('L-JTEKT',{'load_ratio':.03},bearing=b,rpm=1000,temperature_c=40);assert v['value']==pytest.approx(10**(6.10-4.4e-6*125000-(.021-1.8e-8*125000)*50))
    assert result('L-JTEKT',{'load_ratio':.17},bearing=b,rpm=1000)['status']=='out_of_domain'
    assert result('Q-SKF-SEALED-SRB',bearing={**BASE['bearing'],'construction':'sealed'})['value']==pytest.approx(12.42)
    assert result('Q-SNR',{'c':.0028,'reading_ref':'fixture'},bearing={**BEARINGS[1],'serviceable':True})['value']==pytest.approx(8.624)

def test_snapshot_numeric_and_tamper():
    x=make_report(req('Q-SKF-SIDE'));assert verify_report(json.loads(canonical(x)))==x
    y=deepcopy(x);y['input']['rpm']=500;assert verify_report(y)==x
    y['results'][0]['value']=99
    with pytest.raises(ValueError):verify_report(y)
    with pytest.raises(ValueError):verify_report({**x,'approved':True})

def test_no_incomparable_aggregate():
    inp=deepcopy(BASE);inp['methods']=[dict(id=x,conditions_confirmed=True) for x in ('Q-SKF-SIDE','Q-SKF-RING','Q-NKE-M')]
    r=make_report(MultiInput.model_validate(inp));assert len(r['results'])==3;assert r['comparisons']==[]

def test_all_active_have_handler_and_guards():
    for id,card in METHODS.items():
        r=result(id)
        assert r['status'] in ('conditional','blocked_source','missing_input','out_of_domain')
        assert r['source_location'] and r['revision'] and not r['production_approved']
        if r['status']!='conditional':assert r['value'] is None

def test_stdio_roundtrip_and_legacy(tmp_path):
    s=DesktopService(tmp_path/'кириллица');i=0
    def call(m,p=None,ok=True):
        nonlocal i;i+=1
        r=s.handle(canonical(dict(protocol=1,request_id=str(i),method=m,params=p or {})))
        assert r['ok']==ok,r;assert r['request_id']==str(i)
        return r.get('result',r.get('error'))
    assert call('desktop.hello')['transport']=='stdio'
    assert len(call('method.list'))==len(METHODS)
    a=call('report.calculate',req('Q-SKF-SIDE').model_dump(mode='json'));assert a['results'][0]['value']==pytest.approx(41.4)
    meta=call('report.save',{'name':'Расчёт','report':a});assert call('report.load',{'id':meta['id']})['report']==a
    assert len(call('report.list'))==1
    cat=call('catalog.save',{'kind':'grease','data':{**GREASES[0],'name':'Тест','penetration':280}});assert call('catalog.list')['revisions'][0]['id']==cat['id']
    stand=call('stand.calculate',{});assert stand==make_stand(StandInput());row=call('stand.save',{'name':'Старый проект','stand':stand});assert call('stand.load',{'id':row['id']})['stand']==stand
    call('exec',{'command':'arbitrary'},False);call('catalog.list',{'path':'x'},False);call('report.load',{'id':'../file'},False)
    assert call('hello')['protocol']==1
    assert DesktopService(tmp_path/'кириллица').engineering.load(meta['id'])['report']==a

def test_actual_stdio_eof(tmp_path):
    env={**os.environ,'PYTHONPATH':str(Path(__file__).resolve().parents[1]/'engine')}
    p=subprocess.run([sys.executable,'-m','tribolab.desktop','--db-root',str(tmp_path/'кириллица')],input=canonical(dict(protocol=1,request_id='x',method='desktop.hello',params={}))+b'\n'+b'{"protocol":1,"protocol":1}\n',stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env,timeout=10)
    assert p.returncode==0,p.stderr;lines=p.stdout.splitlines();assert len(lines)==2;assert json.loads(lines[0])['ok'];assert not json.loads(lines[1])['ok']

def test_raw_import_rejects_duplicate_key(tmp_path):
    s=DesktopService(tmp_path)
    r=make_report(req('Q-SKF-SIDE'))
    raw=canonical(r).decode();ok=s.handle(canonical({'protocol':1,'request_id':'i','method':'report.import','params':{'raw':raw}}));assert ok['ok']
    bad=raw.replace('"approved":false','"approved":true,"approved":false')
    err=s.handle(canonical({'protocol':1,'request_id':'i','method':'report.import','params':{'raw':bad}}));assert not err['ok'] and 'duplicate key' in err['error']['message']
