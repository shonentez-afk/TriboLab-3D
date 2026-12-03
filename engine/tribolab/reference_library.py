"""Read-only combined reference layer; existing nominal catalogue and backups unchanged."""
from copy import deepcopy
from .reference_library_data import DATA
from .oem_catalog import housing_references

def reference_library():
    result=deepcopy(DATA)
    for r in housing_references():
        qs=[]
        if r['fill']:
            for p in (20,40):
                qs.append(dict(value=r['fill'][f'housing_fraction_{p}'],unit='g',operation='initial',scope='assembly',housing_fill_percent=p))
        result['records'].append(dict(id='existing:'+r['manufacturer']+':'+r['designation'],kind='housing',
            manufacturer=r['manufacturer'],designation=r['designation'],family=r['family'],dimensions_mm=r['dimensions_mm'],
            source_url=r['source_url'],source_locator=r['source_locator'],source_level=r['review'],
            checked=r['checked'],quantities=qs,note=r['applicability']))
    result['counts']={level:sum(r['source_level']==level for r in result['records']) for level in sorted({r['source_level'] for r in result['records']})}
    return result
