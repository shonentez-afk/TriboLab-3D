"""Versioned contracts. This prototype is not an approved lubrication norm."""
from typing import Literal
from pydantic import Field, model_validator
from .units import StrictModel, Quantity, value_in

Path = Literal['side','ring']
Origin = Literal['manufacturer','measured','derived','assumed','unknown']
Status = Literal['conditional','missing_input','out_of_domain','unsupported']

class Evidence(StrictModel):
    origin: Origin
    reference: str = Field(min_length=1, max_length=1000)

class InputValue(StrictModel):
    quantity: Quantity
    evidence: Evidence

class Fill(StrictModel):
    mass: InputValue
    density: InputValue
    capacity: InputValue

    @model_validator(mode='after')
    def valid_dimensions(self):
        value_in(self.mass.quantity,'g',nonnegative=True)
        value_in(self.density.quantity,'g/cm3',positive=True)
        value_in(self.capacity.quantity,'cm3',positive=True)
        return self

class DoseRequest(StrictModel):
    designation: str = Field(min_length=1, max_length=120)
    family: Literal['ball','cylindrical','spherical','tapered','thrust']
    bore: InputValue
    outer: InputValue
    width: InputValue
    width_kind: Literal['B','T','H']
    feed_path: Path
    serviceable: bool | None = None
    open_bearing: bool | None = None
    path_confirmed: bool | None = None
    scenario: Literal['training','engineering'] = 'training'
    fill: Fill | None = None

    @model_validator(mode='after')
    def geometry(self):
        d = value_in(self.bore.quantity,'mm',positive=True)
        D = value_in(self.outer.quantity,'mm',positive=True)
        value_in(self.width.quantity,'mm',positive=True)
        if D <= d:
            raise ValueError('outer diameter must exceed bore')
        expected = {'tapered':'T','thrust':'H'}.get(self.family,'B')
        if self.width_kind != expected:
            raise ValueError(f'expected width kind {expected}')
        return self

class FillResult(StrictModel):
    initial_mass_g: float
    added_mass_g: float
    total_mass_g: float
    requested_volume_cm3: float
    requested_fill_percent: float
    capacity_cm3: float
    overflow_cm3: float
    origin: Literal['analytical_no_drain'] = 'analytical_no_drain'

class DoseResult(StrictModel):
    status: Status
    method_id: str
    method_version: str = 'draft-0.1.0'
    source: str = 'SKF Rolling bearings PUB BU/P1 17000/1 EN, B.4, pp. 113-114; primary-source review pending'
    result_kind: Literal['relubrication_mass'] = 'relubrication_mass'
    subject_zone: Literal['bearing'] = 'bearing'
    feed_path: Path
    dose: Quantity | None = None
    fill: FillResult | None = None
    formula: str | None = None
    warnings: tuple[str,...] = ()
    missing: tuple[str,...] = ()
    production_approved: Literal[False] = False
