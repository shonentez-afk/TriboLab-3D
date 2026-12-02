"""Real OCCT smoke on own generated B-rep, never substitute for original archive."""
from copy import deepcopy
import hashlib
import json
import math
import re
from pathlib import Path
import struct
import sys
import unittest

from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakeCylinder
from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut
from OCP.BRep import BRep_Builder
from OCP.TopoDS import TopoDS_Compound
from OCP.gp import gp_Pnt, gp_Ax2, gp_Dir
from OCP.STEPControl import STEPControl_Writer, STEPControl_AsIs
from OCP.IFSelect import IFSelect_RetDone
from OCP.Interface import Interface_Static
from step_to_glb import convert

OUT=Path(sys.argv[1] if len(sys.argv)>1 else "artifacts/step-preview").resolve()
sys.argv=[sys.argv[0]]

CONFIG=dict(source="Own synthetic B-rep QA; not OEM",author="TriboLab QA",license="CC0-1.0",
            accuracy="reference",axes="z-up",deflection_mm=.1,local_rights=True)


def write_step(path,shape,unit="MM"):
    writer=STEPControl_Writer()
    assert Interface_Static.SetCVal_s("xstep.cascade.unit","MM")
    assert Interface_Static.SetCVal_s("write.step.unit",unit)
    # OCCT 7.8.1 constructs the model before this static option changes.
    # Its WriteLengthUnit is cached separately from the STEP unit header.
    # Set both explicitly for a true inch fixture, not mm values labelled INCH.
    model=writer.Model()
    model.SetLocalLengthUnit(1.0)
    model.SetWriteLengthUnit(25.4 if unit=="INCH" else 1.0)
    assert model.WriteLengthUnit()==(25.4 if unit=="INCH" else 1.0)
    assert writer.Transfer(shape,STEPControl_AsIs)==IFSelect_RetDone
    assert writer.Write(str(path))==IFSelect_RetDone


def check_glb(path,meta):
    data=path.read_bytes()
    assert len(data)==meta["glb"]["bytes"]
    assert hashlib.sha256(data).hexdigest()==meta["glb"]["sha256"]
    assert struct.unpack_from("<III",data)==(0x46546c67,2,len(data))
    n,t=struct.unpack_from("<II",data,12)
    assert t==0x4e4f534a
    doc=json.loads(data[20:20+n])
    bsize,btype=struct.unpack_from("<II",data,20+n)
    assert btype==0x004e4942 and 28+n+bsize==len(data)
    binary=data[28+n:]
    assert doc["asset"]["version"]=="2.0" and len(doc["buffers"])==1
    assert "uri" not in doc["buffers"][0]
    all_pts=[];nt=0;nv=0
    for node in doc["nodes"]:
        mesh=doc["meshes"][node["mesh"]]
        for p in mesh["primitives"]:
            pos=doc["accessors"][p["attributes"]["POSITION"]]
            ind=doc["accessors"][p["indices"]]
            pv=doc["bufferViews"][pos["bufferView"]]
            iv=doc["bufferViews"][ind["bufferView"]]
            assert pos["componentType"]==5126 and ind["componentType"]==5125
            pts=list(struct.iter_unpack("<fff",binary[pv["byteOffset"]:pv["byteOffset"]+pv["byteLength"]]))
            ids=[x[0] for x in struct.iter_unpack("<I",binary[iv["byteOffset"]:iv["byteOffset"]+iv["byteLength"]])]
            assert len(pts)==pos["count"] and len(ids)==ind["count"] and max(ids)<len(pts)
            assert all(math.isfinite(v) for point in pts for v in point)
            assert set(ids)==set(range(len(pts)))
            all_pts+=pts;nv+=len(pts);nt+=len(ids)//3
    extents=[1000*(max(p[i] for p in all_pts)-min(p[i] for p in all_pts)) for i in range(3)]
    assert nv==meta["checks"]["mesh_vertices"] and nt==meta["checks"]["mesh_triangles"]
    assert all(abs(a-b)<.0001 for a,b in zip(extents,meta["checks"]["mesh_size_mm"]))
    return extents


class StepPreview(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        OUT.mkdir(parents=True,exist_ok=True)

    def test_01_real_multi_solid(self):
        # Ring with an actual through-hole plus a translated box.
        axis=gp_Ax2(gp_Pnt(0,0,0),gp_Dir(0,0,1))
        ring=BRepAlgoAPI_Cut(BRepPrimAPI_MakeCylinder(axis,31,16).Shape(),
                            BRepPrimAPI_MakeCylinder(axis,15,16).Shape()).Shape()
        box=BRepPrimAPI_MakeBox(gp_Pnt(50,5,0),10,20,30).Shape()
        builder=BRep_Builder();compound=TopoDS_Compound();builder.MakeCompound(compound)
        builder.Add(compound,ring);builder.Add(compound,box)
        src=OUT/"synthetic-ring-box.step";write_step(src,compound)
        before=src.read_bytes();sha=hashlib.sha256(before).hexdigest()
        glb=OUT/"synthetic-ring-box.glb";meta=convert(src,glb,CONFIG,sha)
        self.assertEqual(src.read_bytes(),before)
        self.assertEqual(meta["step"]["sha256"],sha)
        self.assertEqual(meta["checks"]["solids"],2)
        self.assertTrue(meta["checks"]["brep_valid"])
        self.assertTrue(meta["checks"]["bounds_within_tolerance"])
        self.assertFalse(meta["geometry_verified_for_oem"])
        self.assertFalse(meta["free_volume_calculated"])
        self.assertFalse(meta["production_approved"])
        bounds=check_glb(glb,meta)
        for actual,expected in zip(bounds,[91,30,62]):
            self.assertAlmostEqual(actual,expected,delta=.201)
        self.assertEqual(json.loads(glb.with_suffix(".cad.json").read_text(encoding="utf-8")),meta)
        self.assertGreater(meta["checks"]["mesh_triangles"],100)
        with self.assertRaises(ValueError):convert(src,glb,CONFIG,sha)
        self.assertEqual(src.read_bytes(),before)
        with self.assertRaises(ValueError):convert(src,OUT/"wrong-hash.glb",CONFIG,"0"*64)
        self.assertFalse((OUT/"wrong-hash.glb").exists())

    def test_02_inch_transfer_and_axis(self):
        src=OUT/"synthetic-inch.step"
        write_step(src,BRepPrimAPI_MakeBox(25.4,50.8,76.2).Shape(),"INCH")
        raw=src.read_bytes().decode("ascii")
        self.assertIn("CONVERSION_BASED_UNIT('INCH'",raw.upper())
        # Independently inspect actual topological vertex coordinates in
        # the source STEP. Do not repair the converter with a magic factor.
        points={int(m.group(1)):tuple(float(x) for x in m.group(2).split(","))
                for m in re.finditer(r"#(\d+)\s*=\s*CARTESIAN_POINT\('[^']*',\s*\(([^)]*)\)\s*\);",raw,re.I)}
        ids=[int(m.group(1)) for m in re.finditer(r"VERTEX_POINT\('[^']*',\s*#(\d+)\s*\);",raw,re.I)]
        self.assertGreaterEqual(len(ids),8)
        vertices=[points[i] for i in ids]
        extents=[max(v[i] for v in vertices)-min(v[i] for v in vertices) for i in range(3)]
        for actual,expected in zip(extents,[1,2,3]):
            self.assertAlmostEqual(actual,expected,delta=1e-8)
        print("Independent source vertex extents (inch): "+json.dumps(extents),flush=True)
        config=deepcopy(CONFIG);config["axes"]="y-up"
        glb=OUT/"synthetic-inch.glb";meta=convert(src,glb,config)
        for actual,expected in zip(check_glb(glb,meta),[25.4,50.8,76.2]):
            self.assertAlmostEqual(actual,expected,delta=.001)
        self.assertEqual(meta["converter"]["coordinate_transform"],"(x,y,z)/1000")
        self.assertEqual(meta["checks"]["transfer_target_unit"],"mm")

    def test_03_fail_closed(self):
        src=OUT/"broken.step";src.write_text("ISO-10303-21;\nHEADER;\nENDSEC;\nDATA;\nENDSEC;\nEND-ISO-10303-21;",encoding="ascii")
        bad=deepcopy(CONFIG);bad["local_rights"]=False
        with self.assertRaises(ValueError):convert(src,OUT/"no-rights.glb",bad)
        with self.assertRaises(ValueError):convert(src,OUT/"broken.glb",CONFIG)
        self.assertFalse((OUT/"broken.glb").exists())
        self.assertFalse((OUT/"broken.cad.json").exists())
        external=OUT/"external.step"
        external.write_text("ISO-10303-21;\nHEADER;\nENDSEC;\nREFERENCE;\nENDSEC;\nEND-ISO-10303-21;",encoding="ascii")
        with self.assertRaisesRegex(ValueError,"External STEP"):convert(external,OUT/"external.glb",CONFIG)

if __name__=="__main__":
    unittest.main(verbosity=2)
