"""P2-C studies: independent arithmetic checks, boundaries, immutable passports."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import pytest
from tribolab.multicalc import BEARINGS,GREASES,MultiInput,make_report,verify_report
from tribolab.workspace import SweepRequest,CalendarRequest,StudyImport,sweep,calendar,import_study
from tribolab.assembly import ASSEMBLY_REV, ASSEMBLY_REVISIONS
from tribolab.desktop import DesktopService
from tribolab.protocol import canonical

B={**BEARINGS[0],'serviceable':True,'side':True,'ring':True,'metal_cage':True}
REF='Synthetic reference for arithmetic QA only'
STLE=dict(housing_temp=60,dust='light_nonabrasive',moisture='below80',peak_vibration=1,orientation='horizontal',reading_ref=REF)
PLAN=dict(interval=600,hours_day=16,annual_hours=5000,dose=12,supports=2,ppr_days=14,basis_ref=REF)

def report(mid,params):
    r=make_report(MultiInput.model_validate(dict(bearing=B,grease=GREASES[0],rpm=500,temperature_c=60,methods=[dict(id=mid,params=params,conditions_confirmed=True)],assembly={'family':'bare'})))
    assert r['results'][0]['status']=='conditional',r
    return r
def request(r,mid='T-NKE-LIFE',axis='rpm',start=250,end=1000,points=4,confirmed=True):
    return SweepRequest(report=r,method_id=mid,axis=axis,start=start,end=end,points=points,range_confirmed=confirmed)

def test_sweep_nke_uses_kernel_and_preserves_base():
    base=report('T-NKE-LIFE',{'series':'spherical:222'});before=deepcopy(base)
    out=sweep(request(base))
    assert base==before==verify_report(base)
    assert out['base_sha256']==base['sha256']
    assert [p['x'] for p in out['points']]==[250,500,750,1000]
    assert [p['report']['results'][0]['value'] for p in out['points']]==pytest.approx([7300,3300,1966.6666667,1300])
    assert all(verify_report(p['report'])==p['report'] for p in out['points'])
    assert out['sha256']==sha256(canonical({k:v for k,v in out.items() if k!='sha256'})).hexdigest()

def test_stle_housing_temperature_distinct_and_domain_gaps():
    base=report('T-STLE-CATEGORIES',STLE)
    s=sweep(request(base,'T-STLE-CATEGORIES','housing_temp',60,90,3))
    assert [p['report']['results'][0]['value'] for p in s['points']]==pytest.approx([2400,1200,480])
    assert all(p['report']['input']['temperature_c']==60 for p in s['points'])
    s=sweep(request(base,'T-STLE-CATEGORIES','rpm',500,1500,3))
    assert s['points'][-1]['report']['results'][0]['value'] is None
    assert s['points'][-1]['report']['results'][0]['status']=='out_of_domain'

def test_no_manual_sweep_or_unconfirmed_range():
    base=report('T-NKE-LIFE',{'series':'spherical:222'})
    for req in [request(base,'T-SKF'),request(base,axis='temperature_c'),request(base,confirmed=False),request(base,start=1000,end=500)]:
        with pytest.raises(ValueError):sweep(req)
    old=json.loads((Path(__file__).parent/'fixtures/p2_dev3_reference.json').read_text(encoding='utf-8'))
    with pytest.raises(ValueError):sweep(request(old))
    bad=deepcopy(base);bad['results'][0]['value']=999
    with pytest.raises(ValueError):sweep(request(bad))

def plan_request(r,mode='interval',days=150,confirmed=True):
    return CalendarRequest(report=r,last_service_date='2026-01-01',horizon_days=days,mode=mode,assumptions_confirmed=confirmed)

def test_calendar_discrete_events_and_early_ppr():
    r=report('PLAN-WORK',PLAN);before=deepcopy(r)
    direct=calendar(plan_request(r));early=calendar(plan_request(r,'ppr'))
    assert direct['events_per_support']==4 and direct['total_operations']==8 and direct['total_g']==96
    assert direct['events'][0]['elapsed_days']==37.5 and direct['events'][-1]['operating_hours']==2400
    assert early['schedule_spacing_days']==28 and early['events_per_support']==5 and early['total_g']==120
    assert early['events'][0]['operating_hours']==448
    assert r==before==verify_report(r)
    assert calendar(plan_request(r,days=1))['events']==[]

def test_calendar_blocked_if_ppr_late_or_too_many_events():
    with pytest.raises(ValueError):calendar(plan_request(report('PLAN-WORK',{**PLAN,'ppr_days':60}),'ppr'))
    with pytest.raises(ValueError):calendar(plan_request(report('PLAN-WORK',{**PLAN,'interval':1})))
    with pytest.raises(ValueError):calendar(plan_request(report('PLAN-WORK',PLAN),confirmed=False))

def test_stdio_dispatch_study(tmp_path):
    svc=DesktopService(tmp_path)
    base=report('T-NKE-LIFE',{'series':'spherical:222'})
    result=svc.dispatch('report.sweep',request(base).model_dump())
    assert result['schema']=='tribolab-sweep/1'
    r=report('PLAN-WORK',PLAN)
    assert svc.dispatch('plan.calendar',plan_request(r).model_dump())['total_g']==96


def test_study_roundtrip_and_tamper(tmp_path):
    svc=DesktopService(tmp_path)
    r=report('T-NKE-LIFE',{'series':'spherical:222'})
    st=sweep(request(r))
    assert svc.dispatch('study.import',dict(report=r,raw=json.dumps(st)))==st
    bad=deepcopy(st);bad['points'][1]['report']['results'][0]['value']=123
    with pytest.raises(ValueError):svc.dispatch('study.import',dict(report=r,raw=json.dumps(bad)))
    other=report('PLAN-WORK',PLAN)
    with pytest.raises(ValueError):svc.dispatch('study.import',dict(report=other,raw=json.dumps(st)))
    cal=calendar(plan_request(other))
    assert svc.dispatch('study.import',dict(report=other,raw=json.dumps(cal)))==cal
    bad=deepcopy(cal);bad['events'][0]['total_g']=999
    with pytest.raises(ValueError):svc.dispatch('study.import',dict(report=other,raw=json.dumps(bad)))
    with pytest.raises(ValueError):svc.dispatch('study.import',dict(report=r,raw='{"schema":1,"schema":2}'))

def test_xlsx_verified_numeric_text_and_historical(tmp_path):
    from base64 import b64decode
    from io import BytesIO
    from zipfile import ZipFile
    from xml.etree import ElementTree as ET
    svc=DesktopService(tmp_path)
    r=report('PLAN-WORK',{**PLAN,'basis_ref':'=2+2'})
    x=svc.dispatch('report.xlsx',r)
    raw=b64decode(x['content_base64'])
    assert x['sha256']==sha256(raw).hexdigest() and x['report_sha256']==r['sha256']
    ns={'s':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
    with ZipFile(BytesIO(raw)) as z:
        assert z.testzip() is None
        for name in z.namelist():ET.fromstring(z.read(name))
        book=ET.fromstring(z.read('xl/workbook.xml'))
        assert len(book.findall('.//s:sheet',ns))==5
        inputs=ET.fromstring(z.read('xl/worksheets/sheet2.xml'))
        assert any(c.get('t')=='inlineStr' and c.findtext('.//s:t',namespaces=ns)=='=2+2' for c in inputs.findall('.//s:c',ns))
        results=ET.fromstring(z.read('xl/worksheets/sheet3.xml'))
        c=results.find('.//s:c[@r="C2"]',ns)
        assert c is not None and float(c.findtext('s:v',namespaces=ns))==r['results'][0]['value']
        assert not any(ET.fromstring(z.read(n)).findall('.//s:f',ns) for n in z.namelist() if n.startswith('xl/worksheets/'))
    old=json.loads((Path(__file__).parent/'fixtures/p2_dev3_reference.json').read_text(encoding='utf-8'))
    assert svc.dispatch('report.xlsx',old)['report_sha256']==old['sha256']
    bad=deepcopy(r);bad['results'][0]['value']=123
    with pytest.raises(ValueError):svc.dispatch('report.xlsx',bad)

@pytest.mark.parametrize('revision',ASSEMBLY_REVISIONS)
def test_study_access_current_and_historical_roundtrip(revision):
    # Every supported revision must reproduce its original studies. Only the
    # actual current revision may generate a new study, never an old passport.
    nke=report('T-NKE-LIFE',{'series':'spherical:222'})
    base=make_report(MultiInput.model_validate(nke['input']),revision)
    plan=make_report(MultiInput.model_validate(report('PLAN-WORK',PLAN)['input']),revision)
    before=deepcopy((base,plan))
    req=request(base);calreq=plan_request(plan)
    current=revision==ASSEMBLY_REV
    st=sweep(req,replay=not current);cal=calendar(calreq,replay=not current)
    assert [pt['x'] for pt in st['points']]==[250,500,750,1000]
    assert [pt['report']['results'][0]['value'] for pt in st['points']]==[7300,3300,1966.6666666666665,1300]
    assert all(verify_report(pt['report'])==pt['report'] for pt in st['points'])
    assert cal['total_g']==96
    assert import_study(StudyImport(report=base,raw=json.dumps(st)))==st
    assert import_study(StudyImport(report=plan,raw=json.dumps(cal)))==cal
    if not current:
        with pytest.raises(ValueError):sweep(req)
        with pytest.raises(ValueError):calendar(calreq)
    assert (base,plan)==before
