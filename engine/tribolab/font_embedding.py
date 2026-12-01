"""Conservative TrueType document-subset embedding permission gate.

Read the OS/2 fsType field from the exact bytes passed to ReportLab.
OpenType OS/2: https://learn.microsoft.com/typography/opentype/spec/os2#fstype
Windows font FAQ: https://learn.microsoft.com/typography/fonts/font-faq
This is a technical restriction check, not legal clearance or a font license.
Only installable (0) or editable (8) embedding is accepted: the generated PDF
is not edit-locked, and ReportLab subsets outlines. Never modify fsType.
No network/font installation or distribution of standalone font files.
"""
from hashlib import sha256
from pathlib import Path
from struct import unpack_from

MAX_FONT_BYTES=32*1024*1024

def embedding_flags(data):
    """Read one bounded, standalone TrueType SFNT; reject ambiguous metadata."""
    if not isinstance(data,bytes) or not 12<=len(data)<=MAX_FONT_BYTES:
        raise ValueError('Некорректный размер TrueType')
    if data[:4]!=b'\x00\x01\x00\x00':
        raise ValueError('Требуется отдельный TrueType TTF (не TTC/CFF)')
    count=unpack_from('>H',data,4)[0]
    end=12+16*count
    if not 1<=count<=256 or end>len(data):raise ValueError('Некорректная таблица TrueType')
    tables={}
    for i in range(count):
        tag,_,offset,size=unpack_from('>4sIII',data,12+16*i)
        if tag in tables or offset<end or offset>len(data) or size>len(data)-offset:
            raise ValueError('Некорректная/дублированная таблица TrueType')
        tables[tag]=(offset,size)
    if b'OS/2' not in tables or b'glyf' not in tables or b'loca' not in tables:
        raise ValueError('Нет данных OS/2 или контуров TrueType')
    off,size=tables[b'OS/2']
    if size<10:raise ValueError('Нет поля OS/2.fsType')
    version=unpack_from('>H',data,off)[0]
    # Minimum OS/2 sizes specified by version; unknown versions fail closed.
    minimum={0:78,1:86,2:96,3:96,4:96,5:100}
    if version not in minimum or size<minimum[version]:
        raise ValueError('Неизвестная или неполная версия OS/2')
    flags=unpack_from('>H',data,off+8)[0]
    if flags not in (0x0000,0x0008):
        raise ValueError(f'Встраивание подмножества в редактируемый PDF не разрешено политикой: fsType=0x{flags:04X}')
    return flags,version

def load_font(path):
    path=Path(path)
    with path.open('rb') as f:data=f.read(MAX_FONT_BYTES+1)
    flags,version=embedding_flags(data)
    return data,dict(filename=path.name,sha256=sha256(data).hexdigest(),
                     fs_type=flags,os2_version=version,
                     embedding='installable' if flags==0 else 'editable',
                     subset_allowed=True,legal_approval=False)
