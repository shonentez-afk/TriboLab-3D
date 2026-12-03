"""Independent immutable calculation and catalogue revisions; legacy DB untouched."""
from pathlib import Path
from datetime import datetime, timezone
from uuid import uuid4
import sqlite3
from contextlib import contextmanager
from pydantic import Field
from typing import Literal
from .units import StrictModel
from .multicalc import Bearing,Grease,verify_report,BEARINGS,GREASES
from .material_reference_catalog import additional_greases
from .shell_gadus_catalog import shell_gadus_greases,shell_gadus_metadata
from .protocol import canonical,parse
from .assembly import Assembly,TEMPLATES
from .oem_catalog import housing_references
from .oem_kits import node_kits
from .bearing_sizes import bearing_sizes
from .reference_library import reference_library

class SaveReport(StrictModel):
    name:str=Field(min_length=1,max_length=100)
    report:dict
class SaveCatalog(StrictModel):
    kind:Literal['bearing','grease','assembly']
    data:dict
class CatalogBundle(StrictModel):
    schema_version: int = Field(ge=1,le=1)
    items: list[SaveCatalog] = Field(max_length=500)

def normalized(p:SaveCatalog):
    return {'bearing':Bearing,'grease':Grease,'assembly':Assembly}[p.kind].model_validate(p.data).model_dump(mode='json')

class EngineeringStore:
    def __init__(self,path):
        self.path=Path(path).resolve();self.path.parent.mkdir(parents=True,exist_ok=True)
        with self.connect() as c:
            c.execute('BEGIN IMMEDIATE');v=c.execute('PRAGMA user_version').fetchone()[0]
            if v==0:
                c.execute('CREATE TABLE IF NOT EXISTS calculations(id TEXT PRIMARY KEY,name TEXT NOT NULL,created TEXT NOT NULL,digest TEXT NOT NULL,payload TEXT NOT NULL)')
                c.execute('CREATE TABLE IF NOT EXISTS catalog(id TEXT PRIMARY KEY,kind TEXT NOT NULL,created TEXT NOT NULL,payload TEXT NOT NULL)');c.execute('PRAGMA user_version=1')
            elif v!=1:raise ValueError('Unsupported engineering DB version')
    @contextmanager
    def connect(self):
        c=sqlite3.connect(self.path,timeout=5);c.row_factory=sqlite3.Row
        try:
            with c:yield c
        finally:c.close()
    def list(self):
        with self.connect() as c:return [dict(r) for r in c.execute('SELECT id,name,created,digest FROM calculations ORDER BY created DESC,id DESC LIMIT 200')]
    def save(self,p:SaveReport):
        s=verify_report(p.report);name=p.name.strip()
        if not name or any(ord(a)<32 for a in name):raise ValueError('Invalid report name')
        row=dict(id=str(uuid4()),name=name,created=datetime.now(timezone.utc).isoformat(),digest=s['sha256'])
        with self.connect() as c:c.execute('INSERT INTO calculations VALUES(?,?,?,?,?)',(*row.values(),canonical(s).decode()))
        return row
    def load(self,id):
        with self.connect() as c:r=c.execute('SELECT * FROM calculations WHERE id=?',(id,)).fetchone()
        if r is None:raise KeyError(id)
        row=dict(r);s=verify_report(parse(row.pop('payload').encode()));
        if s['sha256']!=row['digest']:raise ValueError('Stored report mismatch')
        return {**row,'report':s}
    def catalog(self):
        with self.connect() as c:rows=[dict(r) for r in c.execute('SELECT * FROM catalog ORDER BY created DESC,id DESC LIMIT 500')]
        return {'bearing':BEARINGS,'bearing_sizes':bearing_sizes(),'reference_library':reference_library(),'grease':[*GREASES,*additional_greases(),*shell_gadus_greases()],'shell_gadus_meta':shell_gadus_metadata(),'assembly_templates':TEMPLATES,'oem_housings':housing_references(),'node_kits':node_kits(),'revisions':[{**{k:v for k,v in r.items() if k!='payload'},'data':parse(r['payload'].encode())} for r in rows]}
    def save_catalog(self,p:SaveCatalog):
        data=normalized(p);r=dict(id=str(uuid4()),kind=p.kind,created=datetime.now(timezone.utc).isoformat())
        with self.connect() as c:c.execute('INSERT INTO catalog VALUES(?,?,?,?)',(*r.values(),canonical(data).decode()))
        return {**r,'data':data}

    def export_catalog(self):
        """Export all user revisions in reproducible content order; no silent truncation."""
        with self.connect() as c:
            rows=c.execute('SELECT kind,payload FROM catalog LIMIT 501').fetchall()
        if len(rows)>500:raise ValueError('Каталог превышает лимит 500 ревизий для одного пакета; данные сохранены в БД')
        items=[dict(kind=r['kind'],data=normalized(SaveCatalog(kind=r['kind'],data=parse(r['payload'].encode())))) for r in rows]
        # An exchange bundle carries kind/data only, not revision UUIDs or creation times.
        # Windows can create multiple rows at the same instant; a re-import allocates
        # fresh UUIDs and timestamps. Sorting by these DB-specific values made the same
        # catalogue export in a different order. Sort normalized content instead.
        # Preserve every saved row, including identical separately saved revisions.
        items.sort(key=lambda item:(item['kind'],canonical(item['data'])))
        bundle=dict(schema_version=1,items=items)
        if len(canonical(bundle))>256*1024:raise ValueError('Пакет каталога превышает 256 КиБ; данные сохранены в БД')
        return bundle

    def import_catalog(self,bundle:CatalogBundle):
        # Validate all rows and normalize old schema fields before opening a write transaction.
        rows=[(p.kind,canonical(normalized(p)).decode()) for p in bundle.items]
        if len(canonical(bundle.model_dump(mode='json')))>256*1024:raise ValueError('Пакет каталога превышает 256 КиБ')
        added=skipped=0
        with self.connect() as c:
            c.execute('BEGIN IMMEDIATE')
            existing=c.execute('SELECT kind,payload FROM catalog').fetchall()
            known={(r['kind'],canonical(normalized(SaveCatalog(kind=r['kind'],data=parse(r['payload'].encode())))).decode()) for r in existing}
            if len(existing)>500:raise ValueError('Каталог превышает лимит обмена; данные сохранены')
            for kind,payload in rows:
                if (kind,payload) in known:skipped+=1;continue
                if len(existing)+added>=500:raise ValueError('После импорта каталог превысит 500 ревизий; импорт отменён')
                c.execute('INSERT INTO catalog VALUES(?,?,?,?)',(str(uuid4()),kind,datetime.now(timezone.utc).isoformat(),payload));known.add((kind,payload));added+=1
        return dict(added=added,skipped=skipped,total=len(rows))
