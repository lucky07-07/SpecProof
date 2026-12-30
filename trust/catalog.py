"""Stricter, live-only release view. No storefront writes or reference labels."""
import json
from functools import lru_cache
from .records import products, status, archive
from .contract import ROOT, HERE, SPLITS
from .store import Conflict
from specproof.inference import sha
from engine.evidence import clean_text

def classify(c):
    if c['status']=='withdrawn':return 'withdrawn'
    if c['status']=='conflict' or c['action']=='escalate':return 'contradiction'
    if c['original_check']=='unsupported':return 'unsupported'
    if c['original'] and c['changed']:return 'association'
    if not c['value']:return 'missing'
    if not c['original']:return 'recovered'
    return 'supported'

def measured(check, *, initial=False):
    """A stale score alone is not a receipt. An initial failure can trigger a repair."""
    return (isinstance(check,dict) and check.get('status')=='measured'
            and type(check.get('score')) in (int,float)
            and check['score'] in ((0,1) if initial else (1,)))

def quoted(source,q,value):
    if not isinstance(q,dict) or q.get('trusted') is not True or not value:return False
    key=q.get('source')
    if key not in ('input_title','input_description'):return False
    text=source.get(key,'')
    a,b=q.get('start'),q.get('end')
    return (isinstance(text,str) and type(a) is int and type(b) is int and 0<=a<b<=len(text)
            and q.get('revision')==sha(text) and text[a:b]==clean_text(text)[a:b]==q.get('quote')==value)

def candidate(p,hosted=False,*,live=False):
    problems=[]
    checks=p['assessments']
    if p['withdrawn']:problems.append('Operator withdrew this revision.')
    if checks.get('escalation'):problems.append('Hosted reviewer requested manual inspection.')
    if hosted and not measured(checks.get('grounding')):
        problems.append('No passing hosted grade for this item.')
    if not all(measured(checks.get(k)) for k in ('schema','readback','evidence')):
        problems.append('Missing local verification.')
    if [j['kind'] for j in p['journal']]!=['plan','decide','commit']:
        problems.append('No active three-step commit.')
    review=p.get('review',{})
    # Archived single-row fixtures predate preflight. The live catalog always requires all three.
    if (live or 'preflight' in review) and not (measured(review.get('preflight'),initial=True)
            and measured(review.get('regression')) and measured(review.get('postflight'))):
        problems.append('Required claims or protected fields did not pass re-evaluation.')
    source=p['source']
    required=source['fields']
    if not required or len(set(required))!=len(required) or sorted(c['field'] for c in p['fields'])!=sorted(required):
        problems.append('Requested field set changed.')
    values={};evidence={};lines=[]
    for c in p['fields']:
        k=c['field'];value=c['value'];q=c['detail'].get('evidence')
        problem=classify(c)
        valid=quoted(source,q,value)
        if c['status']!='verified' or not valid or problem=='contradiction':
            problems.append(k+' — '+('conflicting evidence' if problem=='contradiction' else 'required value lacks verified evidence'))
        else:values[k]=value;evidence[k]=q
        lines.append(dict(field=k,issue=problem,draft=c['original'],selected=value,reason=c['reason'],quote=q if valid else None))
    qa=dict(id=p['id'],checks=lines,reasons=problems)
    if problems:return qa,None
    return qa,dict(id=p['id'],category=p['category'],source_revision=sha(source),
                    attributes=values,evidence=evidence,commit=p['journal'][-1]['link'])

def catalog(db,job):
    if job in SPLITS:raise Conflict('Recorded references cannot produce a live catalog.')
    run=status(db,job)
    records=products(db,job,replay=True)
    if run['state']!='done' or run['verified_items']!=run['total'] or run['duplicates'] or len(records)!=run['total']:
        raise Conflict('The batch has not passed final verification.')
    items=[];review=[];held=[]
    for p in records:
        qa,item=candidate(p,run['hosted'],live=True)
        review.append(qa)
        if item:items.append(item)
        else:held.append(p['id'])
    return dict(job=job,mode='live',published=False,policy='Every requested field is required. Local staging only.',
                ready=items,held=held,review=review)

@lru_cache(maxsize=1)
def guide():
    def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
    smoke=read(HERE/'docs/production-smoke.json')
    hosted=read(ROOT/'submission/evidence/hosted.json')
    trace=read(ROOT/'submission/evidence/trace.json')
    glass=archive('retrospective')[str(hosted['product'])]
    drive=archive('retrospective')['15624966']
    detail=lambda p,k:next(c for c in p['fields'] if c['field']==k)
    stock=detail(smoke['products'][0],'Manufacturer Stock Number')
    flavor=detail(glass,'Flavor')
    if trace['trace']!=smoke['run']['trace'] or str(smoke['products'][0]['id'])!=glass['id']:
        raise Conflict('Archived trace does not belong to this run.')
    receipts=[]
    for name in ('correction','hosted-recheck','hosted-final'):
        control=read(ROOT/'submission/evidence'/(name+'.json'))
        metadata={k:control[k] for k in ('trace','receipt','commits','duplicates')}
        receipts.append(dict(name=name,**metadata,revision=control['catalog']['ready'][0]['source_revision'],
            before=control['review']['before_grounding']['score'],after=control['after']['grounding']['score']))
    if len({r['revision'] for r in receipts})!=1 or len({r['trace'] for r in receipts})!=len(receipts):
        raise Conflict('Recorded controls do not identify distinct runs of one supplier revision.')
    return dict(control=control,receipts=receipts,mode='recorded',title=glass['title'],id=glass['id'],flavor=flavor,
                stock=stock,drive=drive['title'],protected=detail(drive,'Interface'),
                grades=hosted['groundedness'],recheck=hosted['trace'],receipt=hosted['receipt'],
                trace=trace,source=smoke['products'][0]['source'])
