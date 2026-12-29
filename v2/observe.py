"""Real TraceAI spans and FI evaluations. Scores and export receipts are independent."""
import json, math, os, re, time
from contextlib import contextmanager
from http.client import HTTPSConnection
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from .dataset import WORK as ROOT
HOST='api.futureagi.com'
def credentials(folder=None):
    if folder:
        for key,name in [('FI_API_KEY','apikey.env'),('FI_SECRET_KEY','secretkey.env')]:
            value=(Path(folder)/name).read_text(encoding='utf-8-sig').strip()
            if not value or re.search(r'\s',value):raise ValueError('Invalid Future AGI key file')
            os.environ[key]=value
    if not all(os.environ.get(k) for k in ('FI_API_KEY','FI_SECRET_KEY')):
        raise RuntimeError('Hosted mode needs both FI keys')
    os.environ['FI_BASE_URL']='https://'+HOST

def receipt(trace):
    if not re.fullmatch('[0-9a-f]{32}',trace):return 'invalid'
    client=HTTPSConnection(HOST,timeout=10)
    try:
        client.request('GET','/tracer/trace/'+trace+'/',headers={'X-Api-Key':os.environ['FI_API_KEY'],
            'X-Secret-Key':os.environ['FI_SECRET_KEY'],'Accept':'application/json'})
        res=client.getresponse()
        if res.status!=200:return 'http_'+str(res.status)
        data=json.loads(res.read(8*1024*1024))
        for v in (data,data.get('trace'),data.get('data'),data.get('result',{}).get('trace')):
            if isinstance(v,dict) and any(str(v.get(k,'')).lower().replace('-','')==trace for k in ('trace_id','id','traceId')):
                return 'confirmed'
        return 'unconfirmed'
    except Exception as exc:return type(exc).__name__
    finally:client.close()

class Monitor:
    def __init__(self,hosted=False,folder=None):
        self.hosted=hosted
        if hosted:credentials(folder)
        os.environ['LITELLM_LOCAL_MODEL_COST_MAP']='True'
        from fi_instrumentation import register
        from fi_instrumentation.fi_types import ProjectType
        from opentelemetry.sdk.trace.export import SpanExporter
        from opentelemetry.sdk.trace.export import SpanExportResult
        class Local(SpanExporter):
            def export(self,spans):
                with (ROOT/'spans.jsonl').open('a',encoding='utf8') as f:
                    for s in spans:
                        f.write(json.dumps(dict(trace=f'{s.context.trace_id:032x}',name=s.name,started=s.start_time,
                           ms=(s.end_time-s.start_time)/1e6,meta={k:v for k,v in s.attributes.items() if k.startswith('specproof.')}))+'\n')
                return SpanExportResult.SUCCESS
        self.provider=register(project_name='specproof-consensus-v2',project_type=ProjectType.OBSERVE,
            span_exporter=None if hosted else Local(),batch=hosted,verbose=False)
        if hosted:
            from opentelemetry.sdk.trace.export import SimpleSpanProcessor
            self.provider.add_span_processor(SimpleSpanProcessor(Local()))
        self.tracer=self.provider.get_tracer('specproof.v2')
        from fi.evals import evaluate
        from fi.evals.local.registry import get_registry
        get_registry()
        self.evaluate=evaluate

    @contextmanager
    def span(self,label,**meta):
        with self.tracer.start_as_current_span('specproof.'+label,record_exception=False,set_status_on_exception=False) as s:
            for k,v in meta.items():s.set_attribute('specproof.'+k,v)
            try:yield s
            except Exception as exc:
                s.set_attribute('specproof.error',type(exc).__name__)
                raise

    def score(self,metric,**kw):
        try:
            ev=self.evaluate(metric,**kw)
            if ev.status!='completed' or ev.score is None or not math.isfinite(float(ev.score)):
                return dict(status='incomplete')
            return dict(status='measured',score=float(ev.score),reason=str(ev.reason or '')[:800] if kw.get('engine')=='turing' else '')
        except Exception as e:
            return dict(status='failed',error=type(e).__name__)
    def equal(self,output,expected):
        return self.score('equals',engine='local',output=json.dumps(output,sort_keys=True),expected_response=json.dumps(expected,sort_keys=True))
    def grounding(self,row,values):
        if not self.hosted:return {'status':'disabled'}
        claims={k:v for k,v in values.items() if v}
        if not claims:return {'status':'no_claims'}
        with self.span('groundedness',product=str(row['id'])) as span:
            result=self.score('groundedness',engine='turing',model='turing_flash',
                input='Is each attribute of the product being sold explicitly supported by the listing?',
                context=row['input_title']+'\n'+row['input_description'],output=json.dumps(claims))
            span.set_attribute('specproof.result',json.dumps(result))
            return result
    def confirm(self,trace):
        self.provider.force_flush(timeout_millis=20000)
        if not self.hosted:return 'local_only'
        for delay in (1,3,6):
            time.sleep(delay)
            status=receipt(trace)
            if status=='confirmed':break
        return status
    def close(self):
        self.provider.shutdown()
