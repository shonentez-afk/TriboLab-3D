"""Synthetic SFNT metadata tests: never redistribute or modify real fonts."""
from struct import pack_into
import pytest
from tribolab.font_embedding import embedding_flags,load_font
from tribolab.export_pdf import checked_font_pair

def fixture(flags=0,version=4,size=96):
    # Minimal metadata fixture, not a renderable or redistributable font.
    data=bytearray(60+size+8)
    pack_into('>4sHHHH',data,0,b'\x00\x01\x00\x00',3,0,0,0)
    for i,(tag,off,n) in enumerate([(b'OS/2',60,size),(b'glyf',60+size,4),(b'loca',64+size,4)]):
        pack_into('>4sIII',data,12+16*i,tag,0,off,n)
    if size>=10:
        pack_into('>H',data,60,version)
        pack_into('>H',data,68,flags)
    return bytes(data)

@pytest.mark.parametrize('flags',[0,8])
def test_allowed_editable_and_installable(flags,tmp_path):
    p=tmp_path/'fixture.ttf';p.write_bytes(fixture(flags))
    data,meta=load_font(p)
    assert data==p.read_bytes() and embedding_flags(data)==(flags,4)
    assert meta['fs_type']==flags and meta['subset_allowed'] and not meta['legal_approval']

@pytest.mark.parametrize('flags',[1,2,4,6,12,16,0x100,0x108,0x200,0x208,0x400,0xFFFF])
def test_restricted_preview_no_subset_bitmap_or_ambiguous_rejected(flags):
    with pytest.raises(ValueError):embedding_flags(fixture(flags))

@pytest.mark.parametrize('kind',['short','unsupported','version','missing','duplicate','offset','truncated','no_outline'])
def test_bad_font_metadata_rejected(kind):
    data=bytearray(fixture())
    if kind=='short':data=data[:9]
    elif kind=='unsupported':data[:4]=b'ttcf'
    elif kind=='version':pack_into('>H',data,60,6)
    elif kind=='missing':data[12:16]=b'name'
    elif kind=='duplicate':data[28:32]=b'OS/2'
    elif kind=='offset':pack_into('>I',data,20,0)
    elif kind=='truncated':data=data[:-1]
    elif kind=='no_outline':data[28:32]=b'name'
    with pytest.raises(ValueError):embedding_flags(bytes(data))

def test_denied_pair_never_reaches_reportlab(tmp_path,monkeypatch):
    from tribolab import export_pdf
    bad=tmp_path/'restricted.ttf';bad.write_bytes(fixture(4))
    allowed=tmp_path/'allowed.ttf';allowed.write_bytes(fixture(8))
    def unexpected(*args,**kwargs):pytest.fail('Denied pair must not reach TTFont')
    monkeypatch.setattr(export_pdf,'TTFont',unexpected)
    with pytest.raises(ValueError,match='fsType'):
        checked_font_pair([(allowed,bad),(bad,allowed)])

def test_empty_candidate_list_fails_closed():
    with pytest.raises(ValueError,match='PDF не создан'):checked_font_pair([])
