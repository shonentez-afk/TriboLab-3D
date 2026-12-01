"""A/B educational fixture, not a physical 22220 assembly."""
import json
from tribolab.model import DoseRequest
from tribolab.protocol import snapshot

def v(value,unit):
    return {'quantity':{'value':value,'unit':unit},'evidence':{'origin':'assumed','reference':'BL1 synthetic training fixture'}}

def fixture(path='side'):
    return {'designation':'22220 training','family':'spherical','bore':v(100,'mm'),'outer':v(180,'mm'),
            'width':v(46,'mm'),'width_kind':'B','feed_path':path,'scenario':'training',
            'serviceable':True,'open_bearing':True,'path_confirmed':None,
            'fill':{'mass':v(60,'g'),'density':v(.9,'g/cm3'),'capacity':v(200,'cm3')}}

if __name__=='__main__':
    print(json.dumps({p:snapshot(DoseRequest.model_validate(fixture(p))) for p in ('side','ring')},ensure_ascii=False,indent=2))
