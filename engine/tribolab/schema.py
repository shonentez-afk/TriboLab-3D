import json
from .protocol import Request, Snapshot
from .model import DoseRequest, DoseResult
from .multicalc import MultiInput, Bearing, Grease
from .desktop import Envelope
from .assembly import Assembly,Port,BearingRef
from .workspace import SweepRequest,CalendarRequest,StudyImport
from .project_bundle import ProjectPack,ProjectImport
from .backup import BackupImport,BackupMerge

def main():
    print(json.dumps({cls.__name__:cls.model_json_schema() for cls in (Request,DoseRequest,DoseResult,Snapshot,MultiInput,Bearing,Grease,Assembly,Port,BearingRef,Envelope,SweepRequest,CalendarRequest,StudyImport,ProjectPack,ProjectImport,BackupImport,BackupMerge)},ensure_ascii=False,indent=2,sort_keys=True))

if __name__=='__main__': main()
