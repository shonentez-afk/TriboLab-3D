"""Portable L1 engineering report. Only independent numerical checks, no approval.

The report bundles verified archived HB and cycle evidence, not just names.
No mutation of existing passports. Manual card calculations are explicitly
independent scenarios, not automatic prescriptions for the selected bearing.
"""
from copy import deepcopy
from datetime import datetime,timezone
from hashlib import sha256
from math import hypot,expm1,pi,sqrt,isclose,log10
from uuid import UUID,uuid4
from .protocol import canonical,parse
from .grease_observations import shape,num,strings,tag,material
from .grease_cycles import context,validate as validate_cycle,_heat,match
from .grease_fits import validate_row as validate_fit_row,material_key
from .grease_penetration import GreasePenStore,bind as bind_pen

MODEL='grease-l1/0.1'
LIMIT=384*1024
MAX_RECORDS=200
SOURCE={
 'viscosity':('log10(log10(ν+0.7)) = A − B log10(T_K)','Walther two-point approximation (ASTM D341), limited to 40–100 °C and ν>2 mm²/s','https://www.astm.org/d0341-20.html','analytical limits only'),
 'kappa':('ν₁ = 45000 n⁻⁰·⁸³ dₘ⁻⁰·⁵ (n<1000); 4500 n⁻⁰·⁵ dₘ⁻⁰·⁵ (n≥1000); κ=ν/ν₁','A Century of Rolling Bearing Life Formula, Machines 2024, eq. 21; SKF B.3 viscosity ratio','https://doi.org/10.3390/machines12070444','formula verification, not suitability'),
 'density':('ρ(T)=ρ_ref/[1+β(T−T_ref)]','Constant volumetric expansion approximation; β and valid range from measurement','','analytic approximation'),
 'rheology':('HB τ=τy+Kγⁿ; Bingham τ=τy+μpγ; Casson τ=(√τy+√(μcγ))²; μapp=τ/γ','OpenFOAM transport/rheology models §8.3 (uncapped dynamic-stress laws here); HB WES 2026 eq.12','https://doc.cfd.direct/openfoam/user-guide/transport-rheology','analytic flow curves only'),
 'pipe':('τw=ΔpR/(2L); Q=π∫r²γ(r)dr; Bingham: Q=πR⁴Δp/(8μL)(1−4a/3+a⁴/3), a=τy/τw','Fully developed laminar circular pipe, Buckingham–Reiner; DOI 10.1016/j.petrol.2011.01.015','https://doi.org/10.1016/j.petrol.2011.01.015','ideal straight isothermal pipe only'),
 'heat':('C dT/dt=P−H(T−Ta); P=2π|n|M/60+Pother','First law, lumped thermal capacity and linear loss; measured torque, H and C','','analytical constant-condition balance'),
 'penetration':('Δp=p_after−p_before (0.1 mm)','ISO 2137 / ASTM D217; same protocol and temperature required; no invented cone force model','','comparison of provided measurements only'),
 'ehl':('hmin/Rx=3.63 U^0.68 G^0.49 W^−0.073(1−exp(−0.68k))','Hamrock–Dowson, fully flooded isothermal elliptical contact, NASA-TM-81696','https://ntrs.nasa.gov/citations/19830005187','dimensionless reference correlation, not grease starvation'),
}
META={k:dict(zip(('formula','source','url','validation'),v)) for k,v in SOURCE.items()}
GUIDE_URL='https://www.skf.com/id/products/super-precision-bearings/principles/bearing-selection-process/lubrication/suitable-grease'
INPUT_UNITS={
 'density':dict(rho='kg/m3',Tref='degC',beta='1/K',T='degC',Tmin='degC',Tmax='degC'),
 'penetration':dict(before='0.1 mm',after='0.1 mm'),
 'pipe':dict(R='mm',L='m',dp='bar',tau='Pa',K='Pa s^n',n='1'),
 'heat':dict(T0='degC',Ta='degC',rpm='rpm',M='N m',other='W',H='W/K',C='J/K',seconds='s'),
 'ehl':dict(U='1',G='1',W='1',k='1',Rx='mm',rq1='um',rq2='um'),
 'viscosity':dict(d='mm',D='mm',rpm='rpm',T='degC',nu40='mm2/s',nu100='mm2/s'),
 'rheology':dict(T='degC',tau='Pa',K='Pa s^n (HB/PowerLaw); Pa s (Bingham/Casson)',n='1',gamma_min='1/s',gamma_max='1/s'),
}
OUTPUT_UNITS=dict(density_kg_m3='kg/m3',delta_01mm='0.1 mm',flow_ml_min='ml/min',wall_Pa='Pa',start_Pa='Pa',plug_fraction='1',temperature_C='degC',power_W='W',input_J='J',stored_J='J',loss_J='J',balance_J='J',h_min_um='um',lambda_='1',dm_mm='mm',nu_mm2_s='mm2/s',nu1_mm2_s='mm2/s',kappa='1')
OUTPUT_UNITS['lambda']=OUTPUT_UNITS.pop('lambda_')
IDS=('density','penetration','pipe','heat','ehl')

def _text(x,label,limit=1000):
    strings({'v':x},'v',limit)
    if not x.strip() or x.strip()!=x:raise ValueError('Нужен источник: '+label)
    return x

def _positive(v):
    return num(v,5e-324,1e100)

def _v(s,k,lo=-1e100,hi=1e100):
    return num(s[k],lo,hi)

def _calc(id,v):
    if id not in IDS:raise ValueError('Неизвестный аналитический расчёт')
    shape(v,' '.join(INPUT_UNITS[id]))
    if id=='density':
        rho=_positive(v['rho']);b=_v(v,'beta',0,.003);lo=_v(v,'Tmin',-100,300);hi=_v(v,'Tmax',lo,300)
        ref=_v(v,'Tref',lo,hi);T=_v(v,'T',lo,hi)
        return {'density_kg_m3':_positive(rho/(1+b*(T-ref)))}
    if id=='penetration':return dict(delta_01mm=_v(v,'after',0,1000)-_v(v,'before',0,1000),approved=False)
    if id=='pipe':
        R=_positive(v['R']/1000);L=_positive(v['L']);dp=num(v['dp']*1e5,0,1e9);tau=_v(v,'tau',0,1e7);K=_positive(v['K']);n=_v(v,'n',.1,2)
        wall=dp*R/(2*L);start=2*L*tau/R
        if wall<=tau:Q=0.;a=1.
        else:
            a=tau/wall;b=1-a;p=1/n
            # Closed integral after mapping yielded annulus to [0,1].
            Q=pi*R**3*((wall-tau)/K)**p*b*(a*a/(p+1)+2*a*b/(p+2)+b*b/(p+3))
        return dict(flow_ml_min=Q*6e7,start_Pa=start,wall_Pa=wall,plug_fraction=a)
    if id=='heat':
        T0=_v(v,'T0',-100,300);Ta=_v(v,'Ta',-100,300);rpm=_v(v,'rpm',-1e6,1e6);M=_v(v,'M',0,1e7);other=_v(v,'other',0,1e9);H=_v(v,'H',0,1e9);C=_positive(v['C']);t=_v(v,'seconds',0,1e7)
        P=2*pi*abs(rpm)*M/60+other
        T,loss=_heat(T0,Ta,P,H,C,t)
        return dict(temperature_C=T,power_W=P,input_J=P*t,stored_J=C*(T-T0),loss_J=loss,balance_J=P*t-C*(T-T0)-loss,approved=False)
    U=_positive(v['U']);G=_positive(v['G']);W=_positive(v['W']);k=_v(v,'k',1,8);Rx=_positive(v['Rx'])/1000
    rq=_positive(hypot(_v(v,'rq1',0),_v(v,'rq2',0)))/1e6
    h=_positive(3.63*U**.68*G**.49*W**(-.073)*(-expm1(-.68*k))*Rx)
    return {'h_min_um':h*1e6,'lambda':_positive(h/rq)}

def assessment(c,m):
    if m is None:return {'status':'missing','reason':'material_not_selected','inputs':None,'result':None}
    n=c['node'];op=c['operating']
    v=dict(d=n['bore_mm'],D=n['outer_mm'],rpm=op['rpm'],T=op['temperature_C'],nu40=m['nu40_mm2_s'],nu100=m['nu100_mm2_s'])
    reason=None
    if not m['reference'].strip():reason='missing_tds'
    elif any(x is None for x in v.values()):reason='missing_inputs'
    elif not(.001<=v['d']<v['D']<=10000 and 1<=abs(v['rpm'])<=100000 and 40<=v['T']<=100 and 2.000001<=v['nu100']<=v['nu40']<=1e6):reason='outside_model_domain'
    if reason:return dict(status='blocked',reason=reason,inputs=v,result=None)
    d,D,rpm,T,a,b=(v[k] for k in ('d','D','rpm','T','nu40','nu100'))
    f=lambda x:log10(log10(x+.7))
    nu=10**(10**(f(a)+(f(b)-f(a))*log10((T+273.15)/313.15)/log10(373.15/313.15)))-.7
    dm=(d+D)/2;n=abs(rpm)
    ref=(45000*n**(-.83) if n<1000 else 4500*n**(-.5))*dm**(-.5)
    return dict(status='calculated',reason=None,inputs=v,result=dict(dm_mm=dm,nu_mm2_s=nu,nu1_mm2_s=ref,kappa=nu/ref,approved=False))

def _manual(items):
    if not isinstance(items,dict) or not set(items)<=set(IDS):raise ValueError('Неизвестные карточки')
    for id,row in items.items():
        shape(row,'inputs source result')
        _text(row['source'],id)
        shape(row['inputs'],' '.join(INPUT_UNITS[id]))
        for v in row['inputs'].values():num(v)
        expected=_calc(id,row['inputs'])
        # Independent check of the actual UI value. Do not silently overwrite it.
        if id=='heat':
            shape(row['result'],' '.join(expected))
            scale=max(1.,abs(expected['input_J']),abs(expected['loss_J']),abs(expected['stored_J']),row['inputs']['C']*max(1.,abs(expected['temperature_C']),abs(row['inputs']['T0'])))
            residual=num(row['result']['balance_J'])
            ledger=num(row['result']['input_J'])-num(row['result']['stored_J'])-num(row['result']['loss_J'])
            if abs(residual)>max(1e-8,scale*1e-12) or abs(residual-ledger)>max(1e-10,scale*1e-14):raise ValueError('Нарушен тепловой баланс')
            expected['balance_J']=residual
        match(row['result'],expected,id)
    return items

def _flow(f):
    if f is None:return
    shape(f,'model T tau K n gamma_min gamma_max source points')
    _text(f['source'],'rheology');num(f['T'],-100,300)
    model=f['model']
    if model not in ('HB','Bingham','Casson','PowerLaw'):raise ValueError('Неизвестная реология')
    tau=num(f['tau'],0,1e7);K=_positive(f['K'])
    if model in ('HB','PowerLaw'):n=num(f['n'],.1,2)
    else:
        if f['n'] is not None:raise ValueError('Лишний показатель n')
        n=1.
    if model=='PowerLaw' and tau!=0:raise ValueError('Степенной закон без предела текучести')
    lo=_positive(f['gamma_min']);hi=_positive(f['gamma_max'])
    if hi<=lo or not isinstance(f['points'],list) or len(f['points'])!=41:raise ValueError('Некорректная кривая')
    for i,p in enumerate(f['points']):
        g=lo*(hi/lo)**(i/40)
        stress=(tau+K*g**n if model=='HB' else tau+K*g if model=='Bingham' else (sqrt(tau)+sqrt(K*g))**2 if model=='Casson' else K*g**n)
        match(p,dict(g=g,t=stress,mu=stress/g),'rheology point')

def _binding(row):
    shape(row,'id digest')
    if not isinstance(row['id'],str) or str(UUID(row['id']))!=row['id']:raise ValueError('Неверный ID ссылки')
    d=row['digest']
    if not isinstance(d,str) or len(d)!=64 or any(x not in '0123456789abcdef' for x in d):raise ValueError('Неверная контрольная сумма ссылки')
    return row

def _fit_rows(rows,c,mb):
    if not isinstance(rows,dict) or not set(rows)<= {'Aa','Ab','Ba','Bb'}:raise ValueError('Неизвестный слот HB')
    for slot,r in rows.items():
        shape(r,'id digest material_sha256 payload created')
        _binding({'id':r['id'],'digest':r['digest']})
        stamp=datetime.fromisoformat(r['created'])
        if stamp.tzinfo is None or stamp.utcoffset() is None:raise ValueError('Дата HB без часового пояса')
        payload=validate_fit_row(r)
        m=c['material'] if slot[0]=='A' else mb
        if m is None or material_key(m)!=payload['material_sha256']:raise ValueError('Набор HB не относится к снимку материала')

def _cycle_row(row,c):
    if row is None:return
    shape(row,'id name created digest payload')
    _binding({'id':row['id'],'digest':row['digest']})
    _text(row['name'],'cycle name',100)
    stamp=datetime.fromisoformat(row['created'])
    if stamp.tzinfo is None or stamp.utcoffset() is None:raise ValueError('Дата цикла без часового пояса')
    report=validate_cycle(parse(row['payload'].encode('utf-8')))
    if sha256(canonical(report)).hexdigest()!=row['digest']:raise ValueError('SHA-256 цикла не совпадает')
    if report['context']!=c:raise ValueError('Цикл относится к другому снимку узла/смазки/режима')

def build(s,fit_rows,cycle_row,pen_row=None):
    shape(s,'context material_b guide compatibility manual flow')
    c=s['context'];context(c);mb=s['material_b']
    if mb is not None:material(mb)
    guide=s['guide']
    if guide not in ('normal','cold','vertical'):raise ValueError('Неизвестный режим NLGI')
    comp=shape(s['compatibility'],'status reference')
    if comp['status'] not in ('unknown','compatible_statement','incompatible_statement'):raise ValueError('Неизвестный статус совместимости')
    strings(comp,'reference')
    if comp['status']!='unknown':
        if mb is None or not c['material']['name'].strip() or not mb['name'].strip():raise ValueError('Для заявления нужны два материала')
        _text(comp['reference'],'compatibility')
    elif comp['reference']:raise ValueError('Неопределённый статус не имеет подтверждения')
    _manual(s['manual']);_flow(s['flow']);_fit_rows(fit_rows,c,mb);_cycle_row(cycle_row,c)
    report=dict(schema='tribolab.grease-l1-report',version=1,approved=False,model=MODEL,spec=s,
        assessment={'A':assessment(c,c['material']),'B':assessment(c,mb)},
        guide_result=dict(nlgi={'normal':'2','cold':'1','vertical':'3'}[guide],source=GUIDE_URL,scope='Super-precision bearings; advisory only'),
        sources=deepcopy(META),input_units=deepcopy(INPUT_UNITS),output_units=dict(OUTPUT_UNITS),fit_records=fit_rows,cycle_record=cycle_row)
    if pen_row is not None:
        bind_pen(pen_row,c['material'],mb)
        report.update(version=2,pen_record=pen_row)
    if len(canonical(report))>LIMIT:raise ValueError('Отчёт превышает 384 КиБ; исключите крупный набор или цикл, экспортируйте его отдельно')
    return report

def validate(r):
    fields='schema version approved model spec assessment guide_result sources input_units output_units fit_records cycle_record'
    if not isinstance(r,dict) or type(r.get('version')) is not int or r['version'] not in (1,2):
        raise ValueError('Неизвестная редакция L1')
    shape(r,fields+(' pen_record' if r['version']==2 else ''))
    if r['version']==1:tag(r,'tribolab.grease-l1-report')
    elif r['schema']!='tribolab.grease-l1-report' or r['approved'] is not False or r['pen_record'] is None:
        raise ValueError('Неверная версия или утверждение L1')
    if r['model']!=MODEL:raise ValueError('Неизвестная редакция L1')
    expected=build(r['spec'],r['fit_records'],r['cycle_record'],r.get('pen_record'))
    match(r,expected,'L1 report')
    return r

def digest(r):return sha256(canonical(r)).hexdigest()

def validate_row(row):
    r=validate(parse(row['payload'].encode('utf-8')))
    if digest(r)!=row['digest']:raise ValueError('SHA-256 отчёта L1 не совпадает')
    return r

def reply(r):return {'raw':canonical(r).decode('utf-8'),'digest':digest(r)}

class GreaseL1Store:
    def __init__(self,engineering):
        self.engineering=engineering
        GreasePenStore(engineering)
        with engineering.connect() as c:
            c.execute('CREATE TABLE IF NOT EXISTS grease_l1_reports(id TEXT PRIMARY KEY,name TEXT NOT NULL,created TEXT NOT NULL,digest TEXT NOT NULL,payload TEXT NOT NULL)')
    def dispatch(self,method,p):
        if method=='grease.l1.list':
            if p:raise ValueError('Лишние параметры')
            with self.engineering.connect() as c:return [dict(r) for r in c.execute('SELECT id,name,created,digest FROM grease_l1_reports ORDER BY created DESC,id DESC LIMIT 200')]
        if method=='grease.l1.prepare':
            shape(p,'spec fit_links cycle_link'+(' pen_link' if 'pen_link' in p else ''));links=p['fit_links']
            if not isinstance(links,dict) or not set(links)<= {'Aa','Ab','Ba','Bb'}:raise ValueError('Неизвестный слот HB')
            fit_rows={};cycle=None;pen=None
            with self.engineering.connect() as c:
                for slot,v in links.items():
                    v=_binding(v)
                    row=c.execute('SELECT * FROM grease_fits WHERE id=?',(v['id'],)).fetchone()
                    if row is None or row['digest']!=v['digest']:raise ValueError('Набор HB отсутствует или изменён')
                    fit_rows[slot]=dict(row)
                if p['cycle_link'] is not None:
                    v=_binding(p['cycle_link'])
                    row=c.execute('SELECT * FROM grease_cycles WHERE id=?',(v['id'],)).fetchone()
                    if row is None or row['digest']!=v['digest']:raise ValueError('Цикл отсутствует или изменён')
                    cycle=dict(row)
                if p.get('pen_link') is not None:
                    v=_binding(p['pen_link'])
                    row=c.execute('SELECT * FROM grease_penetrations WHERE id=?',(v['id'],)).fetchone()
                    if row is None or row['digest']!=v['digest']:raise ValueError('Запись пенетрометра отсутствует или изменена')
                    pen=dict(row)
            return reply(build(p['spec'],fit_rows,cycle,pen))
        if method in ('grease.l1.inspect','grease.l1.save'):
            shape(p,'raw name' if method.endswith('save') else 'raw')
            raw=p['raw']
            if not isinstance(raw,str) or len(raw.encode('utf-8'))>LIMIT:raise ValueError('Файл L1 превышает 384 КиБ')
            r=validate(parse(raw.encode('utf-8')));data=reply(r)
            if method.endswith('inspect'):return data
            name=_text(p['name'],'report name',100)
            row=dict(id=str(uuid4()),name=name,created=datetime.now(timezone.utc).isoformat(),digest=data['digest'])
            with self.engineering.connect() as c:
                c.execute('BEGIN IMMEDIATE')
                old=c.execute('SELECT * FROM grease_l1_reports WHERE name=? AND digest=? ORDER BY id LIMIT 1',(name,row['digest'])).fetchone()
                if old:
                    if old['payload']!=data['raw']:raise ValueError('Конфликт отчёта L1')
                    return {k:old[k] for k in row}
                if c.execute('SELECT COUNT(*) FROM grease_l1_reports').fetchone()[0]>=MAX_RECORDS:raise ValueError('Лимит 200 отчётов L1')
                c.execute('INSERT INTO grease_l1_reports VALUES(?,?,?,?,?)',(*row.values(),data['raw']))
            return row
        if method=='grease.l1.load':
            shape(p,'id');strings(p,'id',36)
            with self.engineering.connect() as c:row=c.execute('SELECT * FROM grease_l1_reports WHERE id=?',(str(UUID(p['id'])),)).fetchone()
            if row is None:raise ValueError('Отчёт не найден')
            return reply(validate_row(row))
        raise ValueError('Неизвестная операция отчёта L1')
