import copy
import hashlib
import json
import math
import os
import subprocess
import sys
from pathlib import Path
import pytest
from pydantic import ValidationError
from tribolab.units import Quantity
from tribolab.model import DoseRequest
from tribolab.calculate import calculate
from tribolab.protocol import canonical,handle,snapshot,verify

# Shared demo is importable from the repository root in CI and local runs.
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from examples.demo import fixture,v

@pytest.mark.parametrize('D,B,d,family,a,b',[(62,16,30,'ball',4.96,1.984),(110,28,60,'spherical',15.4,6.16),(90,20,50,'cylindrical',9,3.6),(180,46,100,'spherical',41.4,16.56)])
def test_golden_doses(D,B,d,family,a,b):
    for path,expected in [('side',a),('ring',b)]:
        x=fixture(path);x.update(outer=v(D,'mm'),width=v(B,'mm'),bore=v(d,'mm'),family=family)
        r=calculate(DoseRequest.model_validate(x))
        assert r.dose.value==pytest.approx(expected,rel=1e-10)
        assert not r.production_approved and r.status=='conditional'

@pytest.mark.parametrize('unit,value,target,expected',[('mm',180,'m',.18),('g',60,'kg',.06),('cm3',200,'m3',.0002),('g/cm3',.9,'kg/m3',900),('rpm',500,'rad/s',2*math.pi*500/60),('degC',25,'K',298.15),('delta_degC',15,'delta_K',15),('kN',3.7,'N',3700),('N*m',.6,'N*m',.6),('h',1,'s',3600)])
def test_units(unit,value,target,expected):
    assert Quantity(value=value,unit=unit).to(target).value==pytest.approx(expected)

@pytest.mark.parametrize('unit,value,target',[('mm',1,'g'),('degC',25,'delta_K'),('rpm',1,'N'),('g',1,'cm3')])
def test_incompatible(unit,value,target):
    with pytest.raises(ValueError):Quantity(value=value,unit=unit).to(target)

@pytest.mark.parametrize('path,percent',[('side',56.3333333333),('ring',42.5333333333)])
def test_fill(path,percent):
    r=calculate(DoseRequest.model_validate(fixture(path)))
    assert r.fill.requested_fill_percent==pytest.approx(percent)
    assert r.fill.total_mass_g==pytest.approx(60+r.dose.value)
    assert r.fill.overflow_cm3==0

def test_overflow():
    x=fixture();x['fill']['mass']=v(180,'g')
    r=calculate(DoseRequest.model_validate(x));assert r.fill.requested_fill_percent>100 and r.fill.overflow_cm3>0
    assert r.fill.total_mass_g==pytest.approx(221.4)

@pytest.mark.parametrize('field',['serviceable','open_bearing','path_confirmed'])
def test_blocked(field):
    x=fixture();x[field]=False;r=calculate(DoseRequest.model_validate(x));assert r.status=='out_of_domain' and r.dose is None

@pytest.mark.parametrize('field,value',[('outer',v(50,'mm')),('width',v(-1,'mm')),('width',v(1,'g')),('width_kind','T'),('outer',v(float('nan'),'mm')),('outer',v('180','mm')),('outer',v(float('inf'),'mm'))])
def test_invalid_geometry(field,value):
    x=fixture();x[field]=value
    with pytest.raises((ValueError,ValidationError)):DoseRequest.model_validate(x)

@pytest.mark.parametrize('family,width_kind',[('tapered','T'),('thrust','H')])
def test_width_kind(family,width_kind):
    x=fixture();x.update(family=family,width_kind=width_kind)
    assert calculate(DoseRequest.model_validate(x)).dose.value==pytest.approx(41.4)

def test_unknown_engineering_and_provenance():
    x=fixture();x['scenario']='engineering';assert calculate(DoseRequest.model_validate(x)).status=='missing_input'
    x['path_confirmed']=True;assert 'confirmed_geometry' in calculate(DoseRequest.model_validate(x)).missing
    x['scenario']='training';x['outer']['evidence']['origin']='unknown';assert calculate(DoseRequest.model_validate(x)).dose is None

def test_absolute_zero():
    with pytest.raises(ValueError):Quantity(value=-274,unit='degC')

def test_snapshot_and_tamper():
    x=fixture();s=snapshot(DoseRequest.model_validate(x));assert verify(s)['valid']
    assert snapshot(DoseRequest.model_validate(json.loads(json.dumps(x))))==s
    t=copy.deepcopy(s);t['result']['dose']['value']=99;assert verify(t)['reason']=='hash_mismatch'
    payload={k:v for k,v in t.items() if k!='sha256'};t['sha256']=hashlib.sha256(canonical(payload)).hexdigest();assert not verify(t)['valid']

def req(method,params=None):return canonical({'protocol':1,'request_id':'test','method':method,'params':params or {}})

def test_ipc_recovery():
    assert handle(b'{"protocol":2}')['error']['code']=='unsupported_protocol'
    assert not handle(b'{"protocol":1,"protocol":1}')['ok']
    assert not handle(b'{"protocol":1,"request_id":"a","method":"hello","params":{"x":NaN}}')['ok']
    assert not handle(b'{"protocol":1,"request_id":"\\ud800","method":"hello"}')['ok']
    assert handle(req('hello'))['ok']
    assert handle(req('calculate',fixture()))['result']['dose']['value']==pytest.approx(41.4)
    s=handle(req('snapshot.make',fixture()))['result'];assert handle(req('snapshot.verify',s))['result']['valid']
    assert not handle(req('unknown'))['ok']

def test_process():
    env={**os.environ,'PYTHONPATH':str(Path(__file__).resolve().parents[1]/'engine')}
    data=b'bad json\n'+req('hello')+b'\n'+req('calculate',fixture('ring'))+b'\n'
    p=subprocess.run([sys.executable,'-m','tribolab.protocol'],input=data,capture_output=True,env=env,check=True,timeout=10)
    bad,hello,dose=map(json.loads,p.stdout.splitlines());assert not bad['ok'] and hello['ok'] and dose['result']['dose']['value']==pytest.approx(16.56)
    assert not p.stderr
