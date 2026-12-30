"""Stricter, live-only release view. No storefront writes or reference labels."""
import json
from pathlib import Path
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

def candidate(p,hosted=False):
    problems=[]
    checks=p['assessments']
    if p['withdrawn']:problems.append('Operator withdrew this revision.')
    if checks.get('escalation'):problems.append('Hosted reviewer requested manual inspection.')
    if hosted and (checks.get('grounding',{}).get('status')!='measured' or checks['grounding'].get('score')!=1):
        problems.append('No passing hosted grade for this item.')
    if not all(checks.get(k,{}).get('score')==1 for k in ('schema','readback','evidence')):
        problems.append('Missing local verification.')
    if [j['kind'] for j in p['journal']]!=['plan','decide','commit']:
        problems.append('No active three-step commit.')
    review=p.get('review',{})
    if 'preflight' in review and any(review.get(k,{}).get('score')!=1 for k in ('regression','postflight')):
        problems.append('Required claims or protected fields did not pass re-evaluation.')
    source=p['source']
    required=source['fields']
    if not required or sorted(c['field'] for c in p['fields'])!=sorted(required):
        problems.append('Requested field set changed.')
    values={};evidence={};lines=[]
    for c in p['fields']:
        k=c['field'];value=c['value'];q=c['detail'].get('evidence')
        problem=classify(c)
        text=source.get(q.get('source',''),'') if q else ''
        valid=bool(value and q and q.get('source') in ('input_title','input_description') and q.get('trusted')
                   and q['revision']==sha(text) and 0<=q['start']<q['end']<=len(text)
                   and text[q['start']:q['end']]==clean_text(text)[q['start']:q['end']]==q['quote']==value)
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
        qa,item=candidate(p,run['hosted'])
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
    control=read(ROOT/'submission/evidence/correction.json')
    return dict(control=control,mode='recorded',title=glass['title'],id=glass['id'],flavor=flavor,
                stock=stock,drive=drive['title'],protected=detail(drive,'Interface'),
                grades=hosted['groundedness'],recheck=hosted['trace'],receipt=hosted['receipt'],
                trace=trace,source=smoke['products'][0]['source'])
