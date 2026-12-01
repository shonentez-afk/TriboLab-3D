"""Finite, explicitly whitelisted unit conversions for the BL1 prototype.

The full Pint integration is a separate acceptance gate. Never infer units.
"""
from math import isfinite
from typing import Literal
from pydantic import BaseModel, ConfigDict, model_validator

Unit = Literal['m','mm','cm','kg','g','m3','cm3','kg/m3','g/cm3','rpm','rad/s',
               'degC','K','delta_degC','delta_K','N','kN','N*m','Pa','kPa','h','s']
# dimension, scale to SI, offset to SI; absolute and differential T are distinct.
UNITS = {
    'm': ('length',1.,0.), 'mm': ('length',.001,0.), 'cm': ('length',.01,0.),
    'kg': ('mass',1.,0.), 'g': ('mass',.001,0.),
    'm3': ('volume',1.,0.), 'cm3': ('volume',1e-6,0.),
    'kg/m3': ('density',1.,0.), 'g/cm3': ('density',1000.,0.),
    'rpm': ('angular_speed',2*3.141592653589793/60,0.), 'rad/s': ('angular_speed',1.,0.),
    'degC': ('temperature',1.,273.15), 'K': ('temperature',1.,0.),
    'delta_degC': ('temperature_difference',1.,0.), 'delta_K': ('temperature_difference',1.,0.),
    'N': ('force',1.,0.), 'kN': ('force',1000.,0.), 'N*m': ('moment',1.,0.),
    'Pa': ('pressure',1.,0.), 'kPa': ('pressure',1000.,0.),
    'h': ('time',3600.,0.), 's': ('time',1.,0.),
}

class StrictModel(BaseModel):
    model_config = ConfigDict(extra='forbid', frozen=True, strict=True, allow_inf_nan=False)

class Quantity(StrictModel):
    value: float
    unit: Unit

    @model_validator(mode='after')
    def finite_si(self):
        dim, scale, offset = UNITS[self.unit]
        v = self.value*scale + offset
        if not isfinite(v) or (dim == 'temperature' and v < 0):
            raise ValueError('invalid physical quantity')
        return self

    @property
    def dimension(self) -> str:
        return UNITS[self.unit][0]

    def to(self, unit: Unit) -> 'Quantity':
        if unit not in UNITS or UNITS[unit][0] != self.dimension:
            raise ValueError('incompatible dimensions')
        _, scale, offset = UNITS[self.unit]
        _, target, target_offset = UNITS[unit]
        return Quantity(value=(self.value*scale + offset - target_offset)/target, unit=unit)

def value_in(q: Quantity, unit: Unit, *, positive=False, nonnegative=False) -> float:
    x = q.to(unit).value
    if positive and x <= 0 or nonnegative and x < 0:
        raise ValueError(f'quantity must be {"positive" if positive else "nonnegative"}')
    return x
