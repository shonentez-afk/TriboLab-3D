"""Immutable HB evidence with exact material-content binding.

Retains raw points, the original regression, and its source. Validation
independently checks the residual, not experimental provenance or applicability.
No catalogue or OEM passport writes.
"""
from datetime import datetime, timezone
from hashlib import sha256
from math import fsum, sqrt, isclose
from uuid import UUID, uuid4
from .protocol import canonical, parse
from .grease_observations import shape, num, strings, tag, material

LIMIT=256*1024
MAX_RECORDS=500

def material_key(m):
    material(m)
    if not m['name'].strip():
        raise ValueError('Нужна конкретная карточка материала')
    snapshot={k:int(v) if type(v) is float and v.is_integer() else v for k,v in m.items()}
    return sha256(canonical(snapshot)).hexdigest()

def validate_fit(o):
    shape(o,'schema version approved material temperature_C source fit points')
    tag(o,'tribolab.hb-fit')
    if len(canonical(o))>LIMIT:raise ValueError('Набор HB превышает 256 КиБ')
    material_key(o['material'])
    strings(o,'source',200)
    if not o['source'].strip():raise ValueError('Нужен источник измерений')
    num(o['temperature_C'],-100,300)
    f=shape(o['fit'],'tau K n rmse_Pa gamma_min gamma_max points approved')
    if f['approved'] is not False:raise ValueError('Исследовательский набор не утверждён')
    tau=num(f['tau'],0,5000);K=num(f['K'],.01,5000);n=num(f['n'],.1,2)
    rmse=num(f['rmse_Pa'],0)
    pts=o['points']
    if not isinstance(pts,list) or not 4<=len(pts)<=5000 or type(f['points']) is not int or f['points']!=len(pts):
        raise ValueError('Количество измерений не совпадает')
    for p in pts:
        if not isinstance(p,list) or len(p)!=2:raise ValueError('Нужны пары γ, τ')
        num(p[0],1e-6,1e6);num(p[1],1e-9,1e8)
    gs=[p[0] for p in pts];lo=min(gs);hi=max(gs)
    if len(set(gs))<4 or hi/lo<2 or num(f['gamma_min'])!=lo or num(f['gamma_max'])!=hi:
        raise ValueError('Диапазон экспериментальных данных не совпадает')
    independent=sqrt(fsum((tau+K*g**n-y)**2 for g,y in pts)/len(pts))
    scale=max(max(abs(tau+K*g**n),abs(y)) for g,y in pts)
    if not isclose(independent,rmse,rel_tol=1e-8,abs_tol=max(1e-8,scale*2e-14)):
        raise ValueError('RMSE не соответствует сохранённым точкам и HB')
    return o

def ensure_fit_table(engineering):
    with engineering.connect() as c:
        c.execute('CREATE TABLE IF NOT EXISTS grease_hb_fits(id TEXT PRIMARY KEY,name TEXT NOT NULL,created TEXT NOT NULL,digest TEXT NOT NULL,material_digest TEXT NOT NULL,payload TEXT NOT NULL)')
        c.execute('CREATE INDEX IF NOT EXISTS grease_hb_material ON grease_hb_fits(material_digest)')

def checked_row(row):
    o=validate_fit(parse(row['payload'].encode('utf-8')))
    if sha256(canonical(o)).hexdigest()!=row['digest'] or material_key(o['material'])!=row['material_digest']:
        raise ValueError('Контрольная сумма набора HB не совпадает')
    return o

def metadata(row,o):
    return {**{k:row[k] for k in ('id','name','created','digest','material_digest')},
            'temperature_C':o['temperature_C'],'source':o['source'],'points':o['fit']['points'],
            'rmse_Pa':o['fit']['rmse_Pa']}

class GreaseFitStore:
    def __init__(self,engineering):
        self.engineering=engineering
        ensure_fit_table(engineering)
    def dispatch(self,method,p):
        if method=='grease.fit.save':
            shape(p,'evidence');o=validate_fit(p['evidence']);raw=canonical(o);digest=sha256(raw).hexdigest();key=material_key(o['material'])
            with self.engineering.connect() as c:
                c.execute('BEGIN IMMEDIATE')
                old=c.execute('SELECT * FROM grease_hb_fits WHERE digest=? ORDER BY id LIMIT 1',(digest,)).fetchone()
                if old is not None:
                    checked_row(old)
                    if old['payload']!=raw.decode('utf-8'):raise ValueError('Конфликт содержимого HB')
                    return metadata(old,o)
                if c.execute('SELECT COUNT(*) FROM grease_hb_fits').fetchone()[0]>=MAX_RECORDS:
                    raise ValueError('Лимит 500 наборов HB; сохранённые данные не изменены')
                row=dict(id=str(uuid4()),name=o['material']['name'][:100].strip(),created=datetime.now(timezone.utc).isoformat(),digest=digest,material_digest=key,payload=raw.decode('utf-8'))
                c.execute('INSERT INTO grease_hb_fits VALUES(?,?,?,?,?,?)',tuple(row.values()))
                return metadata(row,o)
        if method=='grease.fit.find':
            shape(p,'material');key=material_key(p['material'])
            with self.engineering.connect() as c:
                return [metadata(row,checked_row(row)) for row in c.execute('SELECT * FROM grease_hb_fits WHERE material_digest=? ORDER BY created DESC,id DESC',(key,))]
        if method=='grease.fit.load':
            shape(p,'id material');strings(p,'id',36);key=material_key(p['material'])
            with self.engineering.connect() as c:
                row=c.execute('SELECT * FROM grease_hb_fits WHERE id=?',(str(UUID(p['id'])),)).fetchone()
            if row is None:raise KeyError(p['id'])
            o=checked_row(row)
            if row['material_digest']!=key:raise ValueError('Набор относится к другой карточке материала')
            return {'evidence':o,'digest':row['digest']}
        raise ValueError('Неизвестная операция архива HB')
