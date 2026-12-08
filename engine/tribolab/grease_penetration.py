"""Independent, bounded validation of user-supplied cone penetration traces.

The data are declared by the researcher. Numeric consistency is not scientific
validation or an ASTM/ISO result. No constitutive law, no NLGI/HB conversion.
"""
from bisect import bisect_left
from datetime import datetime, timezone
from hashlib import sha256
from math import fsum, sqrt
from uuid import UUID, uuid4
from .protocol import canonical, parse
from .grease_observations import shape, num, strings, tag
from .grease_cycles import match
from .grease_fits import material_key

SCHEMA='tribolab.penetration-record'
STUDY_SCHEMA='tribolab.penetration-replay/1'
MODEL='measured-linear-replay/1'
SCOPE='free cone, no applied external force; common measured conditions'
LIMITATIONS='User-declared measurements; no constitutive law, no extrapolation, no standard compliance or NLGI inferred.'
UNITS={'t':'s','h':'mm','penetration':'0.1 mm'}
LIMIT=256*1024
MAX_RECORDS=200

def _text(obj,key,limit=500):
    strings(obj,key,limit)
    if not obj[key] or obj[key].strip()!=obj[key]:
        raise ValueError('Нужен непустой текст: '+key)
    return obj[key]

def _protocol(p):
    shape(p,'method cone mass_g cup_mm depth_mm T_C state strokes instrument scope')
    for k in ('method','cone','instrument'):_text(p,k)
    if p['scope']!=SCOPE:raise ValueError('Неизвестная область опыта')
    num(p['mass_g'],.001,10000);num(p['cup_mm'],.01,1000);num(p['depth_mm'],.01,1000)
    num(p['T_C'],-100,300)
    n=num(p['strokes'],0,10000000);s=p['state']
    if n!=int(n) or s not in ('unworked','worked60','prolonged','research') or (
        s=='unworked' and n!=0) or (s=='worked60' and n!=60) or (s=='prolonged' and n<=60):
        raise ValueError('Число ходов не соответствует подготовке')

def _sample(s,m,depth):
    shape(s,'material material_reference lot source rows')
    material_key(m)
    if s['material']!=m['name'].strip() or s['material_reference']!=m['reference']:
        raise ValueError('Измерения относятся к другому материалу')
    _text(s,'material');_text(s,'lot');_text(s,'source');strings(s,'material_reference')
    rows=s['rows']
    if not isinstance(rows,list) or not 2<=len(rows)<=1001:raise ValueError('Нужно 2–1001 измерений')
    last=-1
    for i,r in enumerate(rows):
        shape(r,'t h');t=num(r['t'],0,600)
        if t<=last:raise ValueError('Время не возрастает')
        last=t
        h=r['h']
        if not isinstance(h,list) or len(h)!=3:raise ValueError('Нужны три повторности')
        for v in h:
            if num(v,0,depth)>=depth:raise ValueError('Конус достиг дна образца')
        if i==0 and (t!=0 or any(v!=0 for v in h)):raise ValueError('Нужен нулевой отсчёт')

def _reading(s,t):
    rows=s['rows'];i=bisect_left([r['t'] for r in rows],t)
    if i>=len(rows):raise ValueError('Время вне измерений')
    right=rows[i];exact=right['t']==t
    if exact:h=list(right['h'])
    else:
        left=rows[i-1]
        q=(t-left['t'])/(right['t']-left['t'])
        h=[(1-q)*a+q*b for a,b in zip(left['h'],right['h'])]
    mean=fsum(h)/3
    return dict(material=s['material'],t=t,h=h,mean_mm=mean,penetration_01mm=10*mean,
                sd_mm=sqrt(fsum((v-mean)**2 for v in h)/2),min_mm=min(h),max_mm=max(h),exact=exact)

def validate(r):
    shape(r,'schema version approved materials study time_s readings')
    tag(r,SCHEMA)
    if len(canonical(r))>LIMIT:raise ValueError('Запись пенетрометра превышает 256 КиБ')
    ms=r['materials'];s=r['study']
    shape(s,'schema model approved protocol samples maxTime units limitations')
    if s['schema']!=STUDY_SCHEMA or s['model']!=MODEL or s['approved'] is not False or s['units']!=UNITS or s['limitations']!=LIMITATIONS:
        raise ValueError('Неизвестная модель воспроизведения')
    _protocol(s['protocol'])
    if not isinstance(ms,list) or len(ms) not in (1,2) or not isinstance(s['samples'],list) or len(s['samples'])!=len(ms):
        raise ValueError('Нужен один или два снимка материалов')
    for sample,m in zip(s['samples'],ms):_sample(sample,m,s['protocol']['depth_mm'])
    end=min(x['rows'][-1]['t'] for x in s['samples'])
    if num(s['maxTime'],0,600)!=end:raise ValueError('Общий интервал не совпадает')
    t=num(r['time_s'],0,end)
    match(r['readings'],[_reading(x,t) for x in s['samples']],'penetrometer readings')
    return r

def digest(r):return sha256(canonical(r)).hexdigest()

def validate_row(row):
    row=shape(dict(row),'id name created digest payload')
    strings(row,'id',36);strings(row,'created',80);strings(row,'digest',64)
    if str(UUID(row['id']))!=row['id']:raise ValueError('Неверный ID пенетрометра')
    stamp=datetime.fromisoformat(row['created'])
    if stamp.tzinfo is None or stamp.utcoffset() is None:raise ValueError('Дата без часового пояса')
    _text(row,'name',100)
    if not isinstance(row['payload'],str) or len(row['payload'].encode('utf-8'))>LIMIT:raise ValueError('Неверная запись пенетрометра')
    r=validate(parse(row['payload'].encode('utf-8')))
    if row['digest']!=digest(r) or row['payload']!=canonical(r).decode('utf-8'):
        raise ValueError('Контрольная сумма пенетрометра не совпадает')
    return r

def bind(row,a,b):
    if row is None:return
    r=validate_row(row)
    expected=[a]+([b] if b is not None else [])
    if len(expected)!=len(r['materials']) or any(material_key(x)!=material_key(y) for x,y in zip(expected,r['materials'])):
        raise ValueError('Архив пенетрометра не относится к точным снимкам A/B')

def _reply(r):
    return {'raw':canonical(r).decode('utf-8'),'digest':digest(r)}

def _entry(row):
    return {k:row[k] for k in ('id','name','created','digest')}

class GreasePenStore:
    def __init__(self,engineering):
        self.engineering=engineering
        with engineering.connect() as c:
            c.execute('CREATE TABLE IF NOT EXISTS grease_penetrations(id TEXT PRIMARY KEY,name TEXT NOT NULL,created TEXT NOT NULL,digest TEXT NOT NULL,payload TEXT NOT NULL)')
    def dispatch(self,method,p):
        if method=='grease.pen.list':
            if p:raise ValueError('Лишние параметры')
            with self.engineering.connect() as c:
                return [_entry(x) for x in c.execute('SELECT id,name,created,digest FROM grease_penetrations ORDER BY created DESC,id DESC LIMIT 200')]
        if method in ('grease.pen.inspect','grease.pen.save'):
            shape(p,'raw name' if method.endswith('save') else 'raw')
            raw=p['raw']
            if not isinstance(raw,str) or len(raw.encode('utf-8'))>LIMIT:raise ValueError('Запись пенетрометра превышает 256 КиБ')
            data=_reply(validate(parse(raw.encode('utf-8'))))
            if method.endswith('inspect'):return data
            name=_text(p,'name',100)
            row=dict(id=str(uuid4()),name=name,created=datetime.now(timezone.utc).isoformat(),digest=data['digest'])
            with self.engineering.connect() as c:
                c.execute('BEGIN IMMEDIATE')
                old=c.execute('SELECT * FROM grease_penetrations WHERE name=? AND digest=? ORDER BY id LIMIT 1',(name,row['digest'])).fetchone()
                if old is not None:
                    validate_row(old)
                    if old['payload']!=data['raw']:raise ValueError('Конфликт пенетрометра')
                    return {'record':_entry(old),**data}
                if c.execute('SELECT COUNT(*) FROM grease_penetrations').fetchone()[0]>=MAX_RECORDS:
                    raise ValueError('Лимит 200 записей пенетрометра')
                c.execute('INSERT INTO grease_penetrations VALUES(?,?,?,?,?)',(*row.values(),data['raw']))
            return {'record':row,**data}
        if method=='grease.pen.load':
            shape(p,'id');strings(p,'id',36)
            with self.engineering.connect() as c:
                row=c.execute('SELECT * FROM grease_penetrations WHERE id=?',(str(UUID(p['id'])),)).fetchone()
            if row is None:raise ValueError('Запись пенетрометра не найдена')
            return {'record':_entry(row),**_reply(validate_row(row))}
        raise ValueError('Неизвестная операция пенетрометра')
