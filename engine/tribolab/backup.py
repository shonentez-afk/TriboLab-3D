"""Versioned, complete logical backup of the two known SQLite v1 stores.

No SQL, paths, database files or executable content from the client. A backup
is not an active project. Preview is read-only. Merge is append-only, UUID-
preserving, idempotent and all-or-nothing across the attached databases.
Only rollback-journal mode is accepted for SQLite multi-file atomic commits.
"""
from base64 import b64encode,b64decode
from contextlib import contextmanager
from datetime import datetime
import gzip
from hashlib import sha256
from pathlib import Path
import sqlite3
from uuid import UUID
import zlib
from pydantic import Field
from .units import StrictModel
from .protocol import canonical,parse
from .multicalc import verify_report
from .stand import check_stand
from .engineering_store import SaveCatalog,normalized
from .grease_observations import GreaseObservationStore,validate as validate_observation
from .grease_fits import GreaseFitStore,validate_row as validate_fit_row,MAX_RECORDS as MAX_FITS
from .grease_cycles import GreaseCycleStore,validate_row as validate_cycle_row,MAX_RECORDS as MAX_CYCLES
from .grease_l1_report import GreaseL1Store,validate_row as validate_l1_row,MAX_RECORDS as MAX_L1
from .grease_penetration import GreasePenStore,validate_row as validate_pen_row,MAX_RECORDS as MAX_PEN

SCHEMA='tribolab-backup/1'
SCHEMA_V2='tribolab-backup/2'
SCHEMA_V3='tribolab-backup/3'
SCHEMA_V4='tribolab-backup/4'
SCHEMA_V5='tribolab-backup/5'
SCHEMA_V6='tribolab-backup/6'
MAX_RAW=16*1024*1024
MAX_COMPRESSED=650*1024
MAX_FILE=900*1024
MAX_ROWS=20000
# Table names and columns are fixed here, never supplied by a file.
TABLES={
    'calculations':('main.calculations',('id','name','created','digest','payload')),
    'catalog':('main.catalog',('id','kind','created','payload')),
    'projects':('legacy.projects',('id','name','created_utc','digest','snapshot')),
    'grease_observations':('main.grease_observations',('id','name','created','digest','payload')),
    'grease_fits':('main.grease_fits',('id','created','digest','material_sha256','payload')),
    'grease_cycles':('main.grease_cycles',('id','name','created','digest','payload')),
    'grease_l1_reports':('main.grease_l1_reports',('id','name','created','digest','payload')),
    'grease_penetrations':('main.grease_penetrations',('id','name','created','digest','payload')),
}
V5_TABLES=tuple(k for k in TABLES if k!='grease_penetrations')
V1_TABLES=tuple(k for k in V5_TABLES if k not in ('grease_observations','grease_fits','grease_cycles','grease_l1_reports'))
V2_TABLES=tuple(k for k in V5_TABLES if k not in ('grease_fits','grease_cycles','grease_l1_reports'))
V3_TABLES=tuple(k for k in V5_TABLES if k not in ('grease_cycles','grease_l1_reports'))
V4_TABLES=tuple(k for k in V5_TABLES if k!='grease_l1_reports')
SCHEMA_TABLES={SCHEMA:V1_TABLES,SCHEMA_V2:V2_TABLES,SCHEMA_V3:V3_TABLES,SCHEMA_V4:V4_TABLES,SCHEMA_V5:V5_TABLES,SCHEMA_V6:tuple(TABLES)}
class BackupImport(StrictModel):
    raw:str=Field(max_length=MAX_FILE)
class BackupMerge(BackupImport):
    expected_sha256:str=Field(pattern=r'^[0-9a-f]{64}$')
    confirmed:bool=False

def validate_row(table,row):
    _,cols=TABLES[table]
    if not isinstance(row,dict) or set(row)!=set(cols) or not all(type(v) is str for v in row.values()):
        raise ValueError('Неверная структура записи '+table)
    if str(UUID(row['id']))!=row['id']:raise ValueError('Неверный UUID записи')
    stamp=datetime.fromisoformat(row.get('created',row.get('created_utc')))
    if stamp.tzinfo is None or stamp.utcoffset() is None:raise ValueError('Дата записи без часового пояса')
    if 'name' in row:
        n=row['name']
        if not n or n.strip()!=n or len(n)>100 or any(ord(x)<32 for x in n):
            raise ValueError('Неверное имя архивной записи')
    if table=='calculations':
        s=verify_report(parse(row['payload'].encode('utf-8')))
        if s['sha256']!=row['digest']:raise ValueError('Контрольная сумма архивного паспорта не совпадает')
    elif table=='projects':
        s=check_stand(parse(row['snapshot'].encode('utf-8')))
        if s['sha256']!=row['digest']:raise ValueError('Контрольная сумма снимка стенда не совпадает')
    elif table=='grease_observations':
        o=validate_observation(parse(row['payload'].encode('utf-8')))
        if sha256(canonical(o)).hexdigest()!=row['digest']:raise ValueError('Контрольная сумма наблюдения не совпадает')
    elif table=='grease_fits':validate_fit_row(row)
    elif table=='grease_cycles':validate_cycle_row(row)
    elif table=='grease_l1_reports':validate_l1_row(row)
    elif table=='grease_penetrations':validate_pen_row(row)
    else:
        # Validate against supported catalog schema, retain original saved text.
        normalized(SaveCatalog(kind=row['kind'],data=parse(row['payload'].encode('utf-8'))))
    return row

def unpack(raw):
    if len(raw.encode('utf-8'))>MAX_FILE:raise ValueError('Файл резервной копии превышает 900 КиБ')
    outer=parse(raw.encode('utf-8'))
    if not isinstance(outer,dict) or set(outer)!= {'schema','codec','sha256','content_base64','counts'} or outer['schema'] not in SCHEMA_TABLES or outer['codec']!='gzip+base64':
        raise ValueError('Неизвестный формат резервной копии')
    if type(outer['content_base64']) is not str:raise ValueError('Некорректное содержимое копии')
    data=b64decode(outer['content_base64'],validate=True)
    if len(data)>MAX_COMPRESSED:raise ValueError('Сжатая копия превышает 650 КиБ')
    d=zlib.decompressobj(31)
    try:body=d.decompress(data,MAX_RAW+1)
    except zlib.error as e:raise ValueError('Повреждённое сжатое содержимое') from e
    if len(body)>MAX_RAW or not d.eof or d.unconsumed_tail or d.unused_data:
        raise ValueError('Некорректный gzip или превышен лимит 16 МиБ')
    digest=sha256(body).hexdigest()
    if digest!=outer['sha256']:raise ValueError('Контрольная сумма копии не совпадает')
    obj=parse(body)
    tables=SCHEMA_TABLES[outer['schema']]
    if not isinstance(obj,dict) or set(obj)!= {'schema','tables'} or obj['schema']!=outer['schema'] or not isinstance(obj['tables'],dict) or set(obj['tables'])!=set(tables):
        raise ValueError('Неподдерживаемая версия таблиц')
    rows=obj['tables'];counts={}
    total=0
    for table in tables:
        group=rows[table]
        if not isinstance(group,list):raise ValueError('Некорректный список записей')
        if table=='grease_observations' and len(group)>500:raise ValueError('Копия превышает 500 наблюдений')
        if table=='grease_fits' and len(group)>MAX_FITS:raise ValueError('Копия превышает 200 наборов HB')
        if table=='grease_cycles' and len(group)>MAX_CYCLES:raise ValueError('Копия превышает 200 циклов')
        if table=='grease_l1_reports' and len(group)>MAX_L1:raise ValueError('Копия превышает 200 отчётов L1')
        if table=='grease_penetrations' and len(group)>MAX_PEN:raise ValueError('Копия превышает 200 записей пенетрометра')
        total+=len(group)
        if total>MAX_ROWS:raise ValueError('Копия превышает 20000 записей')
        seen=set()
        for row in group:
            validate_row(table,row)
            if table=='grease_l1_reports' and outer['schema']!=SCHEMA_V6 and parse(row['payload'].encode('utf-8'))['version']!=1:
                raise ValueError('Отчёт L1 v2 требует резервной копии v6')
            if row['id'] in seen:raise ValueError('Повтор UUID в копии')
            seen.add(row['id'])
        counts[table]=len(group)
    if not isinstance(outer['counts'],dict) or set(outer['counts'])!=set(counts) or any(type(outer['counts'][k]) is not int or outer['counts'][k]!=v for k,v in counts.items()):
        raise ValueError('Количество записей в копии не совпадает')
    return digest,rows,counts

class BackupService:
    def __init__(self,engineering,stand):
        self.engineering=Path(engineering.path).resolve()
        self.stand=Path(stand.path).resolve()
        # Additive table in the existing engineering v1 DB, no migration of passports.
        GreaseObservationStore(engineering)
        GreaseFitStore(engineering)
        GreaseCycleStore(engineering)
        GreaseL1Store(engineering)

    @contextmanager
    def transaction(self):
        if self.engineering==self.stand or not self.engineering.is_file() or not self.stand.is_file():
            raise ValueError('Обе локальные базы должны существовать')
        c=sqlite3.connect(self.engineering,timeout=10)
        c.row_factory=sqlite3.Row
        try:
            c.execute('ATTACH DATABASE ? AS legacy',(str(self.stand),))
            # SQLite super-journal provides atomic commits for attached disk
            # databases when WAL is not in use. Fail closed on other modes.
            for db in ('main','legacy'):
                if c.execute(f'PRAGMA {db}.user_version').fetchone()[0]!=1:
                    raise ValueError('Неподдерживаемая версия базы')
                if c.execute(f'PRAGMA {db}.journal_mode').fetchone()[0].lower()!='delete':
                    raise ValueError('Для атомарной копии требуется штатный DELETE journal mode')
                c.execute(f'PRAGMA {db}.synchronous=FULL')
            c.execute('BEGIN IMMEDIATE')
            with c:
                yield c
        finally:
            c.close()

    def export(self):
        rows={};n=0;size=0
        with self.transaction() as c:
            for table,(sql,cols) in TABLES.items():
                group=[]
                for x in c.execute(f'SELECT {",".join(cols)} FROM {sql} ORDER BY id'):
                    r=dict(x);n+=1;size+=len(canonical(r))+1
                    if n>MAX_ROWS or size>MAX_RAW-1024:raise ValueError('Копия превышает лимит; ничего не выгружено и данные сохранены')
                    group.append(validate_row(table,r))
                rows[table]=group
        # Preserve byte-compatible v1 export when no research data exist.
        has_pen=bool(rows['grease_penetrations']) or any(parse(r['payload'].encode('utf-8'))['version']==2 for r in rows['grease_l1_reports'])
        schema=SCHEMA_V6 if has_pen else SCHEMA_V5 if rows['grease_l1_reports'] else SCHEMA_V4 if rows['grease_cycles'] else SCHEMA_V3 if rows['grease_fits'] else SCHEMA_V2 if rows['grease_observations'] else SCHEMA
        rows={k:rows[k] for k in SCHEMA_TABLES[schema]}
        body=canonical(dict(schema=schema,tables=rows))
        if len(body)>MAX_RAW:raise ValueError('Копия превышает 16 МиБ')
        data=gzip.compress(body,mtime=0)
        if len(data)>MAX_COMPRESSED:raise ValueError('Сжатая копия превышает 650 КиБ; данные сохранены, частичная копия не создаётся')
        return dict(schema=schema,codec='gzip+base64',sha256=sha256(body).hexdigest(),
                    counts={k:len(v) for k,v in rows.items()},content_base64=b64encode(data).decode('ascii'))

    def _plan(self,c,rows):
        pending={};counts={}
        for table,(sql,cols) in TABLES.items():
            if table not in rows:continue
            items=[];skipped=0
            for row in rows[table]:
                old=c.execute(f'SELECT {",".join(cols)} FROM {sql} WHERE id=?',(row['id'],)).fetchone()
                if old is None:items.append(row)
                elif dict(old)==row:skipped+=1
                else:raise ValueError(f'Конфликт UUID в {table}: {row["id"]}; ни одна запись не изменена')
            if table=='grease_observations' and c.execute('SELECT COUNT(*) FROM main.grease_observations').fetchone()[0]+len(items)>500:
                raise ValueError('После объединения будет больше 500 наблюдений; импорт отменён')
            if table=='grease_fits' and c.execute('SELECT COUNT(*) FROM main.grease_fits').fetchone()[0]+len(items)>MAX_FITS:
                raise ValueError('После объединения будет больше 200 наборов HB; импорт отменён')
            if table=='grease_cycles' and c.execute('SELECT COUNT(*) FROM main.grease_cycles').fetchone()[0]+len(items)>MAX_CYCLES:
                raise ValueError('После объединения будет больше 200 циклов; импорт отменён')
            if table=='grease_l1_reports' and c.execute('SELECT COUNT(*) FROM main.grease_l1_reports').fetchone()[0]+len(items)>MAX_L1:
                raise ValueError('После объединения будет больше 200 отчётов L1; импорт отменён')
            if table=='grease_penetrations' and c.execute('SELECT COUNT(*) FROM main.grease_penetrations').fetchone()[0]+len(items)>MAX_PEN:
                raise ValueError('После объединения будет больше 200 записей пенетрометра; импорт отменён')
            pending[table]=items;counts[table]=dict(add=len(items),skip=skipped)
        return pending,counts

    def preview(self,p:BackupImport):
        digest,rows,counts=unpack(p.raw)
        with self.transaction() as c:_,plan=self._plan(c,rows)
        return dict(sha256=digest,counts=counts,plan=plan)

    def merge(self,p:BackupMerge):
        if not p.confirmed:raise ValueError('Требуется явное подтверждение объединения')
        digest,rows,counts=unpack(p.raw)
        if digest!=p.expected_sha256:raise ValueError('Выбран другой файл после предварительной проверки')
        with self.transaction() as c:
            pending,plan=self._plan(c,rows)
            for table,(sql,cols) in TABLES.items():
                if table not in pending:continue
                c.executemany(f'INSERT INTO {sql} ({",".join(cols)}) VALUES ({",".join("?" for _ in cols)})',
                              [tuple(r[k] for k in cols) for r in pending[table]])
        return dict(sha256=digest,counts=counts,plan=plan)
