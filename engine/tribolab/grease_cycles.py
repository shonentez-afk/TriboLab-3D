"""Independent validation of immutable L1 cycle reports. Not a CFD solver.

The JS renderer computes the report; Python checks phase solutions and the
four-compartment oil inventory with a separately implemented propagator.
"""
from datetime import datetime, timezone
from hashlib import sha256
from math import ceil, exp, expm1, fsum, isclose, log10, log2, pi
from uuid import UUID, uuid4
from .protocol import canonical, parse
from .grease_observations import shape,num,strings,tag,material

MODEL='grease-cycle/0.1'
LIMIT=512*1024
MAX_RECORDS=200
SOURCES={
 'thermal':'First law: C dT/dt=P-H(T-Ta), P=2π|rpm|M/60+Pother. Constant C; per-phase constant torque, speed, ambient and H.',
 'oil':'Phenomenological inventory: B→R→C→loss, with measured first-order transfer rates. Lugt, A Review on Grease Lubrication in Rolling Bearings, DOI 10.1080/10402000802687940 (mechanism, not coefficients).',
 'limitation':'ASTM D6184-22 and ASTM D1742-24 do not predict dynamic service oil separation. Do not derive rates from static separation or NLGI. No film thickness or bearing life is inferred from the oil inventory.',
}

def _str(obj,k,limit=1000):
    strings(obj,k,limit)
    if not obj[k].strip() or obj[k].strip()!=obj[k]:raise ValueError('Нужен источник или название: '+k)

def context(c):
    shape(c,'schema version source source_revision approved node material operating')
    tag(c,'tribolab.grease-study')
    strings(c,'source source_revision',300)
    node=shape(c['node'],'designation family bore_mm outer_mm width_mm width_kind reference housing housing_reference bearing_free_cm3 housing_left_cm3 housing_right_cm3')
    strings(node,'designation family width_kind reference housing housing_reference')
    for k in ('bore_mm','outer_mm','width_mm','bearing_free_cm3','housing_left_cm3','housing_right_cm3'):
        if node[k] is not None:num(node[k],0,1e9)
    material(c['material'])
    op=shape(c['operating'],'rpm temperature_C cold_start_C load_kN capacity_kN')
    for v in op.values():
        if v is not None:num(v,-1e7,1e7)

def match(actual,expected,path):
    if expected is None or isinstance(expected,(str,bool)):
        if type(actual)!=type(expected) or actual!=expected:raise ValueError('Не совпадает '+path)
    elif isinstance(expected,dict):
        if not isinstance(actual,dict) or set(actual)!=set(expected):raise ValueError('Неверные поля '+path)
        for k in expected:match(actual[k],expected[k],path+'.'+k)
    elif isinstance(expected,list):
        if not isinstance(actual,list) or len(actual)!=len(expected):raise ValueError('Неверный размер '+path)
        for i,v in enumerate(expected):match(actual[i],v,path+'['+str(i)+']')
    else:
        num(actual)
        # Tight cross-runtime tolerances, expressed in the field's SI unit.
        if not isclose(actual,expected,rel_tol=2e-8,abs_tol=1e-10):
            raise ValueError('Пересчёт не совпадает: '+path)

def _matrix_product(a,b):
    return [[fsum(a[i][k]*b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]

def _matrix(rates,dt):
    # Independent propagator: small Poisson parameter <=1 and 32 terms.
    # JS uses <=8 and 64 terms. Nonnegative matrix, conserved columns.
    identity=[[float(i==j) for j in range(4)] for i in range(4)]
    q=max(rates)
    if not q or not dt:return identity
    x=q*dt
    if not x:return identity
    scale=max(0,ceil(log2(x))) if x>1 else 0
    mu=x/(2**scale)
    P=[row[:] for row in identity]
    for j,k in enumerate(rates):P[j][j]=1-k/q;P[j+1][j]=k/q
    term=identity
    w=exp(-mu);A=[[w*v for v in row] for row in term]
    for n in range(1,33):
        term=_matrix_product(P,term);w*=mu/n
        for i in range(4):
            for j in range(4):A[i][j]+=w*term[i][j]
    for _ in range(scale):
        A=_matrix_product(A,A)
        for j in range(4):
            s=fsum(A[i][j] for i in range(4))
            for i in range(4):A[i][j]/=s
    return A

def _apply(A,m):
    return [fsum(a*b for a,b in zip(row,m)) for row in A]

def _heat(T,Ta,P,H,C,t):
    # Independent exact solution and independently integrated heat flux.
    x=H*t/C
    if x==0: return T+P*t/C,0.
    phi=-expm1(-x)
    f=phi/x
    # Series for x - (1-exp(-x)) at low x, avoiding cancellation.
    g=(x/2-x*x/6+x**3/24-x**4/120+x**5/720) if x<1e-3 else 1-f
    return T+(P-H*(T-Ta))*t/C*f,H*(T-Ta)*t*f+P*t*g

def _viscosity(v,T,rpm):
    if v is None or not 40<=T<=100:return None,None
    f=lambda n:log10(log10(n+.7))
    frac=log10((T+273.15)/313.15)/log10(373.15/313.15)
    nu=10**(10**(f(v['nu40'])+(f(v['nu100'])-f(v['nu40']))*frac))-.7
    n=abs(rpm)
    if n<1 or v['d'] is None or v['D'] is None:return nu,None
    dm=(v['d']+v['D'])/2
    return nu,nu/((45000*n**(-.83) if n<1000 else 4500*n**(-.5))*dm**(-.5))

def validate_spec(s,c):
    shape(s,'source evidence T0 C_J_K phases oil viscosity')
    _str(s,'source')
    if s['evidence'] not in ('demonstration','user_data'):raise ValueError('Неизвестный тип исходных данных')
    num(s['T0'],-100,300);num(s['C_J_K'],.001,1e12)
    o=s['oil']
    if o is not None:
        shape(o,'grease_kg oil_fraction reservoir_kg contact_kg source')
        _str(o,'source')
        initial=num(o['grease_kg'],0,1e6)*num(o['oil_fraction'],0,1)
        if num(o['reservoir_kg'],0,1e6)+num(o['contact_kg'],0,1e6)>initial+1e-15:
            raise ValueError('Свободное масло превышает исходный запас')
    phases=s['phases']
    if not isinstance(phases,list) or not 1<=len(phases)<=24:raise ValueError('Нужно 1–24 этапа')
    for p in phases:
        shape(p,'name seconds rpm Ta torque_Nm other_W H_W_K oilRates rateSource')
        _str(p,'name',80)
        for k,lo,hi in [('seconds',.001,1e7),('rpm',-1e5,1e5),('Ta',-100,300),('torque_Nm',0,1e7),('other_W',0,1e9),('H_W_K',0,1e9)]:num(p[k],lo,hi)
        if o is None:
            if p['oilRates'] is not None or p['rateSource'] is not None:raise ValueError('Перенос масла отключён')
        else:
            _str(p,'rateSource')
            if not isinstance(p['oilRates'],list) or len(p['oilRates'])!=3:raise ValueError('Нужны три скорости переноса')
            for k in p['oilRates']:num(k,0,10)
    if fsum(p['seconds'] for p in phases)>1e7+1e-8:raise ValueError('Слишком длинный цикл')
    v=s['viscosity'];m=c['material'];b=c['node']
    # Preserve the actual mapped TDS binding, not merely a name or an
    # imported numerical curve. Older UI exports use precisely this rule.
    supported=(s['evidence']=='user_data' and m['reference'].strip() and
       m['nu40_mm2_s'] is not None and m['nu100_mm2_s'] is not None and
       2.000001<m['nu100_mm2_s']<=m['nu40_mm2_s']<=1e6)
    if supported:
        expected=dict(nu40=m['nu40_mm2_s'],nu100=m['nu100_mm2_s'],d=b['bore_mm'],D=b['outer_mm'],source=m['reference'].strip())
        match(v,expected,'viscosity')
        for k in ('d','D'):
            if v[k] is not None:num(v[k],.001,10000)
        if v['d'] is not None and v['D'] is not None and v['D']<=v['d']:raise ValueError('D должно быть больше d')
    elif v is not None:raise ValueError('Нет подтверждённой пары вязкостей в снимке материала')

def recompute(s,count):
    """Reference verification, evaluating each phase on a uniform grid."""
    T=s['T0'];C=s['C_J_K'];t=0.;inp=0.;loss=0.;oil=s['oil'];v=s['viscosity']
    initial=oil['grease_kg']*oil['oil_fraction'] if oil else None
    inert=oil['grease_kg']-initial if oil else None
    m=[max(0.,initial-oil['reservoir_kg']-oil['contact_kg']),oil['reservoir_kg'],oil['contact_kg'],0.] if oil else None
    def point(t,T,p,m,inp,loss,i):
        power=abs(p['rpm'])*2*pi/60*p['torque_Nm']+p['other_W']
        nu,kappa=_viscosity(v,T,p['rpm'])
        return dict(time_s=t,phase=i,rpm=p['rpm'],T_C=T,power_W=power,nu_mm2_s=nu,kappa=kappa,
          oil_kg=m[:] if m is not None else None,oil_balance_kg=fsum(m)-initial if m is not None else None,
          input_J=inp,loss_J=loss,energy_balance_J=inp-loss-C*(T-s['T0']))
    phases=s['phases'];points=[point(t,T,phases[0],m,inp,loss,0)];segments=[]
    for i,p in enumerate(phases):
        start=T;start_t=t;start_in=inp;start_loss=loss
        power=abs(p['rpm'])*2*pi/60*p['torque_Nm']+p['other_W']
        A=_matrix(p['oilRates'],p['seconds']/count) if m is not None else None
        for j in range(1,count+1):
            dt=p['seconds']*j/count
            T,removed=_heat(start,p['Ta'],power,p['H_W_K'],C,dt)
            num(T,-100,300)
            if A is not None:m=_apply(A,m)
            t=start_t+dt;inp=start_in+power*dt;loss=start_loss+removed
            points.append(point(t,T,p,m,inp,loss,i))
        segments.append(dict(name=p['name'],start_s=start_t,end_s=t,start_C=start,end_C=T,power_W=power,
            oil_kg=m[:] if m is not None else None,input_J=inp-start_in,loss_J=loss-start_loss))
    return dict(schema='tribolab.grease-cycle',version=1,model=MODEL,approved=False,spec=s,sources=SOURCES,points=points,segments=segments,
        final=points[-1],peak_C=max(p['T_C'] for p in points),initial_oil_kg=initial,non_oil_kg=inert)

def _verify_point(actual,expected,s,where):
    # Verify all physical values. Ledger residuals are near-zero differences
    # of larger terms; compare to the submitted ledger AND scale the numerical
    # tolerance with the energy/mass involved, not with a fixed large floor.
    shape(actual,'time_s phase rpm T_C power_W nu_mm2_s kappa oil_kg oil_balance_kg input_J loss_J energy_balance_J')
    for k in ('oil_kg','oil_balance_kg','energy_balance_J'):
        if k not in actual:raise ValueError('Отсутствует баланс')
    if type(actual['phase']) is not int or actual['phase']!=expected['phase']:raise ValueError('Неверный этап '+where)
    # First verify T; then evaluate the viscosity boundary using the actual
    # stored temperature, since one ULP may straddle exactly 40 or 100 C.
    match(actual['T_C'],expected['T_C'],where+'.T_C')
    nu,kappa=_viscosity(s['viscosity'],actual['T_C'],expected['rpm'])
    expected={**expected,'nu_mm2_s':nu,'kappa':kappa}
    match({k:v for k,v in actual.items() if k not in ('oil_balance_kg','energy_balance_J')},
          {k:v for k,v in expected.items() if k not in ('oil_balance_kg','energy_balance_J')},where)
    residual=actual['input_J']-actual['loss_J']-s['C_J_K']*(actual['T_C']-s['T0'])
    scale=max(1.,abs(actual['input_J']),abs(actual['loss_J']),s['C_J_K']*max(1.,abs(actual['T_C']),abs(s['T0'])))
    if abs(num(actual['energy_balance_J'])-residual)>max(1e-9,1e-13*scale) or abs(residual)>max(1e-8,1e-12*scale):
        raise ValueError('Нарушен энергетический баланс '+where)
    m=actual['oil_kg']
    if m is None:
        if actual['oil_balance_kg'] is not None:raise ValueError('Нет масляной модели')
    else:
        for x in m:num(x,0,1e6)
        total=s['oil']['grease_kg']*s['oil']['oil_fraction'];delta=fsum(m)-total
        if abs(delta)>max(1e-12,total*1e-10) or abs(num(actual['oil_balance_kg'])-delta)>max(1e-12,total*1e-12):
            raise ValueError('Нарушен баланс масла '+where)

def validate(raw):
    # Legacy export {context,result}; current wrapper adds schema/version.
    if isinstance(raw,dict) and set(raw)=={'context','result'}:
        raw=dict(schema='tribolab.grease-cycle-report',version=1,approved=False,**raw)
    shape(raw,'schema version approved context result');tag(raw,'tribolab.grease-cycle-report')
    if len(canonical(raw))>LIMIT:raise ValueError('Отчёт цикла превышает 512 КиБ')
    c=raw['context'];context(c);r=raw['result']
    shape(r,'schema version model approved spec sources points segments final peak_C initial_oil_kg non_oil_kg')
    tag(r,'tribolab.grease-cycle')
    if r['model']!=MODEL or r['sources']!=SOURCES:raise ValueError('Неизвестная редакция модели или источников')
    s=r['spec'];validate_spec(s,c)
    ps=r['points']
    if not isinstance(ps,list) or not 2<=len(ps)<=769:raise ValueError('Неверное число отсчётов')
    n=len(s['phases']);count,rem=divmod(len(ps)-1,n)
    if rem or not 1<=count<=32:raise ValueError('Неверная сетка времени')
    ref=recompute(s,count)
    for i,(a,b) in enumerate(zip(ps,ref['points'])):_verify_point(a,b,s,'point '+str(i))
    if r['final']!=ps[-1]:raise ValueError('Итог не совпадает с последним отсчётом')
    match(r['segments'],ref['segments'],'segments')
    for k in ('peak_C','initial_oil_kg','non_oil_kg'):match(r[k],ref[k],k)
    return raw

def digest(report):return sha256(canonical(report)).hexdigest()

def validate_row(row):
    report=validate(parse(row['payload'].encode('utf-8')))
    if row['digest']!=digest(report):raise ValueError('Контрольная сумма цикла не совпадает')
    return report

class GreaseCycleStore:
    def __init__(self,engineering):
        self.engineering=engineering
        with engineering.connect() as c:
            c.execute('CREATE TABLE IF NOT EXISTS grease_cycles(id TEXT PRIMARY KEY,name TEXT NOT NULL,created TEXT NOT NULL,digest TEXT NOT NULL,payload TEXT NOT NULL)')
    def dispatch(self,method,p):
        if method=='grease.cycle.list':
            if p:raise ValueError('Лишние параметры')
            with self.engineering.connect() as c:return [dict(r) for r in c.execute('SELECT id,name,created,digest FROM grease_cycles ORDER BY created DESC,id DESC LIMIT 200')]
        if method in ('grease.cycle.save','grease.cycle.inspect'):
            shape(p,'name report' if method.endswith('save') else 'report')
            report=validate(p['report']);sha=digest(report)
            if method.endswith('inspect'):return {'report':report,'digest':sha}
            _str(p,'name',100);raw=canonical(report).decode('utf-8')
            row=dict(id=str(uuid4()),name=p['name'],created=datetime.now(timezone.utc).isoformat(),digest=sha)
            with self.engineering.connect() as c:
                c.execute('BEGIN IMMEDIATE')
                old=c.execute('SELECT id,name,created,digest,payload FROM grease_cycles WHERE name=? AND digest=? ORDER BY id LIMIT 1',(row['name'],sha)).fetchone()
                if old:
                    if old['payload']!=raw:raise ValueError('Конфликт контрольной суммы цикла')
                    return {k:old[k] for k in row}
                if c.execute('SELECT COUNT(*) FROM grease_cycles').fetchone()[0]>=MAX_RECORDS:raise ValueError('Лимит 200 циклов')
                c.execute('INSERT INTO grease_cycles VALUES(?,?,?,?,?)',(*row.values(),raw))
            return row
        if method=='grease.cycle.load':
            shape(p,'id');strings(p,'id',36)
            with self.engineering.connect() as c:row=c.execute('SELECT * FROM grease_cycles WHERE id=?',(str(UUID(p['id'])),)).fetchone()
            if row is None:raise ValueError('Цикл не найден')
            return {'report':validate_row(row),'digest':row['digest']}
        raise ValueError('Неизвестная операция рабочего цикла')
