from copy import deepcopy
from hashlib import sha256
from base64 import b64encode
import gzip
import json
import subprocess
import sys
import pytest
from tribolab.desktop import DesktopService
from tribolab.protocol import canonical
from tribolab.grease_penetration import validate,STUDY_SCHEMA,MODEL,SCOPE,LIMITATIONS,UNITS,SCHEMA
from tribolab.backup import SCHEMA_V5,SCHEMA_V6,unpack
from test_grease_l1_report import request,linked
from test_backup import merge,raw,filled

def fixture(a=None,b=None,t=5):
    if a is None:a=request()['spec']['context']['material']
    ms=[deepcopy(a)]+([deepcopy(b)] if b is not None else [])
    samples=[];readings=[]
    for i,m in enumerate(ms):
        # Synthetic independent reference, with a different end time in B.
        h=[25,27,29] if i==0 else [18,20,22]
        rows=[dict(t=0,h=[0,0,0]),dict(t=2,h=[10,12,14] if i==0 else [8,10,12]),dict(t=5,h=h)]
        samples.append(dict(material=m['name'].strip(),material_reference=m['reference'],lot='QA lot '+str(i),source='Synthetic QA only',rows=rows))
        if t==5:v=h;mean=27 if i==0 else 20;sd=2;exact=True
        elif t==1:v=[5,6,7] if i==0 else [4,5,6];mean=6 if i==0 else 5;sd=1;exact=False
        else:raise AssertionError('unsupported fixture time')
        readings.append(dict(material=m['name'].strip(),t=t,h=v,mean_mm=mean,penetration_01mm=10*mean,sd_mm=sd,min_mm=min(v),max_mm=max(v),exact=exact))
    study=dict(schema=STUDY_SCHEMA,model=MODEL,approved=False,protocol=dict(method='QA protocol',cone='QA drawing',mass_g=150,cup_mm=70,depth_mm=65,T_C=25,state='worked60',strokes=60,instrument='QA calibration',scope=SCOPE),
        samples=samples,maxTime=5,units=dict(UNITS),limitations=LIMITATIONS)
    return dict(schema=SCHEMA,version=1,approved=False,materials=ms,study=study,time_s=t,readings=readings)

def test_independent_exact_and_interpolated_readings():
    a=request()['spec']['context']['material'];b=dict(a,name='QA B')
    for t in (1,5):
        e=fixture(a,b,t)
        assert validate(e)==e
    assert fixture(a,b,1)['readings'][1]['penetration_01mm']==50

@pytest.mark.parametrize('bad',['approved','version','source','lot','binding','time','row_order','bottom','strokes','maxTime','mean','sd','exact','units','shape'])
def test_pen_rejects_inconsistent_evidence(bad):
    e=fixture()
    if bad=='approved':e['approved']=True
    elif bad=='version':e['version']=True
    elif bad=='source':e['study']['samples'][0]['source']=''
    elif bad=='lot':e['study']['samples'][0]['lot']=''
    elif bad=='binding':e['materials'][0]['reference']='different source'
    elif bad=='time':e['time_s']=6
    elif bad=='row_order':e['study']['samples'][0]['rows'][2]['t']=2
    elif bad=='bottom':e['study']['samples'][0]['rows'][2]['h'][2]=65
    elif bad=='strokes':e['study']['protocol']['strokes']=59
    elif bad=='maxTime':e['study']['maxTime']=6
    elif bad=='mean':e['readings'][0]['mean_mm']+=1
    elif bad=='sd':e['readings'][0]['sd_mm']+=1
    elif bad=='exact':e['readings'][0]['exact']=False
    elif bad=='units':e['study']['units']['h']='cm'
    elif bad=='shape':e['study']['extra']='invented'
    with pytest.raises(ValueError):validate(e)

def test_pen_archive_restart_idempotence_and_portable_import(tmp_path):
    a=DesktopService(tmp_path/'a');before=a.engineering.export_catalog()
    e=fixture(t=1);params={'raw':raw(e),'name':'QA pen'}
    saved=a.dispatch('grease.pen.save',params)
    assert a.dispatch('grease.pen.save',params)==saved
    assert len(a.dispatch('grease.pen.list',{}))==1
    row=saved['record'];assert row['digest']==saved['digest']
    assert json.loads(saved['raw'])==e
    proc=subprocess.run([sys.executable,'-m','tribolab.desktop','--db-root',str(tmp_path/'a')],
        input=canonical(dict(protocol=1,request_id='pen',method='grease.pen.load',params={'id':row['id']}))+b'\n',
        capture_output=True,timeout=60,check=True)
    wire=json.loads(proc.stdout);assert wire['ok'],wire
    assert wire['result']==saved
    b=DesktopService(tmp_path/'b')
    assert b.dispatch('grease.pen.inspect',{'raw':saved['raw']})=={k:saved[k] for k in ('raw','digest')}
    assert b.dispatch('grease.pen.list',{})==[]
    imported=b.dispatch('grease.pen.save',{'raw':saved['raw'],'name':'Imported'})
    assert imported['digest']==saved['digest']
    assert a.engineering.export_catalog()==before
    with b.engineering.connect() as c:c.execute('UPDATE grease_penetrations SET digest=?',('0'*64,))
    with pytest.raises(ValueError):b.dispatch('grease.pen.load',{'id':imported['record']['id']})

def test_l1_v2_embedded_pen_preserves_v1_and_binding(tmp_path):
    svc=DesktopService(tmp_path/'a');req=linked(svc)
    v1=svc.dispatch('grease.l1.prepare',req)
    assert json.loads(v1['raw'])['version']==1
    assert svc.dispatch('grease.l1.prepare',{**req,'pen_link':None})==v1
    a=req['spec']['context']['material'];b=dict(a,name='QA B')
    req['spec']['material_b']=b
    pen=svc.dispatch('grease.pen.save',{'name':'QA pen AB','raw':raw(fixture(a,b))})
    req['pen_link']={k:pen['record'][k] for k in ('id','digest')}
    v2=svc.dispatch('grease.l1.prepare',req);obj=json.loads(v2['raw'])
    assert obj['version']==2 and obj['pen_record']['payload']==pen['raw']
    assert obj['pen_record']['digest']==pen['digest']
    other=DesktopService(tmp_path/'other')
    assert other.dispatch('grease.pen.list',{})==[]
    assert other.dispatch('grease.l1.inspect',{'raw':v2['raw']})==v2
    imported=other.dispatch('grease.l1.save',{'raw':v2['raw'],'name':'Portable'})
    assert other.dispatch('grease.l1.load',{'id':imported['id']})==v2
    assert other.dispatch('backup.export',{})['schema']==SCHEMA_V6
    for patch in ('reference','pair','digest'):
        bad=deepcopy(req)
        if patch=='reference':bad['spec']['material_b']['reference']='other'
        elif patch=='pair':bad['spec']['material_b']=None
        else:bad['pen_link']['digest']='0'*64
        with pytest.raises(ValueError):svc.dispatch('grease.l1.prepare',bad)
    bad=deepcopy(obj);bad['pen_record']['digest']='0'*64
    with pytest.raises(ValueError):other.dispatch('grease.l1.inspect',{'raw':raw(bad)})
    bad=deepcopy(obj);e=json.loads(bad['pen_record']['payload']);e['readings'][0]['penetration_01mm']+=1
    bad['pen_record']['payload']=raw(e);bad['pen_record']['digest']=sha256(canonical(e)).hexdigest()
    with pytest.raises(ValueError):other.dispatch('grease.l1.inspect',{'raw':raw(bad)})

def test_backup_v6_roundtrip_old_v5_and_atomic_rejection(tmp_path):
    a=filled(tmp_path/'a');req=linked(a)
    report=a.dispatch('grease.l1.prepare',req)
    a.dispatch('grease.l1.save',{'raw':report['raw'],'name':'Legacy L1'})
    v5=a.dispatch('backup.export',{});assert v5['schema']==SCHEMA_V5
    pen=a.dispatch('grease.pen.save',{'raw':raw(fixture(req['spec']['context']['material'])),'name':'QA pen'})
    req['pen_link']={k:pen['record'][k] for k in ('id','digest')}
    v2=a.dispatch('grease.l1.prepare',req)
    saved=a.dispatch('grease.l1.save',{'raw':v2['raw'],'name':'L1 with pen'})
    v6=a.dispatch('backup.export',{});assert v6['schema']==SCHEMA_V6
    b=DesktopService(tmp_path/'b')
    assert merge(b,v6)['plan']['grease_penetrations']=={'add':1,'skip':0}
    assert b.dispatch('backup.export',{})==v6
    assert b.dispatch('grease.pen.load',{'id':pen['record']['id']})==pen
    assert b.dispatch('grease.l1.load',{'id':saved['id']})==v2
    assert merge(b,v6)['plan']['grease_penetrations']=={'add':0,'skip':1}
    merge(b,v5);assert b.dispatch('backup.export',{})==v6
    _,rows,_=unpack(raw(v6));e=json.loads(rows['grease_penetrations'][0]['payload'])
    e['readings'][0]['mean_mm']+=1
    rows['grease_penetrations'][0]['payload']=raw(e)
    rows['grease_penetrations'][0]['digest']=sha256(canonical(e)).hexdigest()
    body=canonical(dict(schema=SCHEMA_V6,tables=rows))
    tampered=dict(schema=SCHEMA_V6,codec='gzip+base64',sha256=sha256(body).hexdigest(),
        counts={k:len(v) for k,v in rows.items()},content_base64=b64encode(gzip.compress(body,mtime=0)).decode())
    with pytest.raises(ValueError):merge(b,tampered)
    assert b.dispatch('backup.export',{})==v6
