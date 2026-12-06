"""Isolated local STEP cavity measurement pilot, not an OEM approval.

Use trusted local STEP data only. The caller must supply closed pre-subtraction
fluid-zone envelopes and all displaced solids in the same assembly coordinates.
No inference from outside dimensions, GLB meshes, or bearing designations.
"""
import argparse
import hashlib
import importlib.metadata
import json
import math
from pathlib import Path
import re
import subprocess
import sys
import tempfile

from step_to_glb import VERSION, MAX_BYTES, MAX_SOLIDS, MAX_FACES, LICENSES, read_step, file_info, require
from cavity_binding import check_binding

SCHEMA = "tribolab-cavity-input/1"
OUTPUT_SCHEMA = "tribolab-cavity-report/1"
ROLES = ("bearing", "housing")
MAX_MANIFEST = 64 * 1024
MAX_REPORT = 256 * 1024
MAX_TOTAL_BYTES = 3 * MAX_BYTES


def read_json(path, limit):
    require(path.is_file() and not path.is_symlink() and 0 < path.stat().st_size <= limit,
            "Missing or excessive local JSON file")
    data = path.read_bytes()
    require(len(data) <= limit, "JSON byte limit exceeded")
    def unique(pairs):
        obj = {}
        for k, v in pairs:
            require(k not in obj, "Duplicate JSON key: " + k)
            obj[k] = v
        return obj
    obj = json.loads(data, object_pairs_hook=unique)
    require(isinstance(obj, dict), "Expected JSON object")
    return obj


def check_request(req):
    require(req.get("schema") == SCHEMA, "Unsupported cavity manifest schema")
    require(req.get("license") in LICENSES, "Source license required")
    for key, limit in (("context", 500), ("source", 1000), ("author", 300)):
        val = req.get(key)
        require(isinstance(val, str) and 0 < len(val.strip()) <= limit, "Missing " + key)
    for key in ("local_rights", "boundaries_confirmed", "components_confirmed", "common_coordinates_confirmed"):
        require(req.get(key) is True, "Explicit declaration required: " + key)
    zones = req.get("zones")
    require(isinstance(zones, dict) and zones and set(zones) <= set(ROLES),
            "Choose bearing and/or housing envelope")
    check_binding(req.get("calculator_binding"), zones)
    entries = {"occupants": req.get("occupants"), **zones}
    names = set()
    for role, entry in entries.items():
        require(isinstance(entry, dict) and set(entry) == {"file", "sha256"}, "Missing STEP evidence: " + role)
        name, digest = entry["file"], entry["sha256"]
        require(isinstance(name, str) and 0 < len(name) <= 180 and not re.search(r'[\\/:<>"|?*\x00-\x1f]', name)
                and Path(name).name == name and Path(name).suffix.lower() in (".step", ".stp"),
                "Only a STEP filename beside the manifest is allowed")
        require(name.casefold() not in names, "Duplicate source filename")
        names.add(name.casefold())
        require(isinstance(digest, str) and re.fullmatch(r"[a-fA-F0-9]{64}", digest),
                "Expected SHA-256 required: " + role)
    return entries


def count_shapes(shape, kind, limit):
    from OCP.TopExp import TopExp_Explorer
    n = 0
    exp = TopExp_Explorer(shape, kind)
    while exp.More():
        n += 1
        require(n <= limit, "B-rep topology budget exceeded")
        exp.Next()
    return n


def solids_of(shape, strict=True):
    from OCP.TopAbs import TopAbs_SOLID, TopAbs_FACE, TopAbs_SHELL
    from OCP.TopExp import TopExp_Explorer
    from OCP.BRep import BRep_Tool
    from OCP.BRepCheck import BRepCheck_Analyzer
    if shape.IsNull():
        require(not strict, "Null B-rep")
        return []
    require(BRepCheck_Analyzer(shape).IsValid(), "Invalid B-rep")
    exp = TopExp_Explorer(shape, TopAbs_SOLID)
    solids = []
    faces = 0
    while exp.More():
        solid = exp.Current()
        require(BRepCheck_Analyzer(solid).IsValid(), "Invalid solid")
        shells = TopExp_Explorer(solid, TopAbs_SHELL)
        n = 0
        while shells.More():
            require(BRep_Tool.IsClosed_s(shells.Current()), "Open shell in solid")
            n += 1
            require(n <= MAX_FACES, "Shell budget exceeded")
            shells.Next()
        require(n > 0, "Solid has no shells")
        faces += count_shapes(solid, TopAbs_FACE, MAX_FACES)
        require(faces <= MAX_FACES, "Face budget exceeded")
        solids.append(solid)
        require(len(solids) <= MAX_SOLIDS, "Solid budget exceeded")
        exp.Next()
    if strict:
        require(solids and faces > 0, "Expected closed solids, not surfaces")
        require(faces == count_shapes(shape, TopAbs_FACE, MAX_FACES),
                "Non-solid face geometry is not silently discarded")
    return solids


def exact_volume(solid):
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    props = GProp_GProps()
    # OnlyClosed=True, SkipShared=False, UseTriangulation=False.
    BRepGProp.VolumeProperties_s(solid, props, True, False, False)
    value = props.Mass()
    require(math.isfinite(value) and value > 0, "Non-positive or inverted solid volume")
    return value


def volume(shape, strict=False):
    return math.fsum(exact_volume(s) for s in solids_of(shape, strict))


def read_brep(path):
    from OCP.STEPControl import STEPControl_Reader
    from OCP.IFSelect import IFSelect_RetDone
    from OCP.BRepBndLib import BRepBndLib
    from OCP.Bnd import Bnd_Box
    reader = STEPControl_Reader()
    require(reader.ReadFile(str(path)) == IFSelect_RetDone, "OCCT could not read STEP")
    reader.SetSystemLengthUnit(1.0)
    require(abs(reader.SystemLengthUnit()-1.0) < 1e-12, "Millimetre target not established")
    roots = reader.NbRootsForTransfer()
    require(0 < roots <= MAX_SOLIDS and reader.TransferRoots() == roots, "Incomplete STEP transfer")
    shape = reader.OneShape()
    solids = solids_of(shape)
    box = Bnd_Box()
    BRepBndLib.AddOptimal_s(shape, box, False, False)
    require(not box.IsVoid() and not box.IsOpen(), "Invalid geometry bounds")
    bounds = list(box.Get())
    require(all(math.isfinite(v) and abs(v) <= 1_000_000 for v in bounds), "Coordinate limits exceeded")
    require(all(bounds[i+3] > bounds[i] for i in range(3)), "Degenerate solid bounds")
    return solids, bounds, roots


def boolean(kind, a, b):
    # In the pinned OCP 7.8.1.1.post1 Python bindings the high-level
    # BRepAlgoAPI_* objects do not expose HasErrors/HasWarnings. Use the
    # public BOPAlgo_BOP interface of the same OCCT kernel, not an unchecked
    # wrapper. An unsupported binding or any kernel alert still fails closed.
    from OCP.BOPAlgo import BOPAlgo_BOP, BOPAlgo_COMMON, BOPAlgo_CUT
    require(kind in ("common", "cut"), "Unsupported Boolean operation")
    op = BOPAlgo_BOP()
    required = ("AddArgument", "AddTool", "SetOperation", "SetNonDestructive",
                "SetRunParallel", "Perform", "HasErrors", "HasWarnings", "Shape")
    require(all(callable(getattr(op, name, None)) for name in required),
            "Pinned BOPAlgo_BOP binding lacks required operation or diagnostics")
    op.SetOperation(BOPAlgo_COMMON if kind == "common" else BOPAlgo_CUT)
    op.AddArgument(a)
    op.AddTool(b)
    op.SetNonDestructive(True)
    op.SetRunParallel(False)
    op.Perform()
    require(not op.HasErrors() and not op.HasWarnings(),
            "Ambiguous or failed B-rep " + kind)
    shape = op.Shape()
    require(not shape.IsNull(), "Null Boolean result")
    return shape


def zone_result(envelope, occupants):
    gross = exact_volume(envelope)
    tol = max(0.001, gross * 1e-7)  # mm3, numerical consistency only
    remaining_shape, remaining = envelope, gross
    removed = []
    max_residual = 0.0
    for solid in occupants:
        if remaining == 0:
            removed.append(0.0)
            continue
        overlap = volume(boolean("common", remaining_shape, solid))
        require(overlap <= remaining + tol, "Intersection exceeds remaining volume")
        if overlap == 0:
            removed.append(0.0)
            continue
        cut = boolean("cut", remaining_shape, solid)
        new_remaining = volume(cut)
        residual = abs(remaining - overlap - new_remaining)
        require(residual <= tol and new_remaining <= remaining + tol, "Boolean volume balance failed")
        if new_remaining > 0:
            volume(cut, strict=True)
        max_residual = max(max_residual, residual)
        removed.append(overlap)
        remaining_shape, remaining = cut, new_remaining
    occupied = math.fsum(removed)
    require(occupied > tol, "No confirmed occupied volume in envelope")
    require(abs(gross - occupied - remaining) <= tol, "Final zone volume balance failed")
    # Independent final check: no residual free-space intersection with any
    # solid. Tolerance is numerical consistency, NOT CAD dimensional accuracy.
    residual_occupied = 0.0
    if remaining > 0:
        for solid in occupants:
            residual_occupied = max(residual_occupied, volume(boolean("common", remaining_shape, solid)))
    require(residual_occupied <= tol, "Remaining cavity still overlaps occupied geometry")
    return dict(envelope_mm3=gross, occupied_mm3=occupied, free_mm3=remaining,
                free_cm3=remaining/1000, occupied_increment_mm3=removed,
                balance_tolerance_mm3=tol, max_step_balance_error_mm3=max_residual,
                final_balance_error_mm3=abs(gross-occupied-remaining),
                max_residual_intersection_mm3=residual_occupied)


def worker(folder):
    require(importlib.metadata.version("cadquery-ocp-novtk") == VERSION, "Unexpected isolated CAD kernel version")
    req = read_json(folder/"request.json", MAX_MANIFEST)
    entries = check_request(req)
    sources, envelopes = {}, {}
    occupants = None
    for role, entry in entries.items():
        path = folder/(role+".step")
        data = read_step(path)
        evidence = file_info(entry["file"], data)
        require(evidence["sha256"] == entry["sha256"].lower(), "Snapshot SHA mismatch")
        solids, bounds, roots = read_brep(path)
        sources[role] = dict(**evidence, solids=len(solids), bounds_mm=bounds, roots=roots)
        if role == "occupants":
            occupants = solids
        else:
            require(len(solids) == 1, "Each zone envelope must be one closed solid")
            envelopes[role] = solids[0]
    overlap, overlap_tol = 0.0, 0.0
    if len(envelopes) == 2:
        a, b = envelopes["bearing"], envelopes["housing"]
        overlap = volume(boolean("common", a, b))
        overlap_tol = max(0.00001, min(exact_volume(a), exact_volume(b))*1e-9)
        require(overlap <= overlap_tol, "Bearing and housing envelopes overlap")
    zones = {role: zone_result(envelopes[role], occupants) for role in ROLES if role in envelopes}
    report = dict(schema=OUTPUT_SCHEMA, context=req["context"], source=req["source"], author=req["author"],
                  license=req["license"], local_rights_declared=True, common_coordinates_declared=True,
                  boundaries_declared=True, components_declared=True, input_files=sources, zones=zones,
                  total_free_cm3=math.fsum(z["free_cm3"] for z in zones.values()),
                  zone_overlap_mm3=overlap, zone_overlap_tolerance_mm3=overlap_tol,
                  algorithm="closed B-rep envelopes minus sequential occupied solid union",
                  kernel=dict(package="cadquery-ocp-novtk",version=VERSION,transfer_unit="mm",triangulation=False,
                              boolean_api="BOPAlgo_BOP",warnings_rejected=True),
                  geometry_verified_for_oem=False, production_approved=False, auto_apply_allowed=False,
                  physical_confirmation_required=True)
    if req.get("calculator_binding") is not None:
        report["calculator_binding"] = req["calculator_binding"]
    (folder/"report.json").write_text(json.dumps(report,ensure_ascii=False,allow_nan=False,indent=2)+"\n",encoding="utf-8")


def calculate(manifest, output):
    """Snapshot checked local input, run in a separate worker, exclusive report."""
    manifest, output = Path(manifest), Path(output)
    req = read_json(manifest, MAX_MANIFEST)
    entries = check_request(req)
    require(output.suffix.lower() == ".json" and output.parent.is_dir()
            and not output.exists() and not output.is_symlink(), "Choose a new .json output in an existing directory")
    total = 0
    with tempfile.TemporaryDirectory(prefix="tribolab-step-cavity-") as temp:
        folder = Path(temp)
        for role, entry in entries.items():
            src = manifest.parent/entry["file"]
            require(not src.is_symlink(), "Symbolic links are not allowed")
            data = read_step(src)
            total += len(data)
            require(total <= MAX_TOTAL_BYTES, "Combined input byte limit exceeded")
            require(hashlib.sha256(data).hexdigest() == entry["sha256"].lower(), "Source SHA-256 mismatch: "+role)
            (folder/(role+".step")).write_bytes(data)
        (folder/"request.json").write_text(json.dumps(req,ensure_ascii=False,allow_nan=False),encoding="utf-8")
        proc = subprocess.run([sys.executable,str(Path(__file__).resolve()),"--worker",str(folder)],
                              cwd=folder,timeout=120,check=False,
                              stdout=subprocess.PIPE,stderr=subprocess.PIPE,encoding="utf-8",errors="replace")
        if proc.stdout:
            print(proc.stdout,end="",flush=True)
        if proc.stderr:
            print(proc.stderr,end="",file=sys.stderr,flush=True)
        # Keep the actual failure reason available for diagnostics and
        # rejection tests; an arbitrary Python exception is not a PASS.
        require(proc.returncode == 0, "STEP cavity worker rejected the input: " + proc.stderr.strip()[-1500:])
        report = read_json(folder/"report.json", MAX_REPORT)
        require(report.get("schema") == OUTPUT_SCHEMA and report.get("context") == req["context"]
                and report.get("production_approved") is False and report.get("auto_apply_allowed") is False,
                "Invalid worker report")
        for role, entry in entries.items():
            require(report["input_files"][role]["sha256"] == entry["sha256"].lower(), "Report source SHA mismatch")
        require(set(report["zones"]) == set(req["zones"]), "Report zone mismatch")
        require(report.get("calculator_binding") == req.get("calculator_binding"), "Report calculator binding mismatch")
        created = False
        try:
            with output.open("x", encoding="utf-8", newline="\n") as f:
                created = True
                json.dump(report,f,ensure_ascii=False,allow_nan=False,indent=2)
                f.write("\n")
        except Exception:
            if created:
                output.unlink(missing_ok=True)
            raise
    return report


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "--worker":
        worker(Path(sys.argv[2]))
        return
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest",type=Path)
    parser.add_argument("report",type=Path)
    args = parser.parse_args()
    print(json.dumps(calculate(args.manifest,args.report),ensure_ascii=True,indent=2))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print("STEP cavity failed: "+str(exc),file=sys.stderr)
        sys.exit(1)
