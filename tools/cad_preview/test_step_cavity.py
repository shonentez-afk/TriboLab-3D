"""Real STEP/OCCT verification; synthetic solids, not manufacturer geometry."""
import hashlib
import json
import math
from pathlib import Path
import sys
import unittest
from copy import deepcopy

from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakeCylinder
from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut
from OCP.BRep import BRep_Builder
from OCP.TopoDS import TopoDS_Compound
from OCP.gp import gp_Pnt, gp_Ax2, gp_Dir
from OCP.STEPControl import STEPControl_Writer, STEPControl_AsIs
from OCP.IFSelect import IFSelect_RetDone
from OCP.Interface import Interface_Static
from step_cavity import calculate

OUT = Path(sys.argv[1] if len(sys.argv)>1 else "artifacts/step-cavity").resolve()
sys.argv = [sys.argv[0]]


def write_step(path, shape, unit="MM"):
    writer=STEPControl_Writer()
    assert Interface_Static.SetCVal_s("xstep.cascade.unit","MM")
    assert Interface_Static.SetCVal_s("write.step.unit",unit)
    model=writer.Model()
    model.SetLocalLengthUnit(1.0)
    model.SetWriteLengthUnit(25.4 if unit=="INCH" else 1.0)
    assert writer.Transfer(shape,STEPControl_AsIs)==IFSelect_RetDone
    assert writer.Write(str(path))==IFSelect_RetDone
    return dict(file=path.name,sha256=hashlib.sha256(path.read_bytes()).hexdigest())


def box(x, length):
    return BRepPrimAPI_MakeBox(gp_Pnt(x,0,0),length,10,10).Shape()


def compound(shapes):
    c=TopoDS_Compound()
    b=BRep_Builder()
    b.MakeCompound(c)
    for s in shapes:
        b.Add(c,s)
    return c


def request(occupants,zones):
    return dict(schema="tribolab-cavity-input/1",context="Synthetic geometry QA; not an OEM assembly",
                source="Self-generated analytic fixtures",author="TriboLab QA",license="CC0-1.0",
                local_rights=True,boundaries_confirmed=True,components_confirmed=True,
                common_coordinates_confirmed=True,occupants=occupants,zones=zones)


def save(path,data):
    path.write_text(json.dumps(data,indent=2),encoding="utf-8")
    return path


class CavityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        OUT.mkdir(parents=True,exist_ok=True)
        cls.bearing=write_step(OUT/"bearing-box.step",box(0,10))
        cls.housing=write_step(OUT/"housing-box.step",box(10,20))
        cls.parts=[box(2,6),box(5,7),box(20,4),box(40,2)]
        cls.occupants=write_step(OUT/"occupied-boxes.step",compound(cls.parts))
        cls.req=request(cls.occupants,{"bearing":cls.bearing,"housing":cls.housing})

    def test_01_union_of_overlapping_occupants_two_zones(self):
        manifest=save(OUT/"two-zones-input.json",self.req)
        report=calculate(manifest,OUT/"two-zones-report.json")
        self.assertEqual(report["schema"],"tribolab-cavity-report/1")
        self.assertFalse(report["auto_apply_allowed"])
        self.assertFalse(report["production_approved"])
        self.assertFalse(report["geometry_verified_for_oem"])
        self.assertTrue(report["physical_confirmation_required"])
        self.assertEqual(report["kernel"]["transfer_unit"],"mm")
        self.assertFalse(report["kernel"]["triangulation"])
        self.assertEqual(report["kernel"]["boolean_api"],"BOPAlgo_BOP")
        self.assertTrue(report["kernel"]["warnings_rejected"])
        self.assertAlmostEqual(report["zone_overlap_mm3"],0,delta=1e-8)
        self.assertEqual(report["input_files"]["occupants"]["solids"],4)
        for role,gross,occupied,free in (("bearing",1000,800,.2),("housing",2000,600,1.4)):
            z=report["zones"][role]
            self.assertAlmostEqual(z["envelope_mm3"],gross,delta=1e-5)
            self.assertAlmostEqual(z["occupied_mm3"],occupied,delta=1e-5)
            self.assertAlmostEqual(z["free_cm3"],free,delta=1e-8)
            self.assertAlmostEqual(z["max_residual_intersection_mm3"],0,delta=1e-8)
            self.assertLessEqual(z["final_balance_error_mm3"],z["balance_tolerance_mm3"])
        self.assertAlmostEqual(report["total_free_cm3"],1.6,delta=1e-8)
        self.assertEqual(json.loads((OUT/"two-zones-report.json").read_text(encoding="utf-8")),report)
        for entry in (self.occupants,self.bearing,self.housing):
            self.assertEqual(hashlib.sha256((OUT/entry["file"]).read_bytes()).hexdigest(),entry["sha256"])
        reversed_req=deepcopy(self.req)
        reversed_req["occupants"]=write_step(OUT/"occupied-reversed.step",compound(list(reversed(self.parts))))
        rev=calculate(save(OUT/"reversed-input.json",reversed_req),OUT/"reversed-report.json")
        for role in report["zones"]:
            self.assertAlmostEqual(rev["zones"][role]["free_cm3"],report["zones"][role]["free_cm3"],delta=1e-8)
        before=(OUT/"two-zones-report.json").read_bytes()
        with self.assertRaises(ValueError):
            calculate(manifest,OUT/"two-zones-report.json")
        self.assertEqual((OUT/"two-zones-report.json").read_bytes(),before)

    def test_02_cylindrical_ring_and_mixed_step_units(self):
        # The envelope STEP is written in inch units. Metal STEP remains mm.
        axis=gp_Ax2(gp_Pnt(0,0,0),gp_Dir(0,0,1))
        def cylinder(radius):
            return BRepPrimAPI_MakeCylinder(axis,radius,25.4).Shape()
        outer=cylinder(12.7)
        ring=BRepAlgoAPI_Cut(outer,cylinder(10)).Shape()
        envelope=write_step(OUT/"inch-envelope.step",outer,"INCH")
        self.assertIn(b"CONVERSION_BASED_UNIT('INCH'",(OUT/"inch-envelope.step").read_bytes().upper())
        metal=write_step(OUT/"ring-shaft.step",compound([ring,cylinder(5)]))
        req=request(metal,{"bearing":envelope})
        req["calculator_binding"]=dict(schema="tribolab-cavity-binding/1",node="bare",
            bearing_id=None,bearing="QA STEP RING",bearing_maker=None,housing_id=None,
            housing=None,housing_maker=None,housing_family="bare",family="ball",construction="open",
            metal_cage="unknown",width_kind="B",d=10,D=25.4,B=25.4,shaft=None,adapter=None,
            seal=None,seal_article=None,end_cover=None,cad_key=None,manual_brand="")
        report=calculate(save(OUT/"ring-input.json",req),OUT/"ring-report.json")
        self.assertEqual(report["calculator_binding"],req["calculator_binding"])
        invalid=deepcopy(req);invalid["calculator_binding"]["construction"]="sealed"
        with self.assertRaisesRegex(ValueError,"Only explicit named open bearing bindings"):
            calculate(save(OUT/"ring-invalid-binding.json",invalid),OUT/"ring-invalid-binding-report.json")
        expected=math.pi*(100-25)*25.4/1000
        self.assertAlmostEqual(report["zones"]["bearing"]["free_cm3"],expected,delta=1e-6)
        self.assertAlmostEqual(report["total_free_cm3"],expected,delta=1e-6)
        self.assertEqual(set(report["zones"]),{"bearing"})
        print("Cylindrical mixed-unit free volume:",report["total_free_cm3"],flush=True)

    def test_03_reject_overlapping_zones(self):
        req=deepcopy(self.req)
        req["zones"]["housing"]=write_step(OUT/"overlapping-housing.step",box(9,20))
        dst=OUT/"overlap-rejected.json"
        with self.assertRaisesRegex(ValueError,"Bearing and housing envelopes overlap"):
            calculate(save(OUT/"overlap-input.json",req),dst)
        self.assertFalse(dst.exists())

    def test_04_reject_missing_rights_wrong_hash_and_path(self):
        for i, patch in enumerate(("local_rights","boundaries_confirmed","components_confirmed","common_coordinates_confirmed","hash","path")):
            req=deepcopy(self.req)
            if patch=="hash":
                req["occupants"]["sha256"]="0"*64
            elif patch=="path":
                req["occupants"]["file"]="../occupied-boxes.step"
            else:
                req[patch]=False
            dst=OUT/("invalid-"+str(i)+"-report.json")
            expected = ("Source SHA-256 mismatch" if patch=="hash" else
                        "Only a STEP filename" if patch=="path" else "Explicit declaration required: "+patch)
            with self.assertRaisesRegex(ValueError,expected):
                calculate(save(OUT/("invalid-"+str(i)+"-input.json"),req),dst)
            self.assertFalse(dst.exists())

    def test_05_reject_unrelated_assembly(self):
        req=deepcopy(self.req)
        req["occupants"]=write_step(OUT/"unrelated.step",box(100,5))
        dst=OUT/"unrelated-report.json"
        with self.assertRaisesRegex(ValueError,"No confirmed occupied volume in envelope"):
            calculate(save(OUT/"unrelated-input.json",req),dst)
        self.assertFalse(dst.exists())

    def test_06_boolean_kernel_diagnostics_and_independent_volume(self):
        # Exercise the actual pinned API before relying on worker errors.
        from OCP.BOPAlgo import BOPAlgo_BOP, BOPAlgo_COMMON, BOPAlgo_CUT
        from step_cavity import boolean, volume
        probe=BOPAlgo_BOP()
        for name in ("AddArgument","AddTool","SetOperation","SetNonDestructive","SetRunParallel",
                     "Perform","HasErrors","HasWarnings","Shape"):
            self.assertTrue(callable(getattr(probe,name,None)),name)
        probe.SetOperation(BOPAlgo_COMMON)
        probe.Perform()
        self.assertTrue(probe.HasErrors(),"Empty BOP must report an error")
        a,b=box(0,10),box(5,10)
        self.assertAlmostEqual(volume(boolean("common",a,b)),500,delta=1e-5)
        self.assertAlmostEqual(volume(boolean("cut",a,b)),500,delta=1e-5)
        self.assertAlmostEqual(volume(a,strict=True),1000,delta=1e-5)
        self.assertAlmostEqual(volume(b,strict=True),1000,delta=1e-5)
        self.assertAlmostEqual(volume(boolean("common",box(0,10),box(10,10))),0,delta=1e-8)
        self.assertAlmostEqual(volume(boolean("common",box(0,10),box(100,10))),0,delta=1e-8)
        with self.assertRaisesRegex(ValueError,"Unsupported Boolean operation"):
            boolean("invalid",a,b)

if __name__=="__main__":
    unittest.main(verbosity=2)
