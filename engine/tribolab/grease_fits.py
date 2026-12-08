"""Immutable HB observations tied to the exact normalized material snapshot.

This is research evidence, not an approved catalogue revision or an OEM claim.
Independently verify the submitted fit on its original points; no NLGI mapping.
"""
from datetime import datetime, timezone
from hashlib import sha256
from math import fsum, isclose, sqrt, inf
from uuid import UUID, uuid4
from .protocol import canonical, parse
from .grease_observations import material as validate_material, shape, num, strings

MODEL='HB-constrained-stress-LS/1'
LIMIT=256*1024
MAX_RECORDS=200
NUMERIC_MATERIAL=('penetration_01mm','penetration_min_01mm','penetration_max_01mm',
    'density_kg_m3','density_temperature_C','nu40_mm2_s','nu100_mm2_s','t_min_C','t_max_C')

def digest(x):
    return sha256(canonical(x)).hexdigest()

def material_key(m):
    validate_material(m)
    if not m['name'].strip():raise ValueError('Нужен снимок конкретного материала')
    # JSON integers and numerically identical floats represent the same
    # mapped material snapshot. Preserve all text and all nulls exactly.
    normalized=dict(m)
    for k in NUMERIC_MATERIAL:
        if normalized[k] is not None:normalized[k]=float(normalized[k]) or 0.0
    return digest(normalized)

def _least_squares(data, n):
    """Stable centred regression for a fixed exponent; tau>=0, K>0."""
    x=[g**n for g,_ in data]
    y=[s for _,s in data]
    N=len(data)
    mx=fsum(x)/N;my=fsum(y)/N
    cov=fsum((a-mx)*(b-my) for a,b in zip(x,y))
    var=fsum((a-mx)**2 for a in x)
    if var<=0 or cov<=0:return inf
    k=cov/var;tau=my-k*mx
    if tau<0:
        tau=0;k=fsum(a*b for a,b in zip(x,y))/fsum(a*a for a in x)
    if k<=0:return inf
    return fsum((tau+k*a-b)**2 for a,b in zip(x,y))/N

def _best_mse(data):
    # Independent centred arithmetic + golden-section refinement.
    # Same 0.1..2 exponent search domain as the renderer. Not a claim
    # of a unique physical law or a globally identified set of parameters.
    grid=[(.1+i*.01) for i in range(191)]
    index=min(range(len(grid)),key=lambda i:_least_squares(data,grid[i]))
    a=max(.1,grid[index]-.01);b=min(2.,grid[index]+.01)
    ratio=(sqrt(5)-1)/2
    x=b-ratio*(b-a);y=a+ratio*(b-a)
    fx=_least_squares(data,x);fy=_least_squares(data,y)
    for _ in range(48):
        if fx<=fy:
            b,y,fy=y,x,fx;x=b-ratio*(b-a);fx=_least_squares(data,x)
        else:
            a,x,fx=x,y,fy;y=a+ratio*(b-a);fy=_least_squares(data,y)
    return min(_least_squares(data,grid[index]),fx,fy)

def validate_evidence(e):
    shape(e,'schema version approved material temperature_C source fit points')
    if e['schema']!='tribolab.hb-fit' or type(e['version']) is not int or e['version']!=1 or e['approved'] is not False:
        raise ValueError('Неподдерживаемая версия HB или недопустимое утверждение')
    if len(canonical(e))>LIMIT:raise ValueError('Данные реометра превышают 256 КиБ')
    key=material_key(e['material'])
    strings(e,'source',200)
    if not e['source'].strip() or e['source']!=e['source'].strip():raise ValueError('Нужен протокол испытания')
    num(e['temperature_C'],-100,300)
    points=e['points']
    if not isinstance(points,list) or not 4<=len(points)<=5000:raise ValueError('Нужно 4–5000 точек реометра')
    data=[]
    for p in points:
        if not isinstance(p,list) or len(p)!=2:raise ValueError('Нужны пары γ, τ')
        data.append((num(p[0],1e-6,1e6),num(p[1],1e-9,1e8)))
    gs=[g for g,_ in data];lo=min(gs);hi=max(gs)
    if len(set(gs))<4 or hi/lo<2:raise ValueError('Недостаточный диапазон γ')
    fit=shape(e['fit'],'tau K n rmse_Pa gamma_min gamma_max points approved')
    if fit['approved'] is not False or type(fit['points']) is not int or fit['points']!=len(data):
        raise ValueError('Несогласованный результат HB')
    tau=num(fit['tau'],0,5000);K=num(fit['K'],.01,5000);n=num(fit['n'],.1,2)
    if num(fit['gamma_min'],1e-6,1e6)!=lo or num(fit['gamma_max'],1e-6,1e6)!=hi:
        raise ValueError('Диапазон HB не совпадает с исходными точками')
    rmse=num(fit['rmse_Pa'],0,1e100)
    actual=fsum((tau+K*g**n-y)**2 for g,y in data)/len(data)
    if not isclose(sqrt(actual),rmse,rel_tol=1e-6,abs_tol=1e-7):
        raise ValueError('Невязка HB не совпадает с исходными данными')
    # A small absolute floor is only for cross-runtime floating-point
    # differences. A changed coefficient cannot pass by editing RMSE alone.
    best=_best_mse(data)
    if best==inf or actual>best+max(1e-12,best*1e-6):
        raise ValueError('Коэффициенты HB не соответствуют проверке подбора')
    return key

def validate_payload(payload):
    shape(payload,'schema version model material_sha256 evidence')
    if payload['schema']!='tribolab.hb-fit-record' or type(payload['version']) is not int or payload['version']!=1 or payload['model']!=MODEL:
        raise ValueError('Неизвестная редакция записи реологии')
    if validate_evidence(payload['evidence'])!=payload['material_sha256']:
        raise ValueError('Снимок материала изменён')
    return payload

def validate_row(row):
    payload=validate_payload(parse(row['payload'].encode('utf-8')))
    if row['material_sha256']!=payload['material_sha256'] or row['digest']!=digest(payload):
        raise ValueError('Контрольная сумма набора HB не совпадает')
    return payload

def entry(row,payload):
    e=payload['evidence']
    return {k:row[k] for k in ('id','created','digest','material_sha256')} | {
        'temperature_C':e['temperature_C'],'source':e['source'],
        'rmse_Pa':e['fit']['rmse_Pa'],'points':e['fit']['points'],'model':MODEL}

class GreaseFitStore:
    def __init__(self,engineering):
        self.engineering=engineering
        with engineering.connect() as c:
            c.execute('CREATE TABLE IF NOT EXISTS grease_fits(id TEXT PRIMARY KEY,created TEXT NOT NULL,digest TEXT NOT NULL,material_sha256 TEXT NOT NULL,payload TEXT NOT NULL)')
            c.execute('CREATE INDEX IF NOT EXISTS grease_fits_material ON grease_fits(material_sha256,created)')
    def dispatch(self,method,p):
        if method=='grease.fit.save':
            shape(p,'evidence');e=p['evidence'];key=validate_evidence(e)
            payload=dict(schema='tribolab.hb-fit-record',version=1,model=MODEL,material_sha256=key,evidence=e)
            sha=digest(payload);raw=canonical(payload).decode('utf-8')
            with self.engineering.connect() as c:
                c.execute('BEGIN IMMEDIATE')
                old=c.execute('SELECT * FROM grease_fits WHERE digest=? ORDER BY id LIMIT 1',(sha,)).fetchone()
                if old is not None:
                    if old['payload']!=raw or old['material_sha256']!=key:raise ValueError('Конфликт контрольной суммы HB')
                    row=dict(old)
                else:
                    if c.execute('SELECT COUNT(*) FROM grease_fits').fetchone()[0]>=MAX_RECORDS:raise ValueError('Лимит 200 наборов HB')
                    row=dict(id=str(uuid4()),created=datetime.now(timezone.utc).isoformat(),digest=sha,material_sha256=key,payload=raw)
                    c.execute('INSERT INTO grease_fits VALUES(?,?,?,?,?)',tuple(row.values()))
            return {'record':entry(row,payload),'evidence':e}
        if method=='grease.fit.find':
            shape(p,'material');key=material_key(p['material'])
            with self.engineering.connect() as c:rows=c.execute('SELECT * FROM grease_fits WHERE material_sha256=? ORDER BY created DESC,id DESC LIMIT 200',(key,)).fetchall()
            result=[]
            # Index search is bounded, and does not refit every stored dataset.
            # Verify content hash and binding; full numerical validation on open.
            for row in rows:
                payload=parse(row['payload'].encode('utf-8'))
                if digest(payload)!=row['digest'] or payload.get('material_sha256')!=key or material_key(payload['evidence']['material'])!=key:
                    raise ValueError('Повреждённая запись HB; открытие отменено')
                result.append(entry(row,payload))
            return result
        if method=='grease.fit.load':
            shape(p,'id material');strings(p,'id',36);key=material_key(p['material'])
            with self.engineering.connect() as c:row=c.execute('SELECT * FROM grease_fits WHERE id=?',(str(UUID(p['id'])),)).fetchone()
            if row is None:raise ValueError('Набор HB не найден')
            if row['material_sha256']!=key:raise ValueError('Набор HB относится к другому снимку материала')
            payload=validate_row(row)
            return {'record':entry(row,payload),'evidence':payload['evidence']}
        raise ValueError('Неизвестная операция реологии')
