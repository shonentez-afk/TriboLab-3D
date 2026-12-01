"""P2-B: geometry is illustration only, context guards and replay are authoritative."""
from copy import deepcopy
import json
from pathlib import Path
import pytest
from tribolab.assembly import Assembly,Port,TEMPLATES,ASSEMBLY_REV,scene_binding
from tribolab.multicalc import MultiInput,make_report,verify_report,BEARINGS,GREASES,METHODS
from tribolab.engineering_store import EngineeringStore,SaveReport,SaveCatalog,CatalogBundle
from tribolab.desktop import DesktopService
from tribolab.protocol import canonical

B={**BEARINGS[0],'serviceable':True,'side':True,'ring':True,'housing_applicable':True,'metal_cage':True}
REF={k:B[k] for k in ('designation','family','bore_mm','outer_mm','width_mm')}
PORT={'state':'installed','reference':'Synthetic fixture: actual route confirmed for test only'}
A={'family':'split','designation':'QA split','reference':'Synthetic known disjoint cavities, not measured OEM data','origin':'assumed','bearing_ref':REF,'seal':'labyrinth','end_cover':'none','preferred_route':'side_left','seal_zone':'seal_left','ports':{k:PORT for k in ('side_left','ring','seal_left','escape')},'bearing_volume':200,'housing_left_volume':40,'housing_right_volume':60,'seal_left_volume':12,'seal_right_volume':8}


def calc(mid='Q-HOUSING-SIDE',params=None,assembly=A,bearing=B):
    p={'bearing_volume':200,'housing_volume':100} if params is None and mid.startswith('Q-HOUSING-') else (params or {})
    return make_report(MultiInput.model_validate(dict(bearing=bearing,grease=GREASES[0],rpm=500,temperature_c=60,methods=[dict(id=mid,params=p,conditions_confirmed=True)],assembly=assembly)))


def result(*args,**kwargs):return calc(*args,**kwargs)['results'][0]


def test_assembly_fill_independent_of_mesh():
    s=calc();r=calc('Q-HOUSING-RING')
    assert s['revision']==ASSEMBLY_REV and s['input']['assembly']['bearing_ref']==REF
    assert s['results'][0]['value']==pytest.approx(216)
    assert r['results'][0]['value']==pytest.approx(198)
    assert s['results'][0]['scene']['route']=='side_left' and r['results'][0]['scene']['route']=='ring'
    assert s['approved'] is False and verify_report(s)==s


@pytest.mark.parametrize('changes,status',[({'family':'unknown'},'missing_input'),({'family':'flange4'},'out_of_domain'),({'bearing_ref':None},'missing_input'),({'housing_left_volume':None},'missing_input'),({'reference':'','origin':'unknown','bearing_volume':None,'housing_left_volume':None,'housing_right_volume':None,'seal_left_volume':None,'seal_right_volume':None},'missing_input'),({'ports':{}},'missing_input'),({'ports':{'side_left':{'state':'plugged','reference':'QA plug'}}},'out_of_domain'),({'ports':{'side_left':{'state':'prepared','reference':'QA drilled boss'}}},'out_of_domain'),({'ports':{'side_left':{'state':'not_present','reference':'QA inspection'}}},'out_of_domain')])
def test_assembly_context_guard(changes,status):
    assert result(assembly={**A,**changes})['status']==status


def test_no_housing_wrong_bearing_and_wrong_volume():
    assert result(assembly={'family':'bare'})['status']=='out_of_domain'
    assert result(bearing={**B,'designation':'other'})['status']=='out_of_domain'
    assert result(params={'bearing_volume':200,'housing_volume':101})['status']=='out_of_domain'


def test_different_routes_and_seal_not_bearing():
    assert result('Q-SKF-SIDE',{},A)['value']==pytest.approx(41.4)
    assert result('Q-SKF-RING',{},A)['value']==pytest.approx(16.56)
    b={**A,'ports':{'seal_left':PORT},'preferred_route':'unknown'}
    assert result('Q-SKF-SIDE',{},b)['status']=='missing_input'
    assert result('Q-SKF-RING',{},b)['status']=='missing_input'
    assert result('Q-SEAL-FILL',{'volume':12,'fraction':50,'distinct_zone':'yes'},b)['value']==pytest.approx(5.4)
    assert result('Q-SEAL-FILL',{'volume':8,'fraction':50,'distinct_zone':'yes'},b)['status']=='out_of_domain'
    assert result('Q-SKF-RING',{},A,{**B,'ring':False})['status']=='out_of_domain'


def test_side_selection_and_purge_outlet():
    b={**A,'ports':{**A['ports'],'side_right':PORT},'preferred_route':'unknown'}
    assert result('Q-SKF-SIDE',{},b)['status']=='missing_input'
    assert result('Q-SKF-SIDE',{}, {**b,'preferred_route':'side_right'})['scene']['route']=='side_right'
    params={'dose':40,'multiplier':3,'escape_confirmed':'yes','procedure_confirmed':'yes','reading_ref':'QA source fixture'}
    assert result('Q-PURGE',params)['status']=='conditional'
    assert result('Q-PURGE',params,{**A,'ports':{'side_left':PORT}})['status']=='missing_input'
    assert result('Q-PURGE',params,{**A,'ports':{'side_left':PORT,'escape':{'state':'plugged','reference':'QA'}}})['status']=='out_of_domain'


@pytest.mark.parametrize('data',[{'state':'installed'},{'state':'plugged','reference':' '},{'axis':[0.,0.,0.],'reference':'QA'},{'position_mm':[0.,0.],'reference':'QA'},{'position_mm':[0.,float('nan'),0.],'reference':'QA'}])
def test_port_evidence_and_coordinate_validation(data):
    with pytest.raises(ValueError):Port.model_validate(data)


def test_templates_do_not_define_capacities_or_ports():
    assert len(TEMPLATES)==8 and len({t['id'] for t in TEMPLATES})==8
    assert all(t['geometry_level']=='G1' and 'volume' not in t and 'ports' not in t for t in TEMPLATES)
    assert all(scene_binding(m)['revision']=='g1-assembly-1' for m in METHODS.values())
    assert len(METHODS)==100
    with pytest.raises(ValueError):Assembly.model_validate({'family':'bare','housing_left_volume':1,'origin':'assumed','reference':'QA'})
    with pytest.raises(ValueError):Assembly.model_validate({'family':'split','bearing_volume':10})


def test_persist_import_tamper_and_dev3_legacy(tmp_path):
    s=calc();store=EngineeringStore(tmp_path/'a.sqlite3');saved=store.save(SaveReport(name='QA assembly',report=s));assert store.load(saved['id'])['report']==s
    p=store.save_catalog(SaveCatalog(kind='assembly',data=A));assert p['data']['housing_left_volume']==40
    exported=store.export_catalog();assert exported['items'][0]['kind']=='assembly'
    other=EngineeringStore(tmp_path/'b.sqlite3');assert other.import_catalog(CatalogBundle.model_validate(exported))['added']==1
    assert other.import_catalog(CatalogBundle.model_validate(exported))['skipped']==1
    bad=deepcopy(s);bad['input']['assembly']['ports']['ring']['state']='plugged'
    with pytest.raises(ValueError):verify_report(bad)
    legacy=json.loads((Path(__file__).parent/'fixtures/p2_dev3_reference.json').read_text(encoding='utf-8'));assert legacy['sha256']=='72b626efc1fafa1f37740ce9749e4b75b980856909be2a44d6558fb09f442b52';assert verify_report(legacy)==legacy


def test_stdio_new_context(tmp_path):
    svc=DesktopService(tmp_path/'test')
    def rpc(m,p):return svc.handle(canonical(dict(protocol=1,request_id='1',method=m,params=p)))
    assert rpc('desktop.hello',{})['result']['revision']==ASSEMBLY_REV
    assert len(rpc('catalog.list',{})['result']['assembly_templates'])==8
    r=rpc('report.calculate',calc()['input']);assert r['ok'] and r['result']['revision']==ASSEMBLY_REV
    assert rpc('report.import',{'raw':json.dumps(r['result'],ensure_ascii=False)})['result']==r['result']
