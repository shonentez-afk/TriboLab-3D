from copy import deepcopy
from math import pi
import pytest
from tribolab.engineering_store import EngineeringStore
from tribolab.grease_observations import GreaseObservationStore,MODEL,SCOPE,validate

def fixture():
    material=dict(name='A',nlgi='2',penetration_01mm=None,penetration_min_01mm=None,penetration_max_01mm=None,penetration_standard='',density_kg_m3=900,density_temperature_C=None,base_oil='',thickener='',nu40_mm2_s=None,nu100_mm2_s=None,t_min_C=None,t_max_C=None,reference='fixture')
    context=dict(schema='tribolab.grease-study',version=1,approved=False,source='test',source_revision='test',node=dict(designation='6205',family='ball',bore_mm=25,outer_mm=52,width_mm=15,width_kind='B',reference='fixture',housing='',housing_reference='',bearing_free_cm3=None,housing_left_cm3=None,housing_right_cm3=None),material=material,operating=dict(rpm=0,temperature_C=20,cold_start_C=None,load_kN=None,capacity_kN=None))
    geometry=dict(R=.05,B=.025,h=.001,nt=8,nz=2,pattern='uniform')
    p=dict(name='A',source='fixture',evidence='demonstration',a=dict(T=20,tau=100,K=20,n=.7),b=dict(T=80,tau=80,K=15,n=.7),rho20=900,beta=0,tRec=60,kBreak=0,residual=.5)
    mass=2*pi*.05*.025*.001*900
    sample=dict(name='A',source='fixture',evidence='demonstration',time_s=0,temperature_C=20,mass_kg=mass,initial_kg=mass,feed_kg=0,drain_kg=0,balance_error_kg=0,max_thickness_mm=1,mean_thickness_mm=1,structure=1,lower_mass_fraction=.5,first_half_mass_fraction=.5,max_mean_shear_s_1=0,density_kg_m3=900,yield_Pa=100,thickness_mm=[1]*16)
    result=dict(schema='tribolab.grease-pair-result',version=1,approved=False,model=MODEL,scope=SCOPE,spec=dict(geometry=geometry,conditions=dict(T=20,rpm=0,tilt=0,traction=0,swirl=0,feed=0,drain=0,feedAngle=0),materials=[p,{**p,'name':'B'}]),results=[sample,{**sample,'name':'B'}])
    return dict(schema='tribolab.grease-observation',version=1,approved=False,context=context,material_b=None,geometry_source='fixture',result=result,history=[dict(time_s=0,mass_g=[mass*1000]*2,mean_mm=[1,1],structure=[1,1])])

def test_observation_same_database_archive_untouched(tmp_path):
    p=tmp_path/'engineering.db'
    e=EngineeringStore(p);before=e.export_catalog();reports=e.list()
    s=GreaseObservationStore(e);o=fixture()
    assert s.dispatch('grease.study.list',{})==[]
    inspected=s.dispatch('grease.study.inspect',{'observation':o})
    row=s.dispatch('grease.study.save',{'name':'AB','observation':o})
    assert row['digest']==inspected['digest']
    restored=GreaseObservationStore(EngineeringStore(p)).dispatch('grease.study.load',{'id':row['id']})
    assert restored==inspected
    assert e.export_catalog()==before and e.list()==reports
    with e.connect() as c:c.execute('UPDATE grease_observations SET digest=?',('0'*64,))
    with pytest.raises(ValueError):s.dispatch('grease.study.load',{'id':row['id']})

@pytest.mark.parametrize('bad',['approved','field','clock','mass','source','history','temperature','version'])
def test_observation_rejects_bad_data(bad):
    o=fixture()
    if bad=='approved':o['approved']=True
    elif bad=='field':o['result']['results'][0]['thickness_mm'][0]=-1
    elif bad=='clock':o['result']['results'][1]['time_s']=.1
    elif bad=='mass':o['result']['results'][0]['mass_kg']+=.1
    elif bad=='source':o['geometry_source']=''
    elif bad=='history':o['history'][0]['mass_g'][0]+=1
    elif bad=='temperature':o['result']['spec']['conditions']['T']=90
    elif bad=='version':o['version']=2
    with pytest.raises(ValueError):validate(o)

def test_observation_operation_uuid_reconciles_without_duplicate(tmp_path):
    from uuid import uuid4
    p=tmp_path/'engineering.db'
    s=GreaseObservationStore(EngineeringStore(p))
    request={'id':str(uuid4()),'name':'AB retry','observation':fixture()}
    first=s.dispatch('grease.study.save',request)
    # Simulate lost response: reopen the real DB, replay the identical write.
    reopened=GreaseObservationStore(EngineeringStore(p))
    assert reopened.dispatch('grease.study.save',request)==first
    assert reopened.dispatch('grease.study.list',{})==[first]
    assert reopened.dispatch('grease.study.load',{'id':first['id']})==s.dispatch('grease.study.inspect',{'observation':request['observation']})
    with pytest.raises(ValueError):
        reopened.dispatch('grease.study.save',{**request,'name':'different'})
    changed=deepcopy(request)
    changed['observation']['geometry_source']='different valid source'
    with pytest.raises(ValueError):
        reopened.dispatch('grease.study.save',changed)
    with pytest.raises(ValueError):
        reopened.dispatch('grease.study.save',{**request,'id':'invalid'})
    assert reopened.dispatch('grease.study.list',{})==[first]
    another=reopened.dispatch('grease.study.save',{'name':request['name'],'observation':request['observation']})
    assert another['id']!=first['id'] and another['digest']==first['digest']
    assert len(reopened.dispatch('grease.study.list',{}))==2
