"""Standard boundary dimensions; not a bearing revision, mounting, or OEM claim."""
from .bearing_sizes_data import SOURCE, TABLE

def bearing_sizes():
    return {
        "source": dict(SOURCE),
        "items": [
            dict(designation=name, family=family, bore_mm=d, outer_mm=D, width_mm=width,
                 width_kind={"tapered": "T", "thrust": "H"}.get(family, "B"),
                 cone_width_mm=cone, cup_width_mm=cup, source_url=source)
            for name, family, d, D, width, cone, cup, source in TABLE
        ],
    }
