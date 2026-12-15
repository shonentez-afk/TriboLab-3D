"""Read-only 4G integration scenarios; never a source of OEM volumes or norms.

Run against the source engine or the extracted, accepted wheel:
    PYTHONPATH=engine python scripts/check_engineer_4g_cases.py --output artifacts/engineer-4g.json
All storage is disposable; requests use the production desktop JSON envelope.
"""
import argparse
from copy import deepcopy
import json
from math import isclose
from pathlib import Path
from tempfile import TemporaryDirectory

from tribolab.desktop import DesktopService
from tribolab.multicalc import MultiInput
from tribolab.protocol import canonical


def require_close(actual, expected):
    assert isclose(actual, expected, rel_tol=1e-12, abs_tol=1e-10), (actual, expected)


def select(mid, **params):
    return dict(id=mid, params=params, conditions_confirmed=True)


def base(bearing, assembly, methods, *, rpm=1000, temperature=60, grease_compatible=None):
    return MultiInput.model_validate(dict(
        bearing=bearing, assembly=assembly, methods=methods, rpm=rpm,
        temperature_c=temperature, grease_compatible=grease_compatible,
        grease=dict(name='QA synthetic grease', density=.9, reference='QA fixture only; not a commercial TDS'),
    )).model_dump(mode='json')


def rpc(service, method, params=None):
    envelope=dict(protocol=1, request_id='4g-'+method, method=method, params=params or {})
    response=service.handle(canonical(envelope))
    assert response['ok'], response
    assert response['request_id']==envelope['request_id'], response
    return response['result']


def report(service, data):
    snapshot=deepcopy(data)
    preview=rpc(service,'method.preview',data)
    result=rpc(service,'report.calculate',data)
    assert rpc(service,'report.verify',result)==result
    assert result['approved'] is False and data==snapshot
    rows={r['method_id']:r for r in result['results']}
    for r in rows.values():
        assert r['production_approved'] is False
        if r['status']!='conditional':
            assert r['value'] is None, r
    return rows,preview['checks'],result['sha256']


def check(rows, mid, status, value=None, note=None):
    r=rows[mid]
    assert r['status']==status, r
    if value is not None:require_close(r['value'],value)
    else:assert r['value'] is None, r
    if note:assert note in ' '.join(r['notes']), r
    return {k:r[k] for k in ('status','value','kind','unit','trace','notes','production_approved')}


def quick(service, mid, shared, params, status, expected=None, note=None, context=None):
    request=dict(id=mid,shared=shared,params=params)
    if context is not None:request['context']=context
    r=rpc(service,'method.quick.calculate',request)
    assert r['status']==status, r
    assert r['scope']=='formula_only' and not r['production_approved'] and not r['applicability_verified'] and not r['report_compatible'],r
    if expected is not None:require_close(r['value'],expected)
    else:assert r['value'] is None,r
    if note:assert note in ' '.join(r['notes']),r
    return {k:r[k] for k in ('status','value','kind','unit','trace','notes','scope','production_approved','applicability_verified','report_compatible')}


def snl(service):
    kit=next(k for k in service.dispatch('catalog.list',{})['node_kits'] if k['id']=='skf-520-22220e')
    unknown=deepcopy(kit['draft'])
    volume_keys=('bearing_volume','housing_left_volume','housing_right_volume')
    assert all(unknown[k] is None for k in volume_keys),unknown
    assert unknown['origin']=='unknown' and unknown['bearing_ref'] is None
    assert unknown['ports']=={},unknown
    bearing=deepcopy(kit['bearing']);bearing.update(serviceable=True,side=True,ring=True,housing_applicable=True)
    assy=deepcopy(unknown)
    assy.update(origin='user',reference='QA synthetic installed context; not OEM confirmation',
                bearing_ref={k:bearing[k] for k in ('designation','family','bore_mm','outer_mm','width_mm')},
                preferred_route='side_left',ports={
                    'side_left':dict(state='installed',reference='QA synthetic side route'),
                    'ring':dict(state='installed',reference='QA synthetic ring route')})
    methods=[select('Q-HOUSING-SIDE',bearing_volume=100,housing_volume=150),
             select('Q-HOUSING-RING',bearing_volume=100,housing_volume=150),
             select('Q-SKF-SIDE'),select('Q-SKF-RING')]
    data=base(bearing,assy,methods)
    rows,p,digest=report(service,data)
    out=dict(oem_kit=kit['id'],oem_volumes={k:unknown[k] for k in volume_keys},
             scope='synthetic_context_not_oem_volume',unknown_volumes={},known_volumes={},controls={})
    for mid in ('Q-HOUSING-SIDE','Q-HOUSING-RING'):
        out['unknown_volumes'][mid]=check(rows,mid,'missing_input',note='bearing_volume')
        assert p[mid]['state']=='missing',p[mid]
    for mid,expected in [('Q-SKF-SIDE',41.4),('Q-SKF-RING',16.56)]:
        out['unknown_volumes'][mid]=check(rows,mid,'conditional',expected)
    # Hypothetical arithmetic does not establish a known volume or a route.
    out['quick_formula_only']=quick(service,'Q-HOUSING-SIDE',{'density':.9},
        {'bearing_volume':100,'housing_volume':150},'arithmetic',144)
    assert data['assembly']['bearing_volume'] is None
    known=deepcopy(data);known['assembly'].update(bearing_volume=100,housing_left_volume=70,housing_right_volume=80,
        reference='QA synthetic independent volumes: 100/70/80 cm3, not SKF data')
    rows,p,digest2=report(service,known)
    for mid,expected,phi in [('Q-HOUSING-SIDE',144,40),('Q-HOUSING-RING',117,20)]:
        out['known_volumes'][mid]=check(rows,mid,'conditional',expected)
        assert p[mid]['state']=='known',p[mid]
        assert rows[mid]['scene']['zone_fills']=={'bearing_internal':100.0,'housing_left':phi,'housing_right':phi}
    assert digest!=digest2
    for label,field,value,status,note in [('one_housing_zone_unknown','housing_right_volume',None,'missing_input','housing_volume'),
                                         ('mismatched_volume','housing_right_volume',81,'out_of_domain','housing_volume')]:
        altered=deepcopy(known);altered['assembly'][field]=value
        r,p,_=report(service,altered)
        out['controls'][label]=check(r,'Q-HOUSING-SIDE',status,note=note)
        check(r,'Q-SKF-SIDE','conditional',41.4)
    return out


def closed(service):
    b=dict(designation='6205-2RS QA',family='ball',bore_mm=25,outer_mm=52,width_mm=15,
           construction='sealed',serviceable=False,side=False,single_row_deep_groove=True,reference='QA synthetic sealed bearing')
    methods=[select('L-NSK-GENERAL',nmax=10000,load_ratio=None),
             select('L-NSK-WIDE',nmax=10000,load_ratio=None),select('L-JTEKT',load_ratio=None),
             select('L-NACHI',nmax=10000,r_limit=1,temperature_limit=100,mineral_lithium='yes',reading_ref='QA hypothetical source conditions'),
             select('Q-SKF-SIDE')]
    data=base(b,dict(family='bare'),methods,rpm=1800,temperature=70,grease_compatible=True)
    rows,p,_=report(service,data);out=dict(scope='synthetic_not_factory_grease_confirmation',unknown_load={},explicit_load={},quick={})
    mids=('L-NSK-GENERAL','L-NSK-WIDE','L-JTEKT')
    shared={'L-NSK-GENERAL':{'rpm':1800,'temperature_c':70},'L-NSK-WIDE':{'rpm':1800,'temperature_c':70},
            'L-JTEKT':{'rpm':1800,'temperature_c':70,'bore_mm':25,'outer_mm':52}}
    for i,mid in enumerate(mids):
        out['unknown_load'][mid]=check(rows,mid,'missing_input',note='P/C' if mid.startswith('L-NSK') else 'Pr/Cr')
        assert p[mid]['state']=='missing' and p[mid]['field']=='load_ratio',p[mid]
        out['quick'][mid]=quick(service,mid,shared[mid],methods[i]['params'],'missing_input')
    # Only the existing NACHI model has no load_ratio input; it is conditional on its own source/factory grease.
    out['unknown_load']['L-NACHI']=check(rows,'L-NACHI','conditional',10**((.018*.25-.025)*70-2.77*.25+6.3))
    out['unknown_load']['Q-SKF-SIDE']=check(rows,'Q-SKF-SIDE','out_of_domain')
    assert rows['L-NACHI']['kind']=='sealed_grease_life'
    explicit=deepcopy(data)
    expected=[10**(6.54-2.6*.25-(.025-.012*.25)*70),10**(6.12-1.4*.25-(.018-.006*.25)*70),10**(6.10-4.4e-6*125000-(.021-1.8e-8*125000)*70)]
    for i in range(3):explicit['methods'][i]['params']['load_ratio']=0
    rows,p,_=report(service,explicit)
    out['oil_guards']={}
    def context(oil):
        return dict(node='bare',designation=b['designation'],family=b['family'],
                    construction=b['construction'],base_oil=oil,
                    **{k:b[k] for k in ('bore_mm','outer_mm','width_mm')})
    # Explicit zero load is still not a confirmed oil. Both NSK models
    # require the oil from the exact selected material, not the method name.
    for i,mid in enumerate(mids[:2]):
        missing=check(rows,mid,'missing_input',note='тип базового масла')
        assert p[mid]['state']=='missing' and p[mid]['target']=='grease',p[mid]
        quick_missing=quick(service,mid,shared[mid],explicit['methods'][i]['params'],
                           'missing_input',note='тип базового масла',context=context(''))
        out['oil_guards'][mid]=dict(unknown=missing,quick_unknown=quick_missing)
    out['explicit_load']['L-JTEKT']=check(rows,'L-JTEKT','conditional',expected[2])
    assert p['L-JTEKT']['state']=='known'
    quick(service,'L-JTEKT',shared['L-JTEKT'],explicit['methods'][2]['params'],'arithmetic',expected[2])
    assert rows['L-JTEKT']['trace'][-1]['load_ratio_used']==.04
    # Separate synthetic material scenarios, each with BOTH NSK methods:
    # selecting one formula must never silently change the lubricant.
    for i,oil in enumerate(('Минеральное','Синтетическое PAO')):
        scenario=deepcopy(explicit)
        scenario['grease']['base_oil']=oil
        # NACHI's independent mineral/lithium fixture is exercised above;
        # do not assert its applicability with the synthetic PAO scenario.
        scenario['methods']=scenario['methods'][:3]
        rows,p,_=report(service,scenario)
        correct,wrong=mids[i],mids[1-i]
        out['explicit_load'][correct]=check(rows,correct,'conditional',expected[i])
        assert p[correct]['state']=='known',p[correct]
        out['oil_guards'][correct]['quick_correct']=quick(
            service,correct,shared[correct],scenario['methods'][i]['params'],
            'arithmetic',expected[i],context=context(oil))
        out['oil_guards'][wrong]['incompatible']=check(
            rows,wrong,'out_of_domain',note='базовое масло не соответствует')
        assert p[wrong]['state']=='incompatible' and p[wrong]['target']=='grease',p[wrong]
        out['oil_guards'][wrong]['quick_incompatible']=quick(
            service,wrong,shared[wrong],scenario['methods'][1-i]['params'],
            'out_of_domain',note='базовое масло не соответствует',context=context(oil))
        check(rows,'L-JTEKT','conditional',expected[2])
    # Lower model bounds are applied only after explicit input, not a null.
    invalid=deepcopy(explicit);invalid['grease']['base_oil']='Минеральное'
    invalid['bearing']['construction']='open'
    r,_,_=report(service,invalid)
    for mid in (*mids,'L-NACHI'):check(r,mid,'out_of_domain')
    unknown=deepcopy(data);unknown['grease_compatible']=None
    r,_,_=report(service,unknown);out['unknown_factory_compatibility']=check(r,'L-NACHI','missing_input',note='grease_compatible')
    return out


def stle(service):
    b=dict(designation='22220 QA',family='spherical',bore_mm=100,outer_mm=180,width_mm=46,
        construction='open',serviceable=True,side=True,reference='QA synthetic bearing')
    categories=dict(housing_temp=60,dust='heavy_nonabrasive',moisture='below80',orientation='horizontal',peak_vibration=None,reading_ref='QA category fixture; not a measured vibration or verified OEM source')
    data=base(b,dict(family='bare'),[select('T-STLE-CATEGORIES',**categories),select('Q-SKF-SIDE')],rpm=900)
    mid='T-STLE-CATEGORIES';rows,p,_=report(service,data)
    out=dict(scope='synthetic_categories_not_measurement',missing_peak=check(rows,mid,'missing_input',note='RMS'),
             independent_dose=check(rows,'Q-SKF-SIDE','conditional',41.4),explicit_peaks=[])
    assert p[mid]['state']=='missing' and p[mid]['field']=='peak_vibration',p[mid]
    shared={'bore_mm':100,'outer_mm':180,'rpm':900,'family':'spherical'}
    qp={k:v for k,v in categories.items() if k!='reading_ref'}
    out['quick_missing']=quick(service,mid,shared,qp,'missing_input',note='RMS')
    basic=(14e6/(900*100**.5)-400)*.7
    for peak,fv in [(0,1),(5.079,1),(5.08,.6),(10.159,.6),(10.16,.3)]:
        x=deepcopy(data);x['methods'][0]['params']['peak_vibration']=peak
        r,p,_=report(service,x)
        evidence=check(r,mid,'conditional',basic*fv)
        assert p[mid]['state']=='known' and r[mid]['trace'][-1]['FV']==fv
        quick_result=quick(service,mid,shared,{**qp,'peak_vibration':peak},'arithmetic',basic*fv)
        check(r,'Q-SKF-SIDE','conditional',41.4)
        out['explicit_peaks'].append(dict(peak_mm_s=peak,FV=fv,report=evidence,quick=quick_result))
    x=deepcopy(data);x['methods'][0]['params']['peak_vibration']=0;x['rpm']=1001
    r,_,_=report(service,x);out['outside_plv']=check(r,mid,'out_of_domain',note='PLV')
    check(r,'Q-SKF-SIDE','conditional',41.4)
    return out


def run():
    with TemporaryDirectory(prefix='tribolab-4g-') as tmp:
        service=DesktopService(Path(tmp))
        before=rpc(service,'backup.export');draft=rpc(service,'quick.draft.recovery.get')
        result=dict(status='success',scope='desktop_json_contract_synthetic_cases',engine=rpc(service,'desktop.hello'),
                    snl=snl(service),closed=closed(service),stle=stle(service))
        assert rpc(service,'backup.export')==before
        assert rpc(service,'quick.draft.recovery.get')==draft
        assert rpc(service,'report.list')==[]
        result.update(backup_equal=True,quick_recovery_equal=True,no_saved_reports=True,production_approved=False)
        return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();result=run()
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8')
    print('4G SNL/closed/STLE: PASS; exact missing inputs, independent results, unchanged DB',flush=True)
