import json
from .protocol import Request, Snapshot
from .model import DoseRequest, DoseResult

def main():
    print(json.dumps({cls.__name__:cls.model_json_schema() for cls in (Request,DoseRequest,DoseResult,Snapshot)},ensure_ascii=False,indent=2,sort_keys=True))

if __name__=='__main__': main()
