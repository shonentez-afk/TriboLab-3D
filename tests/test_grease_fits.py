from copy import deepcopy
import pytest
from tribolab.desktop import DesktopService
from tribolab.grease_fits import validate_fit
from tribolab.backup import SCHEMA_V3, SCHEMA_V2, SCHEMA
from test_grease_observations import fixture
from test_backup import filled, raw, merge

def evidence():
    m=fixture()['context']['material']
    pts=[[g,200+30*g**.7] for g in [.1,1,5,20,100,500]]
    return dict(schema='tribolab.hb-fit',version=1,approved=False,material=m,temperature_C=25,source='synthetic QA',points=pts,fit=dict(tau=200,K=30,n=.7,rmse_Pa=0,gamma_min=.1,gamma_max=500,points=len(pts),approved=False))

def test_hb_persist_content_binding_and_deduplicate(tmp_path):
    svc=DesktopService(tmp_path/'a');o=evidence()
    catalog=svc.engineering.export_catalog()
    row=svc.dispatch('grease.fit.save',{'evidence':o})
    assert svc.dispatch('grease.fit.save',{'evidence':o})==row
    svc=DesktopService(tmp_path/'a')
    assert svc.dispatch('grease.fit.find',{'material':o['material']})==[row]
    assert svc.dispatch('grease.fit.load',{'id':row['id'],'material':o['material']})=={'evidence':o,'digest':row['digest']}
    altered={**o['material'],'reference':'new TDS'}
    assert svc.dispatch('grease.fit.find',{'material':altered})==[]
    with pytest.raises(ValueError):svc.dispatch('grease.fit.load',{'id':row['id'],'material':altered})
    assert svc.engineering.export_catalog()==catalog
    with svc.engineering.connect() as c:c.execute('UPDATE grease_hb_fits SET digest=?',('0'*64,))
    with pytest.raises(ValueError):svc.dispatch('grease.fit.load',{'id':row['id'],'material':o['material']})

@pytest.mark.parametrize('bad',['approved','rmse','points','source','temperature','gamma','material'])
def test_bad_fit_rejected(bad):
    o=evidence()
    if bad=='approved':o['approved']=True
    elif bad=='rmse':o['fit']['rmse_Pa']=2
    elif bad=='points':o['fit']['points']=5
    elif bad=='source':o['source']=''
    elif bad=='temperature':o['temperature_C']=301
    elif bad=='gamma':o['fit']['gamma_min']=1
    elif bad=='material':o['material']['name']=''
    with pytest.raises(ValueError):validate_fit(o)

def test_backup_v3_and_v1_v2_coexist(tmp_path):
    a=filled(tmp_path/'a');v1=a.dispatch('backup.export',{})
    assert v1['schema']==SCHEMA
    obs=fixture();saved=a.dispatch('grease.study.save',{'name':'AB','observation':obs})
    v2=a.dispatch('backup.export',{});assert v2['schema']==SCHEMA_V2
    o=evidence();row=a.dispatch('grease.fit.save',{'evidence':o})
    out=a.dispatch('backup.export',{})
    assert out['schema']==SCHEMA_V3 and out['counts']['grease_hb_fits']==1 and out['counts']['grease_observations']==1
    b=DesktopService(tmp_path/'b')
    preview=b.dispatch('backup.preview',{'raw':raw(out)})
    assert preview['plan']['grease_hb_fits']=={'add':1,'skip':0}
    assert b.dispatch('grease.fit.find',{'material':o['material']})==[]
    assert merge(b,out)['plan']==preview['plan']
    assert b.dispatch('backup.export',{})==out
    assert b.dispatch('grease.fit.load',{'id':row['id'],'material':o['material']})['evidence']==o
    assert b.dispatch('grease.study.load',{'id':saved['id']})['observation']==obs
    assert merge(b,v1)['plan']['catalog']=={'add':0,'skip':1}
    assert merge(b,v2)['plan']['grease_observations']=={'add':0,'skip':1}
    assert b.dispatch('backup.export',{})==out
    assert merge(b,out)['plan']['grease_hb_fits']=={'add':0,'skip':1}
    with b.engineering.connect() as c:c.execute('UPDATE grease_hb_fits SET material_digest=?',('0'*64,))
    with pytest.raises(ValueError):b.dispatch('backup.export',{})
