from collections import Counter
import json
from tribolab.desktop import DesktopService
from tribolab.multicalc import Bearing
from tribolab.protocol import canonical, MAX_LINE

def test_std_catalog_is_offline_and_separate_from_user_revisions(tmp_path):
    svc=DesktopService(tmp_path)
    request=lambda method: svc.handle(json.dumps({"protocol":1,"request_id":"sizes","method":method}).encode())
    before=request("catalog.export")
    r=request("catalog.list")
    assert r["ok"] and len(canonical(r)) < MAX_LINE
    sizes=r["result"]["bearing_sizes"]
    assert sizes["source"]["license"]=="https://creativecommons.org/licenses/by/4.0/"
    assert sizes["source"]["version"]=="2026.10.0"
    assert len(sizes["items"])==656
    assert len({x["designation"].replace(" ","").casefold() for x in sizes["items"]})==656
    assert not any(x["designation"].startswith("UCP") for x in sizes["items"])
    assert Counter(x["family"] for x in sizes["items"])=={
        "ball":203,"cylindrical":110,"self_aligning":90,"tapered":85,
        "angular":64,"thrust":55,"spherical":49,
    }
    assert request("catalog.export")==before
    assert before["result"]["items"]==[]

def test_width_semantics_and_reference_examples(tmp_path):
    items=DesktopService(tmp_path).dispatch("catalog.list",{})["bearing_sizes"]["items"]
    index={x["designation"].replace(" ","").upper():x for x in items}
    for key,expected in {"6205":(25,52,15,"B"),"22220":(100,180,46,"B"),
                         "NU210":(50,90,20,"B"),"30205":(25,52,16.25,"T"),
                         "51205":(25,47,15,"H")}.items():
        r=index[key]
        assert tuple(r[k] for k in ("bore_mm","outer_mm","width_mm","width_kind"))==expected
    assert (index["30205"]["cone_width_mm"],index["30205"]["cup_width_mm"])==(15,13)
    for r in items:
        card={k:v for k,v in r.items() if k not in ("source_url","cone_width_mm","cup_width_mm")}
        b=Bearing.model_validate({**card,"reference":r["source_url"]})
        assert b.construction=="unknown" and b.side is None and b.ring is None and b.serviceable is None


def test_size_snapshot_with_saved_revision_remains_read_only(tmp_path):
    svc=DesktopService(tmp_path)
    initial=svc.dispatch("catalog.list",{})
    original=initial["bearing_sizes"]
    data=Bearing(designation="QA saved 30205",family="tapered",bore_mm=25,
                 outer_mm=52,width_mm=16.25,width_kind="T",reference="Synthetic user revision").model_dump(mode="json")
    saved=svc.dispatch("catalog.save",{"kind":"bearing","data":data})
    exported=svc.dispatch("catalog.export",{})
    assert len(exported["items"])==1
    reopened=DesktopService(tmp_path)
    after=reopened.dispatch("catalog.list",{})
    assert after["bearing_sizes"]==original
    assert after["revisions"][0]["id"]==saved["id"]
    assert reopened.dispatch("catalog.export",{})==exported
    assert len(canonical(after))<MAX_LINE
