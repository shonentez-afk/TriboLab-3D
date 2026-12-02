"""Optional local STEP tessellation for reference viewing, NOT a lubrication solver.

Run only trusted local files in a separate Python 3.12 environment. The
subprocess timeout is not a security sandbox. No network, app RPC, SQLite,
CAD-kernel redistribution, source editing or automatic OEM approval.
"""
import argparse
import hashlib
import importlib.metadata
import json
import math
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile

VERSION = "7.8.1.1.post1"
MAX_BYTES = 16 * 1024 * 1024
MAX_VERTICES = MAX_TRIANGLES = 500_000
MAX_SOLIDS = 128
MAX_FACES = 20_000
LICENSES = ("CC0-1.0", "CC-BY-4.0", "local-only")
CLASSES = ("envelope", "reference", "unknown")
AXES = ("z-up", "y-up")


def require(ok, text):
    if not ok:
        raise ValueError(text)


def read_step(path):
    require(path.suffix.lower() in (".step", ".stp"), "Expected .step or .stp")
    require(path.is_file() and 0 < path.stat().st_size <= MAX_BYTES, "STEP must be a local file up to 16 MiB")
    with path.open("rb") as f:
        data = f.read(MAX_BYTES + 1)
    require(0 < len(data) <= MAX_BYTES, "STEP size out of bounds")
    text = data.strip()
    require(text.startswith(b"ISO-10303-21;") and text.endswith(b"END-ISO-10303-21;"), "Invalid STEP exchange signature")
    # Pilot accepts self-contained solids only. Reject external references.
    # This conservative lexical gate is not a parser/security sandbox.
    require(not re.search(rb"\b(?:EXTERNALLY_DEFINED_ITEM|EXTERNALLY_DEFINED_REPRESENTATION|EXTERNAL_SOURCE|DOCUMENT_FILE|DOCUMENT_REFERENCE|EXTERNAL_IDENTIFICATION_ASSIGNMENT|EXTERNALLY_DEFINED_PRODUCT_DEFINITION|REFERENCE)\s*\(", data, re.I)
            and not re.search(rb"(?im)^\s*REFERENCE\s*;", data), "External STEP reference not supported")
    return data


def file_info(name, data):
    return {"name": name, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def checked_config(config):
    for k in ("source", "author"):
        require(isinstance(config.get(k), str) and 0 < len(config[k].strip()) <= (1000 if k == "source" else 300), "Missing source/author")
    require(config.get("license") in LICENSES and config.get("accuracy") in CLASSES, "Source license and accuracy class required")
    require(config.get("axes") in AXES and config.get("local_rights") is True, "Explicit axis convention and local conversion permission required")
    d = config.get("deflection_mm")
    require(type(d) in (float, int) and math.isfinite(d) and .01 <= d <= 1, "Deflection must be 0.01..1 mm")
    return config


def axis_map(point, axes):
    x, y, z = point
    # Proper right-handed rotation, no mirroring: STEP Z-up -> glTF Y-up.
    return (x, z, -y) if axes == "z-up" else (x, y, z)


def limits(points):
    lo = [math.inf] * 3
    hi = [-math.inf] * 3
    for p in points:
        for i, v in enumerate(p):
            require(math.isfinite(v) and abs(v) <= 1_000_000, "Coordinate outside reference viewer limits (mm)")
            lo[i] = min(lo[i], v)
            hi[i] = max(hi[i], v)
    require(all(math.isfinite(x) for x in lo + hi) and max(b-a for a,b in zip(lo,hi)) > 1e-6, "Empty/degenerate geometry")
    return lo, hi


def size(bounds):
    return [hi-lo for lo,hi in zip(*bounds)]


def tessellate(path, config):
    # Imports occur only in the isolated worker, never in the app.
    require(importlib.metadata.version("cadquery-ocp-novtk") == VERSION, "Unexpected optional OCCT binding version")
    from OCP.STEPControl import STEPControl_Reader
    from OCP.IFSelect import IFSelect_RetDone
    from OCP.BRepCheck import BRepCheck_Analyzer
    from OCP.BRepMesh import BRepMesh_IncrementalMesh
    from OCP.BRepBndLib import BRepBndLib
    from OCP.Bnd import Bnd_Box
    from OCP.BRep import BRep_Tool
    from OCP.TopAbs import TopAbs_SOLID, TopAbs_FACE, TopAbs_REVERSED
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopoDS import TopoDS
    from OCP.TopLoc import TopLoc_Location

    reader = STEPControl_Reader()
    require(reader.ReadFile(str(path)) == IFSelect_RetDone, "OCCT failed to read STEP")
    # The OCCT transfer target is millimetres, regardless of source units.
    reader.SetSystemLengthUnit(1.0)
    require(abs(reader.SystemLengthUnit()-1.0) < 1e-12, "Cannot establish OCCT millimetre target")
    roots = reader.NbRootsForTransfer()
    require(0 < roots <= MAX_SOLIDS, "Unsupported root count")
    require(reader.TransferRoots() == roots, "Not all STEP roots transferred")
    shape = reader.OneShape()
    require(not shape.IsNull() and BRepCheck_Analyzer(shape).IsValid(), "Null or invalid transferred B-rep")
    solids = []
    exp = TopExp_Explorer(shape, TopAbs_SOLID)
    while exp.More():
        solids.append(exp.Current())
        require(len(solids) <= MAX_SOLIDS, "Too many solids")
        exp.Next()
    require(solids, "Pilot requires closed B-rep solids, not only surfaces/curves")
    total_faces = 0
    exp = TopExp_Explorer(shape, TopAbs_FACE)
    while exp.More():
        total_faces += 1
        require(total_faces <= MAX_FACES, "Too many faces")
        exp.Next()
    require(total_faces > 0, "No faces")
    box = Bnd_Box()
    BRepBndLib.AddOptimal_s(shape, box, False, False)
    require(not box.IsVoid() and not box.IsOpen(), "Invalid B-rep bounds")
    x0,y0,z0,x1,y1,z1 = box.Get()
    original_bounds = limits((x,y,z) for x in (x0,x1) for y in (y0,y1) for z in (z0,z1))
    axes = config["axes"]
    expected = limits(axis_map((x,y,z),axes) for x in (x0,x1) for y in (y0,y1) for z in (z0,z1))
    mesh = BRepMesh_IncrementalMesh(shape, config["deflection_mm"], False, .3, False)
    require(mesh.IsDone(), "OCCT meshing failed")
    parts = []
    nv = nt = faces = 0
    for solid in solids:
        pts, idx = [], []
        exp = TopExp_Explorer(solid, TopAbs_FACE)
        while exp.More():
            faces += 1
            require(faces <= MAX_FACES, "Too many faces")
            face = TopoDS.Face_s(exp.Current())
            loc = TopLoc_Location()
            tri = BRep_Tool.Triangulation_s(face, loc)
            require(tri is not None and tri.NbNodes() > 0 and tri.NbTriangles() > 0, "Missing face triangulation")
            nv += tri.NbNodes()
            nt += tri.NbTriangles()
            require(nv <= MAX_VERTICES and nt <= MAX_TRIANGLES, "Triangle budget exceeded; use coarser deflection")
            tr = loc.Transformation()
            start = len(pts)
            for i in range(1,tri.NbNodes()+1):
                p = tri.Node(i).Transformed(tr)
                mapped = axis_map((p.X(),p.Y(),p.Z()), axes)
                require(all(math.isfinite(v) and abs(v) <= 1_000_000 for v in mapped), "Nonfinite or excessive coordinates")
                pts.append(mapped)
            reverse = (face.Orientation() == TopAbs_REVERSED) != bool(tr.IsNegative())
            for i in range(1,tri.NbTriangles()+1):
                a,b,c = tri.Triangle(i).Get()
                require(1 <= min(a,b,c) and max(a,b,c) <= tri.NbNodes(), "Invalid face index")
                if reverse:
                    b,c = c,b
                idx.extend((start+a-1,start+b-1,start+c-1))
            exp.Next()
        require(pts and idx, "Empty solid mesh")
        # Only vertices actually used by triangles contribute to the GLB and bounds.
        used = sorted(set(idx))
        remap = {old:i for i,old in enumerate(used)}
        parts.append(([pts[i] for i in used], [remap[i] for i in idx]))
    require(faces == total_faces, "Non-solid face geometry or incomplete mesh; not silently omitted")
    actual = limits(p for pts,_ in parts for p in pts)
    tolerance = 2*config["deflection_mm"]+.001
    require(all(abs(a-b)<=tolerance for side_a,side_b in zip(actual,expected) for a,b in zip(side_a,side_b)),
            "Mesh vs B-rep bounding box mismatch")
    return parts, {"roots": roots, "solids": len(solids), "faces": faces,
                   "brep_bounds_mm": original_bounds, "expected_glb_bounds_mm": expected,
                   "mesh_bounds_mm": actual, "bounds_tolerance_mm": tolerance,
                   "brep_valid": True, "transfer_target_unit": "mm"}


def encode_glb(parts):
    binary = bytearray()
    views, accessors, nodes, meshes = [], [], [], []
    actual_points = []
    def add_buffer(raw, target):
        off = len(binary)
        binary.extend(raw)
        binary.extend(b"\0"*((-len(binary)) % 4))
        views.append({"buffer":0, "byteOffset":off, "byteLength":len(raw), "target":target})
        return len(views)-1
    for i,(pts,idx) in enumerate(parts):
        # Float32 metre coordinates as required by glTF. Bounds calculated
        # from the actual packed bytes, not pre-rounding CAD coordinates.
        pos = struct.pack("<"+"f"*(len(pts)*3),*(v/1000 for p in pts for v in p))
        packed = list(struct.iter_unpack("<fff", pos))
        actual_points.extend(tuple(v*1000 for v in p) for p in packed)
        lo,hi = limits(p for p in packed)  # metre values, glTF accessor bounds
        accessors.append({"bufferView":add_buffer(pos,34962),"componentType":5126,"count":len(pts),"type":"VEC3","min":lo,"max":hi})
        pos_id = len(accessors)-1
        raw_index = struct.pack("<"+"I"*len(idx),*idx)
        accessors.append({"bufferView":add_buffer(raw_index,34963),"componentType":5125,"count":len(idx),"type":"SCALAR"})
        mesh_id = len(meshes)
        meshes.append({"name":f"Solid {i+1}","primitives":[{"attributes":{"POSITION":pos_id},"indices":len(accessors)-1,"mode":4}]})
        nodes.append({"mesh":mesh_id,"name":f"Solid {i+1}"})
    doc = {"asset":{"version":"2.0","generator":"TriboLab optional STEP preview"},
           "scene":0,"scenes":[{"nodes":list(range(len(nodes)))}],"nodes":nodes,"meshes":meshes,
           "buffers":[{"byteLength":len(binary)}],"bufferViews":views,"accessors":accessors}
    j = json.dumps(doc,separators=(",",":"),allow_nan=False).encode("utf-8")
    j += b" "*((-len(j))%4)
    require(len(j)<=512*1024,"GLB JSON budget exceeded")
    length = 28+len(j)+len(binary)
    require(length<=MAX_BYTES,"GLB exceeds 16 MiB")
    raw = struct.pack("<III",0x46546c67,2,length)+struct.pack("<II",len(j),0x4e4f534a)+j+struct.pack("<II",len(binary),0x004e4942)+binary
    return raw, limits(actual_points), sum(len(p) for p,_ in parts), sum(len(i)//3 for _,i in parts)


def worker(folder):
    config = checked_config(json.loads((folder/"request.json").read_text(encoding="utf-8")))
    data = read_step(folder/"source.step")
    require(hashlib.sha256(data).hexdigest()==config["step"]["sha256"], "Source snapshot hash mismatch")
    parts,info = tessellate(folder/"source.step",config)
    raw,bounds,nv,nt = encode_glb(parts)
    require(all(abs(a-b)<=info["bounds_tolerance_mm"] for side_a,side_b in zip(bounds,info["expected_glb_bounds_mm"]) for a,b in zip(side_a,side_b)),
            "Packed GLB vs B-rep bounds mismatch")
    metadata = {"schema":"tribolab-step-preview/1","source":config["source"],"author":config["author"],
                "license":config["license"],"accuracy":config["accuracy"],"local_rights_declared":True,
                "step":config["step"],"glb":file_info(config["output_name"],raw),
                "converter":{"package":"cadquery-ocp-novtk","version":VERSION,"deflection_mm":config["deflection_mm"],
                             "angular_deflection_rad":.3,"source_up_axis_declared":config["axes"],
                             "coordinate_transform":"(x,z,-y)/1000" if config["axes"]=="z-up" else "(x,y,z)/1000",
                             "glb_units":"metres","glb_axes":"Y-up"},
                "checks":{**info,"mesh_bounds_mm":bounds,"mesh_size_mm":size(bounds),"mesh_vertices":nv,"mesh_triangles":nt,
                          "bounds_within_tolerance":True},
                "geometry_verified_for_oem":False,"free_volume_calculated":False,"production_approved":False}
    (folder/"preview.glb").write_bytes(raw)
    (folder/"metadata.json").write_text(json.dumps(metadata,ensure_ascii=False,allow_nan=False,indent=2)+"\n",encoding="utf-8")


def convert(source, output, config, expected_sha=None):
    """External worker and bounded local output; never overwrite existing files."""
    source, output = Path(source), Path(output)
    config = checked_config(dict(config))
    require(output.suffix.lower()==".glb" and output.parent.is_dir(),"Choose an existing destination directory and a .glb name")
    metadata_path = output.with_suffix(".cad.json")
    require(not output.exists() and not metadata_path.exists() and not output.is_symlink() and not metadata_path.is_symlink(),
            "Output already exists; choose a different name")
    data = read_step(source)
    evidence = file_info(source.name,data)
    require(not expected_sha or (re.fullmatch(r"[a-fA-F0-9]{64}",expected_sha) and evidence["sha256"]==expected_sha.lower()),"Source SHA-256 mismatch")
    config.update(step=evidence,output_name=output.name)
    with tempfile.TemporaryDirectory(prefix="tribolab-step-preview-") as name:
        folder=Path(name)
        (folder/"source.step").write_bytes(data)
        (folder/"request.json").write_text(json.dumps(config,ensure_ascii=False,allow_nan=False),encoding="utf-8")
        proc=subprocess.run([sys.executable,str(Path(__file__).resolve()),"--worker",str(folder)],
                            cwd=folder,timeout=120,check=False)
        require(proc.returncode==0,"STEP conversion worker failed")
        raw=(folder/"preview.glb").read_bytes()
        meta=json.loads((folder/"metadata.json").read_text(encoding="utf-8"))
        require(meta["step"]==evidence and meta["glb"]==file_info(output.name,raw) and len(raw)<=MAX_BYTES,"Worker output hash/size mismatch")
        # Exclusive writes: never truncate an existing or user-supplied source.
        created=[]
        try:
            with output.open("xb") as f:
                created.append(output)
                f.write(raw)
            with metadata_path.open("x",encoding="utf-8",newline="\n") as f:
                created.append(metadata_path)
                json.dump(meta,f,ensure_ascii=False,allow_nan=False,indent=2)
                f.write("\n")
        except Exception:
            for p in reversed(created):
                p.unlink(missing_ok=True)
            raise
    return meta


def main():
    if len(sys.argv)==3 and sys.argv[1]=="--worker":
        worker(Path(sys.argv[2]))
        return
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("source_step",type=Path)
    p.add_argument("output_glb",type=Path)
    p.add_argument("--source",required=True)
    p.add_argument("--author",required=True)
    p.add_argument("--license",choices=LICENSES,required=True)
    p.add_argument("--accuracy",choices=CLASSES,required=True)
    p.add_argument("--axes",choices=AXES,required=True,help="Declared source up-axis; never infer shaft axis")
    p.add_argument("--deflection-mm",type=float,default=.1)
    p.add_argument("--expected-sha256")
    p.add_argument("--confirm-local-rights",action="store_true",help="Permission to make a local derived preview")
    a=p.parse_args()
    meta=convert(a.source_step,a.output_glb,dict(source=a.source,author=a.author,license=a.license,accuracy=a.accuracy,
        axes=a.axes,deflection_mm=a.deflection_mm,local_rights=a.confirm_local_rights),a.expected_sha256)
    print(json.dumps(meta,ensure_ascii=True,indent=2))

if __name__=="__main__":
    try:main()
    except Exception as e:
        print("STEP preview failed: "+str(e),file=sys.stderr)
        sys.exit(1)
