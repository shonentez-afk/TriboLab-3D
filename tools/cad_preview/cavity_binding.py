"""Optional calculator identity, copied into the report, never inferred."""
import math
from step_to_glb import require

KEYS = ("schema","node","bearing_id","bearing","bearing_maker","housing_id",
        "housing","housing_maker","housing_family","family","construction",
        "metal_cage","width_kind","d","D","B","shaft","adapter","seal",
        "seal_article","end_cover","cad_key","manual_brand")
SCHEMA = "tribolab-cavity-binding/1"


def check_binding(b, zones):
    if b is None:
        return None
    require(isinstance(b,dict) and set(b)==set(KEYS) and b["schema"]==SCHEMA,
            "Invalid calculator binding schema")
    for k in KEYS:
        if k not in ("d","D","B","shaft"):
            require(b[k] is None or isinstance(b[k],str) and len(b[k])<=300,
                    "Invalid calculator binding field: "+k)
    def positive(v):
        return type(v) in (int,float) and math.isfinite(v) and 0<v<=1000000
    require(all(positive(b[k]) for k in ("d","D","B")) and b["D"]>b["d"],
            "Invalid binding dimensions")
    require(b["construction"]=="open" and b["width_kind"]=="B" and
            b["metal_cage"] in ("unknown","yes","no") and
            isinstance(b["bearing"],str) and b["bearing"].strip() and
            b["family"] in ("ball","angular","self_aligning","cylindrical","spherical","needle") and
            isinstance(b["manual_brand"],str),
            "Only explicit named open bearing bindings with B supported")
    if b["node"]=="bare":
        require(b["housing_family"]=="bare" and set(zones)=={"bearing"} and
                all(b[k] is None for k in ("housing_id","housing","housing_maker","shaft","adapter","seal","seal_article","end_cover","cad_key")),
                "Bare bearing binding cannot include housing")
    else:
        require(b["node"]=="split" and b["housing_family"]=="split" and
                b["family"]=="spherical" and b["bearing_maker"]=="SKF" and b["housing_maker"]=="SKF" and
                all(isinstance(b[k],str) and b[k].strip() for k in ("bearing_id","housing_id","housing","seal_article","cad_key")) and
                positive(b["shaft"]) and b["shaft"]<=b["d"] and b["seal"]=="contact" and b["end_cover"]=="none",
                "Mounted calculator binding needs exact supported SNL/SE assembly")
    return b
