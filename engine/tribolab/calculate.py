from .model import DoseRequest, DoseResult, FillResult
from .units import Quantity, value_in

def calculate(req: DoseRequest) -> DoseResult:
    method = 'Q-SKF-SIDE' if req.feed_path == 'side' else 'Q-SKF-RING'
    common = dict(method_id=method,feed_path=req.feed_path)
    if req.serviceable is False or req.open_bearing is False or req.path_confirmed is False:
        return DoseResult(status='out_of_domain',**common,warnings=('Not an open serviceable bearing with the selected feed path.',))
    missing = tuple(k for k in ('serviceable','open_bearing','path_confirmed') if getattr(req,k) is None)
    unknown = tuple(k for k in ('bore','outer','width') if getattr(req,k).evidence.origin == 'unknown')
    if unknown or (req.scenario == 'engineering' and missing):
        return DoseResult(status='missing_input',**common,missing=unknown+missing)
    if req.scenario == 'engineering' and any(getattr(req,k).evidence.origin == 'assumed' for k in ('bore','outer','width')):
        return DoseResult(status='missing_input',**common,missing=('confirmed_geometry',))
    D = value_in(req.outer.quantity,'mm',positive=True)
    B = value_in(req.width.quantity,'mm',positive=True)
    coeff = .005 if req.feed_path == 'side' else .002 # g/mm^2, native SKF dimensions
    dose = Quantity(value=coeff*D*B,unit='g')
    warnings = ['Draft calculation, not an approved service instruction. Verify OEM, method revision and actual construction.']
    if req.scenario == 'training':
        warnings.append('Training scenario, not an actual bearing assembly.')
    if missing:
        warnings.append('Feed path/serviceability conditions are hypothetical.')
    fill = None
    if req.fill:
        if any(getattr(req.fill,k).evidence.origin == 'unknown' for k in ('mass','density','capacity')):
            warnings.append('Fill unavailable: unknown input evidence.')
        elif req.scenario == 'engineering' and any(getattr(req.fill,k).evidence.origin == 'assumed' for k in ('mass','density','capacity')):
            warnings.append('Fill unavailable: assumed inputs in engineering scenario.')
        else:
            m = value_in(req.fill.mass.quantity,'g',nonnegative=True)
            rho = value_in(req.fill.density.quantity,'g/cm3',positive=True)
            V = value_in(req.fill.capacity.quantity,'cm3',positive=True)
            total = m+dose.value
            requested = total/rho
            fill = FillResult(initial_mass_g=m,added_mass_g=dose.value,total_mass_g=total,
                requested_volume_cm3=requested,requested_fill_percent=100*requested/V,
                capacity_cm3=V,overflow_cm3=max(0.,requested-V))
            warnings.append('No-drain arithmetic; not a flow/distribution or pressure prediction.')
            if fill.overflow_cm3 > 0:
                warnings.append('Requested material exceeds capacity; excess recorded, not silently discarded.')
    return DoseResult(status='conditional',**common,dose=dose,fill=fill,
        formula=f'{coeff} g/mm^2 * {D:g} mm * {B:g} mm',warnings=tuple(warnings),missing=missing)
