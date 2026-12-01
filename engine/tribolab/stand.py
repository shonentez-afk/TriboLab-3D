"""BL1 teaching stand: deterministic A/B calculation and snapshots; no flow solver."""
from contextlib import contextmanager
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
import sqlite3
from typing import Literal
from uuid import uuid4
from pydantic import Field, model_validator
from .units import StrictModel
from .model import DoseRequest
from .protocol import canonical, parse, snapshot, verify

APP_VERSION = '0.1.0-dev2'
STAND_SCHEMA = 1

class StandInput(StrictModel):
    designation: str = Field(default='22220', min_length=1, max_length=80)
    bore_mm: float = Field(default=100., gt=0, le=5000)
    outer_mm: float = Field(default=180., gt=0, le=6000)
    width_mm: float = Field(default=46., gt=0, le=3000)
    initial_mass_g: float = Field(default=60., ge=0, le=1e7)
    density_g_cm3: float = Field(default=.9, gt=0, le=10)
    capacity_cm3: float = Field(default=200., gt=0, le=1e7)
    rpm: float = Field(default=500., ge=0, le=50000)
    temperature_c: float = Field(default=70., ge=-100, le=500)
    serviceable: bool = True
    open_bearing: bool = True
    side_possible: bool = True
    ring_possible: bool = True

    @model_validator(mode='after')
    def dimensions(self):
        if self.outer_mm <= self.bore_mm:
            raise ValueError('D must exceed d')
        # Avoid ill-conditioned display. These are visualization guards, not OEM limits.
        if (self.outer_mm-self.bore_mm)/self.outer_mm < .02 or self.width_mm/self.outer_mm < .02 or self.width_mm/self.outer_mm > 3:
            raise ValueError('G1 display geometry outside prototype range')
        if self.capacity_cm3 < .001 or self.density_g_cm3 < .01:
            raise ValueError('capacity/density outside prototype input range')
        return self

def _v(value, unit, reference):
    return {'quantity': {'value': value, 'unit': unit}, 'evidence': {'origin': 'assumed', 'reference': reference}}

def make_stand(data: StandInput) -> dict:
    ref = 'User-adjustable training input; not verified OEM data'
    shared = dict(designation=data.designation, family='spherical', width_kind='B',
                  bore=_v(data.bore_mm,'mm',ref), outer=_v(data.outer_mm,'mm',ref), width=_v(data.width_mm,'mm',ref),
                  scenario='training', serviceable=data.serviceable, open_bearing=data.open_bearing,
                  fill={'mass':_v(data.initial_mass_g,'g',ref), 'density':_v(data.density_g_cm3,'g/cm3',ref),
                        'capacity':_v(data.capacity_cm3,'cm3','Independent assumed capacity; not derived from G1 mesh')})
    cases = {}
    for path in ('side','ring'):
        # True in UI means hypothetical path considered, not verified construction.
        possible = data.side_possible if path == 'side' else data.ring_possible
        cases[path] = snapshot(DoseRequest.model_validate({**shared,'feed_path':path,'path_confirmed':None if possible else False}))
    payload = {'stand_schema':STAND_SCHEMA, 'app_version':APP_VERSION,
               'input':data.model_dump(mode='json'), 'cases':cases,
               'model_level':'L1_illustrative', 'geometry_level':'G1_schematic',
               'operating_parameters':{'rpm':'illustrative_kinematics_only','temperature_c':'recorded_not_solved'},
               'volume_basis':'independent_assumed_capacity_no_drain'}
    return {**payload,'sha256':sha256(canonical(payload)).hexdigest()}

def _same_json(left, right) -> bool:
    """JSON number equality across Python and JavaScript, never bool == number.

    Compare against a freshly computed authoritative snapshot, including its
    digest and nested digests; only numeric representation may differ.
    """
    if type(left) in (int, float) and type(right) in (int, float):
        return left == right
    if type(left) is not type(right):
        return False
    if isinstance(left, dict):
        return left.keys() == right.keys() and all(_same_json(left[k], right[k]) for k in left)
    if isinstance(left, list):
        return len(left) == len(right) and all(_same_json(a, b) for a, b in zip(left, right))
    return left == right


def check_stand(obj: dict) -> dict:
    if not isinstance(obj,dict):
        raise ValueError('Expected stand object')
    if type(obj.get('stand_schema')) is not int or obj.get('stand_schema') != STAND_SCHEMA:
        raise ValueError('Unsupported stand schema; original must be preserved')
    if obj.get('app_version') != APP_VERSION:
        raise ValueError('Unsupported app version; original must be preserved')
    inp = StandInput.model_validate(obj.get('input'))
    expected = make_stand(inp)
    canonical(obj)  # Reject non-finite numbers and invalid Unicode.
    if not _same_json(obj, expected):
        raise ValueError('Stand hash or recalculated content mismatch')
    if not all(verify(s)['valid'] for s in expected['cases'].values()):
        raise ValueError('Nested engine snapshot invalid')
    return expected

class ProjectInput(StrictModel):
    name: str = Field(min_length=1,max_length=100)
    stand: dict

class ProjectStore:
    """Append-only local snapshots. No mutable executable or file paths from clients."""
    def __init__(self, path: Path):
        self.path = Path(path).resolve()
        self.path.parent.mkdir(parents=True,exist_ok=True)
        with self.connect() as c:
            c.execute('BEGIN IMMEDIATE')
            v = c.execute('PRAGMA user_version').fetchone()[0]
            if v == 0:
                c.execute('CREATE TABLE IF NOT EXISTS projects(id TEXT PRIMARY KEY, name TEXT NOT NULL, created_utc TEXT NOT NULL, digest TEXT NOT NULL, snapshot TEXT NOT NULL)')
                c.execute('PRAGMA user_version=1')
            elif v != 1:
                raise ValueError('Unsupported database version; no migration attempted')
    @contextmanager
    def connect(self):
        c=sqlite3.connect(self.path,timeout=5)
        c.row_factory=sqlite3.Row
        try:
            with c:
                yield c
        finally:
            c.close()
    def list(self):
        with self.connect() as c:
            return [dict(row) for row in c.execute('SELECT id,name,created_utc,digest FROM projects ORDER BY created_utc DESC,id DESC LIMIT 200')]
    def save(self, payload: ProjectInput):
        name=payload.name.strip()
        if not name or any(ord(s)<32 for s in name):
            raise ValueError('Invalid project name')
        snap=check_stand(payload.stand)
        row={'id':str(uuid4()),'name':name,'created_utc':datetime.now(timezone.utc).isoformat(),'digest':snap['sha256']}
        with self.connect() as c:
            c.execute('INSERT INTO projects VALUES(?,?,?,?,?)',(*row.values(),canonical(snap).decode('utf-8')))
        return row
    def load(self, project_id: str):
        with self.connect() as c:
            r=c.execute('SELECT id,name,created_utc,digest,snapshot FROM projects WHERE id=?',(project_id,)).fetchone()
        if r is None:
            raise KeyError('Project not found')
        row=dict(r); snap=check_stand(parse(row.pop('snapshot').encode('utf-8')))
        if row['digest'] != snap['sha256']:
            raise ValueError('Stored digest mismatch')
        return {**row,'stand':snap}
