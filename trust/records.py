"""Translate the same persisted evidence into browser and developer views."""
import json,csv,hashlib
from functools import lru_cache
from .contract import ROOT,REPORTS,SPLITS
from .store import Conflict
from specproof.data import read
from specproof.inference import sha
from specproof.extractor import norm
from engine.evidence import evidence

def report(name):
    return json.loads((REPORTS/(name+'.json')).read_text(encoding='utf8'))

@lru_cache(maxsize=3)
def archive(split):
    if split not in SPLITS:raise KeyError(split)
    info=report(split+'.predictions.run')
    outputs=read(REPORTS/(split+'.predictions.jsonl'))
    if sha(outputs)!=info['digest']:raise Conflict('Recorded output integrity check failed.')
    sources=read(ROOT/'data/offers.jsonl' if split=='retrospective' else ROOT/'engine/data'/(split+'.jsonl'))
    tests=read(REPORTS/(split+'.fi.jsonl'))
    with (REPORTS/(split+'.fields.csv')).open(encoding='utf-8-sig') as f:
        scores={(s['id'],s['field']):s for s in csv.DictReader(f)}
    def text_csv(s):
        return (s[1:] if s[:1]=="'" and s[1:2] in ['=','+','-','@'] else s) or None
    data={}
    for source,out,checks in zip(sources,outputs,tests,strict=True):
        sku=str(source['id'])
        if out['id']!=source['id'] or sha(source)!=out['plan']['revision'] or checks['id']!=source['id']:
            raise Conflict('Source order or hash mismatch.')
        rows={k:{**scores[sku,k],'v1_value':text_csv(scores[sku,k]['specproof'])} for k in source['fields'] if (sku,k) in scores}
        records=[r for r in out['decision']['records'] if r['field'] in rows]
        data[sku]=make(source,records,out['review'],out['evaluations'],out['journal'],
              {'engine':'Raw Qwen','values':{k:text_csv(r['qwen']) for k,r in rows.items()},'status':'ok'}, {},rows,checks)
    return data

def make(source,records,review,assess,journal,baseline,submitted,labels=None,checks=None):
    prior={**baseline['values'],**submitted}
    fields=[]
    revoked=any(r['kind']=='withdraw' for r in journal)
    recorded=labels is not None
    for c in records:
        k=c['field']
        before=prior.get(k)
        after=c['value']
        quote=evidence(source,before)
        tx=c['history'][0]
        verdict=c['status']
        label=labels[k] if recorded else {}
        outcome=label.get('consensus_result')
        orig=label.get('qwen_result')
        if revoked:verdict='withdrawn'
        elif outcome=='unsupported':verdict='unsupported'
        elif outcome=='different':verdict='incorrect'
        elif verdict=='escalated':verdict='conflict'
        elif outcome=='missed':verdict='uncertain'
        elif not after and (before or c['candidates']) and not recorded:
            verdict='unsupported' if before and (not quote or not quote['trusted']) else 'uncertain'
        elif not after:verdict='blank'
        changed=norm(before)!=norm(after)
        origin='Submitted claim' if k in submitted else baseline['engine']
        initial=orig or ('missing' if not before else 'unsupported' if not quote or not quote['trusted'] else 'quoted')
        loss=label.get('reranked_result')=='match' and outcome!='match'
        reason=c['reason']
        if before and changed:
            if not quote or not quote['trusted']:reason='No trusted source quote for the original claim. '+reason
            else:reason='The quoted draft did not survive independent selection. '+reason
        if revoked:reason='The operator withdrew this entire revision. '+reason
        fields.append(dict(field=k,original=before,original_source=origin,original_check=initial,original_quote=quote,
             value=after,status=verdict,changed=changed,reason=reason,action=tx['outcome'],
             confidence=c['confidence'],reference=label.get('reference'),result=outcome,
             previous_version=label.get('v1_value'),previous_result=label.get('specproof_result'),
             regression=loss,ranker=tx['before'],ranker_result=label.get('reranked_result'),
             corrected=changed and outcome in ('match','blank') and orig not in ('match','blank'),
             review_status=c['status'],detail=c))
    return dict(id=str(source['id']),title=source['input_title'],category=source['category'],source=source,
                fields=fields,assessments=assess,reference_checks=checks,review=review,baseline=baseline,
                journal=journal,withdrawn=revoked)

def status(db,job):
    if job in SPLITS:
        r=report(job+'.predictions.run')
        verify=report('verification')[job]
        return {**r,'workflow_id':r['id'],'id':job,'name':SPLITS[job],'mode':'recorded','model':'hybrid',
                'dataset':job,'finished':r['events'][-1]['at'],'hosted':True,'total':r['count'],
                'fi':report(job+'.fi'),'duplicates':verify['duplicate_staged'],'withdrawals':0,
                'verified_items':verify['replayed'],'attempts':1+sum(e['step']=='retry' for e in r['events'])}
    info=db.info(job)
    totals=db.rows("SELECT COUNT(*) n,COUNT(assessment) verified FROM items WHERE job=?",job)[0]
    count=db.rows("SELECT COUNT(*) n,COUNT(DISTINCT id) unique_n FROM staged WHERE job=?",job)[0]
    withdrawn=db.rows("SELECT COUNT(*) n FROM journal WHERE job=? AND kind='withdraw'",job)[0]['n']
    return {**info,**db.config(job),'mode':'live','dataset':'workspace','total':totals['n'],
            'verified_items':totals['verified'],'duplicates':count['n']-count['unique_n'],'withdrawals':withdrawn}

def index(db):
    entries=[status(db,k) for k in SPLITS]
    for x in db.rows("""SELECT jobs.id,created,state,trace,receipt,name,model,hosted,finished,
           (SELECT COUNT(*) FROM items WHERE items.job=jobs.id) total
           FROM jobs JOIN requests ON requests.job=jobs.id ORDER BY created DESC"""):
        entries.append({**x,'mode':'live','dataset':'workspace'})
    return {'runs':[{k:v for k,v in r.items() if k not in ('events','completed','fi')} for r in entries]}

def products(db,job,sku=None,replay=False):
    if job in SPLITS:
        docs=archive(job)
        return [docs[sku]] if sku else list(docs.values())
    info=db.info(job)
    if info['state']!='done':raise Conflict('Verified results are available after the workflow finishes.')
    items=db.rows('SELECT items.*,submitted,baseline FROM items JOIN prior USING(job,id) WHERE job=? ORDER BY items.rowid',job)
    data=[]
    logs={}
    for e in db.rows("SELECT seq,id,kind,at,prev,link,CASE WHEN kind='withdraw' THEN body END reason FROM journal WHERE job=? ORDER BY seq",job):
        if e['reason']:e['reason']=json.loads(e['reason'])['reason']
        logs.setdefault(e['id'],[]).append(e)
    for item in items:
        if sku and sku!=item['id']:continue
        source=json.loads(item['source'])
        dec=json.loads(item['decision'])
        assessment=json.loads(item['assessment'])
        result=make(source,dec['records'],json.loads(item['review']),assessment,logs[item['id']],
                    json.loads(item['baseline']),json.loads(item['submitted']))
        if replay:
            if not all(assessment[k].get('score')==1 for k in ('schema','evidence','readback')):
                raise Conflict('Integrity check failed.')
            try:
                active=db.replay(job,source)
                logged=json.loads(db.rows("SELECT body FROM journal WHERE job=? AND id=? AND kind='decide'",job,item['id'])[0]['body'])
                if logged!=dec or active!=(None if result['withdrawn'] else dec['values']):raise ValueError()
            except (ValueError,IndexError,KeyError) as e:raise Conflict('Journal replay failed. Export blocked.') from e
        data.append(result)
    if sku and not data:raise KeyError(sku)
    return data

def view(db,job,kind):
    info=status(db,job)
    data=products(db,job,replay=True)
    if kind=='audit':return {'run':info,'products':data}
    if kind=='outputs':
        def eligible(d):
            return not d['withdrawn'] and not d['assessments'].get('escalation')
        return dict(id=job,mode=info['mode'],selection='reference_filtered' if job in SPLITS else 'source_checked',products=[
            dict(id=d['id'],values={c['field']:c['value'] if c['status']=='verified' else None for c in d['fields']})
            for d in data if eligible(d)],held=[d['id'] for d in data if not eligible(d)])
    def summary(d):
        latency=d['review'].get('ms',0)+d['baseline'].get('ms',0)
        return dict(id=d['id'],title=d['title'],category=d['category'],withdrawn=d['withdrawn'],
                    assessments=d['assessments'],checks=d['reference_checks'],
                    quality={k:d['review'].get(k) for k in ('preflight','postflight','regression','before_grounding','investigated')},calls=d['review']['calls']+d['baseline'].get('calls',0),
                    tokens=d['review']['tokens']+d['baseline'].get('tokens',0),model_ms=latency,
                    fields=[{k:v for k,v in c.items() if k not in ('detail','original_quote')} for c in d['fields']])
    return dict(id=job,products=[summary(d) for d in data])

def research(split):
    if split not in SPLITS:raise KeyError(split)
    return {**report(split+'.scores'),'guarded':report('guarded')[split],
            'sensitivity':report('sensitivity').get(split),'info':status(None,split)}
