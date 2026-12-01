import unittest
from copy import deepcopy
from audit import unit_contract,independent,conversions,supplemental

BASE=dict(method_id='Q-SKF-SIDE',result_kind='relube_mass',output_unit='g',actual_status='conditional',actual_value=41.4,
    field_specs=[],input={'bearing':{'outer_mm':180.,'bore_mm':100.,'width_mm':46.},'rpm':500.,
    'grease':{'density':.9},'methods':[{'params':{}}]})

class UnitAuditTests(unittest.TestCase):
    def test_mass_volume_semantic_mismatch(self):
        bad={**BASE,'output_unit':'cm3'}
        with self.assertRaises(AssertionError):unit_contract(bad)
    def test_percent_and_ratio_not_interchangeable(self):
        b=deepcopy(BASE);b['field_specs']=[dict(type='number',key='fraction',unit='1',min=0,max=100)]
        b['input']['methods'][0]['params']['fraction']=30
        with self.assertRaises(AssertionError):unit_contract(b)
    def test_dimensioned_formula_mismatch(self):
        self.assertAlmostEqual(independent(BASE)['independent_value'],41.4)
        with self.assertRaises(AssertionError):independent({**BASE,'actual_value':41.5})
    def test_no_silent_active_coverage_gap(self):
        with self.assertRaises(AssertionError):independent({**BASE,'method_id':'UNKNOWN-ACTIVE'})
        self.assertIsNone(independent({**BASE,'actual_status':'blocked_source','actual_value':None}))
    def test_manual_transfer_distinct_from_formula(self):
        b=deepcopy(BASE);b['method_id']='Q-OEM-RELUBE';b['input']['methods'][0]['params']['value']=41.4
        self.assertEqual(independent(b)['check_type'],'manual_source_transfer')
        with self.assertRaises(AssertionError):independent({**b,'actual_value':42.})
    def test_supplemental_volume_mass_and_unexpected_field(self):
        b=deepcopy(BASE);b['method_id']='Q-KLUBER-STANDSTILL';b['output_unit']='cm3';b['actual_value']=82.8
        b['supplemental_outputs']={'mass_equivalent_g':74.52}
        self.assertAlmostEqual(supplemental(b)[0]['independent_value'],74.52)
        with self.assertRaises(AssertionError):supplemental({**b,'supplemental_outputs':{'mass_equivalent_g':82.8}})
        with self.assertRaises(AssertionError):supplemental({**b,'supplemental_outputs':{}})
    def test_conversion_contract(self):
        self.assertGreater(len(conversions()),100)
if __name__=='__main__':unittest.main()
