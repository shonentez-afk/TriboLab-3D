"""JSON-lines stdio contract. No filesystem/network access or eval from requests."""
import hashlib
import json
import sys
from typing import Any, Literal
from pydantic import Field, ValidationError
from . import VERSION, PROTOCOL
from .units import StrictModel
from .model import DoseRequest, DoseResult
from .calculate import calculate

MAX_LINE = 1024*1024

class Request(StrictModel):
    protocol: Literal[1]
    request_id: str = Field(min_length=1,max_length=128)
    method: Literal['hello','calculate','snapshot.make','snapshot.verify']
    params: dict[str,Any] = Field(default_factory=dict)

class Snapshot(StrictModel):
    schema_version: Literal[1] = 1
    engine_version: str = VERSION
    input: DoseRequest
    result: DoseResult
    sha256: str = Field(pattern=r'^[0-9a-f]{64}$')

def canonical(data: Any) -> bytes:
    return json.dumps(data,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode('utf-8')

def snapshot(req: DoseRequest) -> dict:
    payload = {'schema_version':1,'engine_version':VERSION,'input':req.model_dump(mode='json'),
               'result':calculate(req).model_dump(mode='json')}
    return {**payload,'sha256':hashlib.sha256(canonical(payload)).hexdigest()}

def verify(data: dict) -> dict:
    # Validate through JSON to allow arrays for immutable Python tuples.
    snap = Snapshot.model_validate_json(canonical(data))
    payload = snap.model_dump(mode='json',exclude={'sha256'})
    digest = hashlib.sha256(canonical(payload)).hexdigest()
    if snap.sha256 != digest:
        return {'valid':False,'reason':'hash_mismatch'}
    if snap.engine_version != VERSION:
        return {'valid':False,'reason':'engine_version_mismatch'}
    return {'valid':snapshot(snap.input)==snap.model_dump(mode='json'),'reason':'recomputed'}

def parse(line: bytes) -> dict:
    def pairs(xs):
        d={}
        for k,v in xs:
            if k in d: raise ValueError('duplicate key')
            d[k]=v
        return d
    def invalid(_): raise ValueError('nonfinite JSON')
    return json.loads(line.decode('utf-8'),object_pairs_hook=pairs,parse_constant=invalid)

def handle(line: bytes) -> dict:
    rid=None
    try:
        if len(line)>MAX_LINE: raise ValueError('request too large')
        obj=parse(line)
        canonical(obj)  # Reject non-finite numbers and lone Unicode surrogates.
        if isinstance(obj,dict) and isinstance(obj.get('request_id'),str): rid=obj['request_id'][:128]
        if not isinstance(obj,dict) or type(obj.get('protocol')) is not int or obj.get('protocol') != PROTOCOL:
            return error(rid,'unsupported_protocol','Expected protocol 1')
        req=Request.model_validate(obj)
        if req.method=='hello':
            if req.params: raise ValueError('hello accepts no parameters')
            result={'protocol':PROTOCOL,'engine_version':VERSION,'capabilities':['Q-SKF-SIDE','Q-SKF-RING','snapshot-v1'],'release_status':'prototype'}
        elif req.method=='snapshot.verify': result=verify(req.params)
        else:
            dose=DoseRequest.model_validate(req.params)
            result=calculate(dose).model_dump(mode='json') if req.method=='calculate' else snapshot(dose)
        return {'protocol':PROTOCOL,'request_id':req.request_id,'ok':True,'result':result}
    except (ValueError,TypeError,OverflowError,UnicodeError,ValidationError,RecursionError) as exc:
        return error(rid,'invalid_request',str(exc)[:1000])
    except Exception:
        return error(rid,'internal_error','Calculation failed; no result produced')

def error(rid,code,message):
    return {'protocol':PROTOCOL,'request_id':rid,'ok':False,'error':{'code':code,'message':message}}

def main():
    source=sys.stdin.buffer
    while True:
        line=source.readline(MAX_LINE+1)
        if not line: break
        if len(line)>MAX_LINE:
            while line and not line.endswith(b'\n'): line=source.readline(MAX_LINE+1)
            result=error(None,'invalid_request','request too large')
        else: result=handle(line)
        sys.stdout.buffer.write(canonical(result)+b'\n')
        sys.stdout.buffer.flush()

if __name__=='__main__': main()
