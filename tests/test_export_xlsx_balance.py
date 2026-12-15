"""Whole-node export regression: calculated fields, not just input quantities."""
from base64 import b64decode
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
from xml.etree import ElementTree as ET
from zipfile import ZipFile
import pytest
from tribolab.assembly import ASSEMBLY_V5_REV
from tribolab.export_xlsx import report_xlsx
from tribolab.multicalc import MultiInput, make_report, verify_report
from test_engineering_dev6 import data, zone_data

NS={'s':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
ASSEMBLY_IDS=('Q-ASSEMBLY-FILL','Q-RENEW-ASSEMBLY','Q-HOUSING-SIDE','Q-HOUSING-RING','Q-SNL-LOW','Q-SNV-FILL','Q-SNCD-FILL')

def leaves(value,path='fill_balance'):
    if isinstance(value,dict):
        for k,v in value.items():yield from leaves(v,path+'.'+k)
    elif isinstance(value,list):
        for i,v in enumerate(value):yield from leaves(v,f'{path}[{i}]')
    else:yield path,value

def exported_rows(report):
    before=deepcopy(report);out=report_xlsx(report);raw=b64decode(out['content_base64'])
    assert out['report_sha256']==report['sha256']
    assert sha256(raw).hexdigest()==out['sha256']
    assert before==report==verify_report(report)
    with ZipFile(BytesIO(raw)) as z:
        assert z.testzip() is None
        assert len([n for n in z.namelist() if n.startswith('xl/worksheets/sheet') and n.endswith('.xml')])==5
        assert not any('externalLink' in n for n in z.namelist())
        tree=ET.fromstring(z.read('xl/worksheets/sheet5.xml'))
        assert tree.find('.//s:f',NS) is None
    rows={}
    for row in tree.findall('.//s:sheetData/s:row',NS)[1:]:
        cells={c.attrib['r'][0]:c for c in row.findall('s:c',NS)}
        key=cells['B'].find('s:is/s:t',NS).text
        if 'C' not in cells:value=None
        elif cells['C'].attrib.get('t')=='inlineStr':value=cells['C'].find('s:is/s:t',NS).text or ''
        else:value=float(cells['C'].find('s:v',NS).text)
        rows[key]=value
    return rows

def check_balance(report):
    balance=report['results'][0]['fill_balance']
    expected={k:('Да' if v else 'Нет') if type(v) is bool else v for k,v in leaves(balance)}
    actual={k:v for k,v in exported_rows(report).items() if k.startswith('fill_balance.')}
    assert actual==expected
    return balance,actual

@pytest.mark.parametrize('mid',ASSEMBLY_IDS)
def test_all_assembly_cards_export_balance(mid):
    report=make_report(MultiInput.model_validate(data(mid)))
    assert report['results'][0]['status']=='conditional'
    balance,actual=check_balance(report)
    if mid in ('Q-HOUSING-SIDE','Q-HOUSING-RING'):
        assert balance['status']=='partial_balance'
        assert actual['fill_balance.total_capacity_cm3'] is None
        assert actual['fill_balance.remaining_cm3'] is None

@pytest.mark.parametrize('mid,left,mass,filled,remaining',[
    ('Q-ASSEMBLY-FILL',35,540,600,620),
    ('Q-ASSEMBLY-FILL',40,558,620,600),
    ('Q-RENEW-ASSEMBLY',35,540,600,620),
])
def test_export_five_zone_numbers(mid,left,mass,filled,remaining):
    x=zone_data(mid);x['methods'][0]['params']['housing_left_fraction']=left
    report=make_report(MultiInput.model_validate(x))
    balance,rows=check_balance(report)
    assert balance['status']=='complete_balance'
    for k,v in dict(total_mass_g=mass,total_capacity_cm3=1220,total_filled_cm3=filled,remaining_cm3=remaining).items():
        assert rows['fill_balance.'+k]==v
    assert rows['fill_balance.zones[1].mass_g']==pytest.approx(.9*400*left/100)
    assert rows['fill_balance.zones[3].mass_g']==pytest.approx(10.8)
    assert rows['fill_balance.zones[4].mass_g']==pytest.approx(7.2)

def test_export_historical_and_reject_tampered_balance():
    old=make_report(MultiInput.model_validate(data('Q-ASSEMBLY-FILL')),ASSEMBLY_V5_REV)
    assert not any(k.startswith('fill_balance.') for k in exported_rows(old))
    report=make_report(MultiInput.model_validate(zone_data()))
    report['results'][0]['fill_balance']['zones'][0]['mass_g']+=1
    with pytest.raises(ValueError):report_xlsx(report)
