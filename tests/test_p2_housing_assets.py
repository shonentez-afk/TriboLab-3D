"""Byte-for-byte verification of the original 01–04 GLB intake, never STEP."""
import hashlib
import json
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "apps" / "desktop" / "src"
PUBLIC = ROOT / "apps" / "desktop" / "public"


def test_original_mounted_glb_assets():
    mounted = json.loads((SRC / "mounted_cad_catalog.json").read_text(encoding="utf-8"))
    snl = json.loads((SRC / "snl_range_registry.json").read_text(encoding="utf-8"))
    entries = {
        "mounted-cad": [(x["name"], x["bytes"], x["sha256"]) for x in
                        [*(h["asset"] for h in mounted["housings"]), *mounted["inserts"].values()]],
        "snl-range": [(x["file"], x["bytes"], x["sha256"]) for rows in snl.values() for x in rows],
    }
    assert {k: len(v) for k, v in entries.items()} == {"mounted-cad": 134, "snl-range": 159}
    for directory, rows in entries.items():
        path = PUBLIC / directory
        assert len({name for name, _, _ in rows}) == len(rows)
        assert {p.name for p in path.iterdir()} == {name for name, _, _ in rows}
        for name, length, sha in rows:
            data = (path / name).read_bytes()
            assert len(data) == length and hashlib.sha256(data).hexdigest() == sha, name
            assert struct.unpack_from("<4sII", data) == (b"glTF", 2, length), name
            chunk_len, chunk_type = struct.unpack_from("<II", data, 12)
            assert chunk_type == 0x4E4F534A and 20 + chunk_len <= length, name
            doc = json.loads(data[20:20+chunk_len].decode("utf-8"))
            assert all("uri" not in b for b in doc.get("buffers", [])), name
            assert all("uri" not in i for i in doc.get("images", [])), name
    assert len(list((PUBLIC / "open-dgbb").rglob("*.glb"))) == 116
