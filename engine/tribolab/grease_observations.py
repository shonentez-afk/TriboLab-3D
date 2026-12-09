"""Immutable research observations, not verified engineering reports or solver checkpoints."""
from datetime import datetime, timezone
from hashlib import sha256
from math import isfinite, isclose, pi
from uuid import UUID, uuid4
from .protocol import canonical, parse

LIMIT=256*1024
MODEL='attached-cylindrical-thin-layer/HB-0.4'
SCOPE='Attached thin layer on a cylinder; fixed uniform temperature; prescribed traction/feed/drain; not full bearing CFD.'

def shape(obj,keys):
    if not isinstance(obj,dict) or set(obj)!=set(keys.split()):
        raise ValueError('Некорректная структура наблюдения')
    return obj

def num(x,lo=-1e100,hi=1e100):
    if type(x) not in (int,float) or not isfinite(x) or not lo<=x<=hi:
        raise ValueError('Число вне допустимых границ наблюдения')
    return x

def strings(obj,keys,limit=1000):
    for k in keys.split():
        if not isinstance(obj[k],str) or len(obj[k])>limit or any(ord(a)<32 for a in obj[k]):
            raise ValueError('Некорректный текст наблюдения')

def near(a,b):
    if not isclose(a,b,rel_tol=1e-8,abs_tol=1e-10):
        raise ValueError('Нарушена согласованность полей наблюдения')

def tag(obj,schema):
    if obj['schema']!=schema or type(obj['version']) is not int or obj['version']!=1 or obj['approved'] is not False:
        raise ValueError('Неподдерживаемая версия или утверждение')

def material(m):
    shape(m,'name nlgi penetration_01mm penetration_min_01mm penetration_max_01mm penetration_standard density_kg_m3 density_temperature_C base_oil thickener nu40_mm2_s nu100_mm2_s t_min_C t_max_C reference')
    strings(m,'name penetration_standard base_oil thickener reference')
    if m['nlgi'] not in (None,'000','00','0','1','2','3','4','5','6','1-2','2-3'):
        raise ValueError('Некорректный NLGI')
    for k in ('penetration_01mm','penetration_min_01mm','penetration_max_01mm','density_kg_m3','nu40_mm2_s','nu100_mm2_s'):
        if m[k] is not None:num(m[k],0,1e7)
    for k in ('density_temperature_C','t_min_C','t_max_C'):
        if m[k] is not None:num(m[k],-150,350)

def validate(o):
    shape(o,'schema version approved context material_b geometry_source result history')
    if len(canonical(o))>LIMIT:raise ValueError('Наблюдение превышает 256 КиБ')
    tag(o,'tribolab.grease-observation')
    strings(o,'geometry_source')
    if not o['geometry_source'].strip():raise ValueError('Нужен источник геометрии')
    ctx=shape(o['context'],'schema version source source_revision approved node material operating')
    tag(ctx,'tribolab.grease-study')
    strings(ctx,'source source_revision',300)
    node=shape(ctx['node'],'designation family bore_mm outer_mm width_mm width_kind reference housing housing_reference bearing_free_cm3 housing_left_cm3 housing_right_cm3')
    strings(node,'designation family width_kind reference housing housing_reference')
    for k in ('bore_mm','outer_mm','width_mm','bearing_free_cm3','housing_left_cm3','housing_right_cm3'):
        if node[k] is not None:num(node[k],0,1e9)
    material(ctx['material'])
    if o['material_b'] is not None:material(o['material_b'])
    op=shape(ctx['operating'],'rpm temperature_C cold_start_C load_kN capacity_kN')
    for v in op.values():
        if v is not None:num(v,-1e7,1e7)
    r=shape(o['result'],'schema version model approved scope spec results')
    tag(r,'tribolab.grease-pair-result')
    if r['model']!=MODEL or r['scope']!=SCOPE:raise ValueError('Неизвестная модель наблюдения')
    spec=shape(r['spec'],'geometry conditions materials')
    g=shape(spec['geometry'],'R B h nt nz pattern')
    R=num(g['R'],.005,1);B=num(g['B'],.005,.5);num(g['h'],0,.1*R)
    nt=num(g['nt'],8,128);nz=num(g['nz'],2,32)
    if type(nt)!=int or type(nz)!=int or nt*nz>1024 or g['pattern'] not in ('patch','uniform'):
        raise ValueError('Некорректная сетка')
    c=shape(spec['conditions'],'T rpm tilt traction swirl feed drain feedAngle')
    T=num(c['T'],-100,300)
    for k,lo,hi in [('rpm',-10000,10000),('tilt',-pi/2,pi/2),('traction',0,10),('swirl',0,1),('feed',0,.1),('drain',0,.1),('feedAngle',-2*pi,2*pi)]:num(c[k],lo,hi)
    ps=spec['materials'];ss=r['results']
    if not isinstance(ps,list) or not isinstance(ss,list) or len(ps)!=2 or len(ss)!=2:raise ValueError('Нужны два образца')
    for p,s in zip(ps,ss):
        shape(p,'name source evidence a b rho20 beta tRec kBreak residual')
        strings(p,'name source')
        if not p['name'].strip() or not p['source'].strip() or p['evidence'] not in ('demonstration','user_data'):
            raise ValueError('Нужен источник параметров')
        for q in (p['a'],p['b']):
            shape(q,'T tau K n')
            num(q['T'],-100,300);num(q['tau'],0,5000);num(q['K'],.01,5000);num(q['n'],.1,2)
        if not p['a']['T']<=T<=p['b']['T'] or p['a']['T']>=p['b']['T']:raise ValueError('Температура вне диапазона реологии')
        rho=num(p['rho20'],300,2000)/(1+num(p['beta'],0,.003)*(T-20))
        num(p['tRec'],.1,1e5);num(p['kBreak'],0,10);num(p['residual'],0,1)
        shape(s,'name source evidence time_s temperature_C mass_kg initial_kg feed_kg drain_kg balance_error_kg max_thickness_mm mean_thickness_mm structure lower_mass_fraction first_half_mass_fraction max_mean_shear_s_1 density_kg_m3 yield_Pa thickness_mm')
        for k in ('name','source','evidence'):
            if s[k]!=p[k]:raise ValueError('Образец не совпадает с заданием')
        time=num(s['time_s'],0,1e7)
        near(num(s['temperature_C'],-100,300),T);near(num(s['density_kg_m3'],1,1e5),rho)
        field=s['thickness_mm']
        if not isinstance(field,list) or len(field)!=nt*nz:raise ValueError('Размер поля не совпадает с сеткой')
        for x in field:num(x,0,R*100.001)
        mass=num(s['mass_kg'],0,1e7)
        mean=sum(field)/len(field)
        near(mean,num(s['mean_thickness_mm'],0));near(max(field),num(s['max_thickness_mm'],0))
        near(mass,mean/1000*2*pi*R*B*rho)
        feed=num(s['feed_kg'],0);drain=num(s['drain_kg'],0);initial=num(s['initial_kg'],0)
        near(feed,c['feed']*time)
        # Numerical balance is a necessary consistency check, not experimental validation.
        near(mass,initial+feed-drain);near(num(s['balance_error_kg']),mass-initial-feed+drain)
        for k in ('structure','lower_mass_fraction','first_half_mass_fraction'):num(s[k],0,1.000000001)
        num(s['max_mean_shear_s_1'],0);num(s['yield_Pa'],0,5000)
    near(ss[0]['time_s'],ss[1]['time_s'])
    hs=o['history']
    if not isinstance(hs,list) or not 1<=len(hs)<=120:raise ValueError('История наблюдения отсутствует или слишком длинная')
    prev=-1
    for h in hs:
        shape(h,'time_s mass_g mean_mm structure')
        t=num(h['time_s'],0,ss[0]['time_s']+1e-9)
        if t<prev:raise ValueError('Нарушен порядок времени')
        prev=t
        for k in ('mass_g','mean_mm','structure'):
            if not isinstance(h[k],list) or len(h[k])!=2:raise ValueError('История A/B')
            for x in h[k]:num(x,0,1.000000001 if k=='structure' else 1e100)
    near(prev,ss[0]['time_s'])
    for i,s in enumerate(ss):
        near(hs[-1]['mass_g'][i],s['mass_kg']*1000)
        near(hs[-1]['mean_mm'][i],s['mean_thickness_mm'])
        near(hs[-1]['structure'][i],s['structure'])
    return o

class GreaseObservationStore:
    def __init__(self,engineering):
        self.engineering=engineering
        with engineering.connect() as c:
            c.execute('CREATE TABLE IF NOT EXISTS grease_observations(id TEXT PRIMARY KEY,name TEXT NOT NULL,created TEXT NOT NULL,digest TEXT NOT NULL,payload TEXT NOT NULL)')
    def dispatch(self,method,p):
        if method=='grease.study.list':
            if p:raise ValueError('Лишние параметры')
            with self.engineering.connect() as c:return [dict(r) for r in c.execute('SELECT id,name,created,digest FROM grease_observations ORDER BY created DESC,id DESC LIMIT 500')]
        if method in ('grease.study.save','grease.study.inspect'):
            # Keep the existing payload and table. An optional operation UUID
            # makes a replay after loss of the response safe.
            has_id=method.endswith('save') and isinstance(p,dict) and 'id' in p
            shape(p,'name observation id' if has_id else 'name observation' if method.endswith('save') else 'observation')
            o=validate(p['observation']);raw=canonical(o);digest=sha256(raw).hexdigest()
            if method.endswith('inspect'):return {'observation':o,'digest':digest}
            strings(p,'name',100);name=p['name'].strip()
            if not name:raise ValueError('Нужно название')
            if has_id:
                strings(p,'id',36)
                operation_id=str(UUID(p['id']))
                if operation_id!=p['id']:raise ValueError('Некорректный ID сохранения наблюдения')
            else:operation_id=str(uuid4())
            row=dict(id=operation_id,name=name,created=datetime.now(timezone.utc).isoformat(),digest=digest)
            with self.engineering.connect() as c:
                c.execute('BEGIN IMMEDIATE')
                existing=c.execute('SELECT id,name,created,digest,payload FROM grease_observations WHERE id=?',(operation_id,)).fetchone()
                if existing is not None:
                    if not has_id or existing['name']!=name or existing['digest']!=digest or existing['payload']!=raw.decode():
                        raise ValueError('ID сохранения уже связан с другим наблюдением')
                    return {k:existing[k] for k in row}
                if c.execute('SELECT COUNT(*) FROM grease_observations').fetchone()[0]>=500:raise ValueError('Лимит 500 наблюдений')
                c.execute('INSERT INTO grease_observations VALUES(?,?,?,?,?)',(*row.values(),raw.decode()))
            return row
        if method=='grease.study.load':
            shape(p,'id');strings(p,'id',36)
            with self.engineering.connect() as c:row=c.execute('SELECT digest,payload FROM grease_observations WHERE id=?',(str(UUID(p['id'])),)).fetchone()
            if row is None:raise KeyError(p['id'])
            o=validate(parse(row['payload'].encode()))
            if sha256(canonical(o)).hexdigest()!=row['digest']:raise ValueError('Контрольная сумма наблюдения не совпадает')
            return {'observation':o,'digest':row['digest']}
        raise ValueError('Неизвестная операция физической лаборатории')
