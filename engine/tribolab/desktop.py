"""Native desktop stdio boundary; never opens a listening socket.

Request JSONL protocol 1. Only named operations, no request-supplied paths or
commands. Closing stdin terminates the worker. Legacy stand schema stays v1.
"""
import argparse
import sys
from pathlib import Path
from uuid import UUID
from pydantic import Field
from . import VERSION
from .units import StrictModel
from .protocol import canonical, parse, error, handle as foundation_handle, MAX_LINE
from .stand import StandInput, ProjectInput, ProjectStore, make_stand, check_stand
from .multicalc import REV, METHODS, MultiInput, make_report, verify_report
from .assembly import ASSEMBLY_REV
from .workspace import SweepRequest,CalendarRequest,sweep,calendar,StudyImport,import_study
from .export_xlsx import report_xlsx
from .export_pdf import report_pdf
from .project_bundle import ProjectPack,ProjectImport,pack_project,open_project
from .backup import BackupService,BackupImport,BackupMerge
from .engineering_store import EngineeringStore, SaveReport, SaveCatalog, CatalogBundle
from .draft_store import DraftStore,DRAFT_METHODS
from .quick_draft_store import QuickDraftStore,QUICK_DRAFT_METHODS
from .method_preview import method_preview
from .quick_methods import quick_specs, calculate_quick
from .nke_domain import suggest_series
from .source_charts import SourceChartStore
from .grease_observations import GreaseObservationStore
from .grease_fits import GreaseFitStore
from .grease_cycles import GreaseCycleStore
from .grease_l1_report import GreaseL1Store
from .grease_penetration import GreasePenStore

class Envelope(StrictModel):
    protocol: int
    request_id: str = Field(min_length=1,max_length=128)
    method: str = Field(min_length=1,max_length=64)
    params: dict = Field(default_factory=dict)

class Identifier(StrictModel):
    id: str

class RawImport(StrictModel):
    raw: str = Field(max_length=512*1024)

def source_store(root):
    # A privately built, authorized source pack may be shipped beside the
    # executable. The public build never includes third-party pages.
    seed=Path(sys.executable).parent/'source-charts' if getattr(sys,'frozen',False) else None
    return SourceChartStore(Path(root)/'source-charts',seed=seed)


class RpcService:
    allow_foundation=False

    def handle(self,line):
        rid=None
        try:
            if len(line)>MAX_LINE:raise ValueError('Request too large')
            obj=parse(line);canonical(obj)
            if isinstance(obj,dict) and isinstance(obj.get('request_id'),str):rid=obj['request_id'][:128]
            if not isinstance(obj,dict) or type(obj.get('protocol')) is not int or obj.get('protocol')!=1:return error(rid,'unsupported_protocol','Expected protocol 1')
            env=Envelope.model_validate(obj)
            if self.allow_foundation and env.method in ('hello','calculate','snapshot.make','snapshot.verify'):return foundation_handle(line)
            res=self.dispatch(env.method,env.params)
            out=dict(protocol=1,request_id=env.request_id,ok=True,result=res)
            if len(canonical(out))>MAX_LINE:raise ValueError('Response exceeds limit')
            return out
        except KeyError:return error(rid,'not_found','Object not found')
        except (ValueError,TypeError,OverflowError,UnicodeError,RecursionError) as e:return error(rid,'invalid_request',str(e)[:800])
        except Exception:return error(rid,'internal_error','Calculation or local storage failure')


class SourceService(RpcService):
    """Dedicated, ordered source RPC queue. Never opens project or draft DBs."""
    def __init__(self,root):
        self.source_charts=source_store(root)

    def dispatch(self,method,params):
        if method not in ('source.chart.status','source.chart.get','source.chart.save','source.chart.fetch','source.chart.remove'):
            raise ValueError('Unsupported source operation')
        return self.source_charts.dispatch(method,params)


class DesktopService(RpcService):
    allow_foundation=True
    def __init__(self, root):
        root=Path(root)
        self.stand=ProjectStore(root/'projects.sqlite3')
        self.engineering=EngineeringStore(root/'projects-engineering.sqlite3')
        self.backup=BackupService(self.engineering,self.stand)
        # Open the independent draft store only when requested. A broken or
        # future-version recovery database must not disable the calculation core.
        self.draft_path=root/'drafts.sqlite3'
        self.quick_draft_path=root/'quick-drafts.sqlite3'
        # Legacy stdio clients retain the complete protocol. The native host
        # routes source operations exclusively to the dedicated source worker.
        self.source_charts=source_store(root)

    def dispatch(self, method, p):
        if method in DRAFT_METHODS:return DraftStore(self.draft_path).dispatch(method,p)
        if method in QUICK_DRAFT_METHODS:return QuickDraftStore(self.quick_draft_path).dispatch(method,p)
        if method.startswith('grease.pen.'):return GreasePenStore(self.engineering).dispatch(method,p)
        if method.startswith('grease.l1.'):return GreaseL1Store(self.engineering).dispatch(method,p)
        if method.startswith('grease.cycle.'):return GreaseCycleStore(self.engineering).dispatch(method,p)
        if method.startswith('grease.fit.'):return GreaseFitStore(self.engineering).dispatch(method,p)
        if method.startswith('grease.study.'):return GreaseObservationStore(self.engineering).dispatch(method,p)
        if method.startswith('source.chart.'):return self.source_charts.dispatch(method,p)
        if method in ('desktop.hello','method.list','catalog.list','report.list','stand.list','catalog.export'):
            if p: raise ValueError('This operation accepts no parameters')
            if method=='desktop.hello':return dict(protocol=1,engine_version=VERSION,revision=ASSEMBLY_REV,method_revision=REV,transport='stdio',level='L1',geometry='G1',methods=len(METHODS))
            if method=='method.list':return list(METHODS.values())
            if method=='catalog.list':return self.engineering.catalog()
            if method=='catalog.export':return self.engineering.export_catalog()
            if method=='report.list':return self.engineering.list()
            return self.stand.list()
        if method=='backup.export':
            if p:raise ValueError('Backup export accepts no parameters')
            return self.backup.export()
        if method=='backup.preview':return self.backup.preview(BackupImport.model_validate(p))
        if method=='backup.merge':return self.backup.merge(BackupMerge.model_validate(p))
        if method=='report.sweep':return sweep(SweepRequest.model_validate(p))
        if method=='plan.calendar':return calendar(CalendarRequest.model_validate(p))
        if method=='method.preview':return method_preview(p)
        if method=='method.quick.specs':
            if p:raise ValueError('This operation accepts no parameters')
            return quick_specs()
        if method=='method.quick.calculate':return calculate_quick(p)
        if method=='method.nke.suggest':return suggest_series(p)
        if method=='report.calculate':return make_report(MultiInput.model_validate(p))
        if method=='project.pack':return pack_project(ProjectPack.model_validate(p))
        if method=='project.import':return open_project(ProjectImport.model_validate(p))
        if method=='study.import':return import_study(StudyImport.model_validate(p))
        if method=='report.xlsx':return report_xlsx(p)
        if method=='report.pdf':return report_pdf(p)
        if method=='report.verify':return verify_report(p)
        if method=='report.import':return verify_report(parse(RawImport.model_validate(p).raw.encode('utf-8')))
        if method=='report.save':return self.engineering.save(SaveReport.model_validate(p))
        if method=='report.load':return self.engineering.load(str(UUID(Identifier.model_validate(p).id)))
        if method=='catalog.import':return self.engineering.import_catalog(CatalogBundle.model_validate(parse(RawImport.model_validate(p).raw.encode('utf-8'))))
        if method=='catalog.save':return self.engineering.save_catalog(SaveCatalog.model_validate(p))
        if method=='stand.calculate':return make_stand(StandInput.model_validate(p))
        if method=='stand.verify':return check_stand(p)
        if method=='stand.import':return check_stand(parse(RawImport.model_validate(p).raw.encode('utf-8')))
        if method=='stand.save':return self.stand.save(ProjectInput.model_validate(p))
        if method=='stand.load':return self.stand.load(str(UUID(Identifier.model_validate(p).id)))
        raise ValueError('Unsupported desktop operation')


def serve(source,sink,svc):
    while True:
        line=source.readline(MAX_LINE+1)
        if not line:break
        if len(line)>MAX_LINE:
            while line and not line.endswith(b'\n'):line=source.readline(MAX_LINE+1)
            res=error(None,'invalid_request','Request too large')
        else:res=svc.handle(line)
        sink.write(canonical(res)+b'\n');sink.flush()

def main():
    p=argparse.ArgumentParser(description='TriboLab 3D native stdio worker')
    p.add_argument('--db-root',type=Path,default=Path.home()/'.tribolab3d')
    p.add_argument('--source-only',action='store_true',help='Source pages only; no project databases')
    args=p.parse_args()
    service=SourceService(args.db_root) if args.source_only else DesktopService(args.db_root)
    serve(sys.stdin.buffer,sys.stdout.buffer,service)

if __name__=='__main__':main()
