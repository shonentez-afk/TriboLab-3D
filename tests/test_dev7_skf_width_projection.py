'''DEV7 source-bound width projection: no formula coefficient changes.'''
from types import SimpleNamespace
import math
from tribolab.quick_draft_store import planning_source_shared
from tribolab.quick_methods import quick_spec,calculate_quick
from tribolab.multicalc import METHODS

def test_axial_source_projection():
    for mid,k in [('Q-SKF-SIDE',.005),('Q-SKF-RING',.002)]:
        for family,axial in [('tapered',16.25),('thrust',20.5)]:
            spec=quick_spec(METHODS[mid])
            ctx=SimpleNamespace(shared={'family':family,'outer_mm':52,'width_mm':15},axialWidth=axial)
            inputs=planning_source_shared(mid,ctx,spec)
            assert inputs['width_mm']==axial
            assert ctx.shared['width_mm']==15
            r=calculate_quick(dict(id=mid,shared=inputs,params={}))
            assert r['status']=='arithmetic' and math.isclose(r['value'],k*52*axial)
            ctx.axialWidth=None
            inputs=planning_source_shared(mid,ctx,spec)
            assert inputs['width_mm'] is None
            r=calculate_quick(dict(id=mid,shared=inputs,params={}))
            assert r['status']=='missing_input' and r['value'] is None

def test_other_methods_and_radial_width_stay_b():
    ctx=SimpleNamespace(shared={'family':'tapered','outer_mm':52,'width_mm':15},axialWidth=16.25)
    assert planning_source_shared('Q-NKE-M',ctx,quick_spec(METHODS['Q-NKE-M']))['width_mm']==15
    ctx.shared['family']='ball'
    assert planning_source_shared('Q-SKF-SIDE',ctx,quick_spec(METHODS['Q-SKF-SIDE']))['width_mm']==15
