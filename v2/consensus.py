"""Evidence consensus, calibration, and reversible per-field correction proposals."""
import json,math,time
from collections import defaultdict
import numpy as np
from .evidence import *
from .dataset import NEW,ART,KEYS,read
from specproof.policy import Resolver
from specproof.rank import ranked

FIELDS=(COLOR,BRAND,PACK,YIELD,CODE)
def raw_conf(c):
    s=max(c['support'],c['typed'])
    if c['sequence'] and c['rule']:s+=.035
    if c['typed']<.9:s-=.12*c['absent']
    if c['typed']<.9 and c['rule'] and not c['sequence'] and not c['typed']:s=min(s,.48)
    return round(min(.995,max(.01,s)),5)

def calibrate(score,curve):
    if not curve:return score
    return round(float(np.interp(score,curve['input'],curve['output'])),5)

class Consensus:
    def __init__(self,curve=True):
        self.model=Resolver()
        self.curve=json.loads((ART/'calibration.json').read_text()) if curve else {}
    def extract(self,row,use_typed=True):
        t=time.monotonic()
        rules,spans,lex=self.model.engine.scan(row)
        t1=time.monotonic()
        preds=ranked(self.model.model,row,spans,rules,lex)
        t2=time.monotonic()
        signals=typed(row) if use_typed else {}
        fields={}
        for k in row['fields']:
            data={}
            def add(value,family,role='',p=0.,absent=0.):
                if not value:return
                key=norm(value)
                if key not in data:
                    ev=evidence(row,value)
                    data[key]=dict(value=ev['quote'] if ev else value,normalized=canonical(value),evidence=ev,provenance=[],
                        roles=[],typed=0.,sequence=0.,support=0.,absent=0.,rule=False)
                c=data[key]
                if family not in c['provenance']:c['provenance'].append(family)
                if family=='typed':
                    c['roles'].append(role)
                    c['typed']=max(c['typed'],p)
                elif family=='sequence':c['sequence']=max(c['sequence'],p)
                elif family=='dictionary':c['rule']=True
                elif family=='ranker':c.update(support=p,absent=absent)
            for a in preds[k]:add(a['value'],'ranker',p=a['support'],absent=a['absent'])
            for a in spans[k]:add(a['value'],'sequence',p=a['p'])
            add(rules[k],'dictionary')
            for v,source,p in signals.get(k,[]):add(v,'typed',source,p)
            for c in data.values():
                c['check']=alignment(row,k,c['value'],c['evidence'],c['roles'],c['support'])
                c['raw']=raw_conf(c)
                c['confidence']=calibrate(c['raw'],self.curve) if k in FIELDS and row['category']=='Office Products' else c['raw']
            before=preds[k][0]['value'] if preds[k] and preds[k][0]['support']>=.4 else None
            fields[k]=dict(before=before,candidates=sorted(data.values(),key=lambda c:(-c['confidence'],-c['raw'])))
        return dict(product=row['id'],revision=sha(row),fields=fields,
            timing=dict(sequence_and_rules=1000*(t1-t),ranking=1000*(t2-t1),alignment=1000*(time.monotonic()-t2)))

def lock(c):
    return bool(c and c['check']=='supported' and (c['typed']>=.9 or
        (c['support']>=.4 and c['sequence'] and c['absent']<.46 and (c['rule'] or c['sequence']>=.65))))

def contradiction(k,cs):
    strong={c['normalized'] for c in cs if c['typed']>=.9 and c['check']=='supported'}
    if k==PACK:
        aliases={'twin':'2','double':'2','single':'1','two':'2','four':'4','six':'6','triple':'3'}
        units={re.sub(r'[- ]?(?:pack|count|units|pieces|pcs)$','',v) for v in strong}
        strong={aliases.get(v,v) for v in units}
    return k in (PACK,CODE,YIELD,BRAND,COLOR,'Voltage','Model Number') and len(strong)>1

def route(plan):
    requests={}
    for k,f in plan['fields'].items():
        eligible=[c for c in f['candidates'] if c['check']=='supported']
        if not eligible or contradiction(k,eligible):continue
        top=eligible[0]
        if lock(top) or top['confidence']>=.87:continue
        split=len(eligible)>1 and top['confidence']-eligible[1]['confidence']<.2
        risky=k in (CODE,PACK,YIELD,'Part Number','Model Number','Capacity','Stones Type','Voltage')
        if (split or risky or top['absent']>.23) and .24<=top['confidence']<.8:
            requests[k]=[c['value'] for c in eligible[:3]]
    # Bound the disputed fields in a single constrained product-level call.
    return dict(list(requests.items())[:3])

def choose(row,plan,advice=None,variant='full'):
    if sha(row)!=plan['revision']:raise ValueError('Source changed. Re-extract before correcting.')
    advice=advice or {}
    result={}
    records=[]
    for k,f in plan['fields'].items():
        candidates=f['candidates']
        old=next((x for x in candidates if norm(x['value'])==norm(f['before'])),None)
        decision=advice.get(k) if variant!='no_llm' else None
        old_ok=lock(old)
        def score(c):
            base=c['raw'] if variant=='no_calibration' else c['confidence']
            if decision and decision['choice']==c['value']:base+=.105
            return base
        def usable(c):
            return c['check']=='supported' if variant!='no_semantics' else bool(c['evidence'])
        valid=sorted((c for c in candidates if usable(c) and (variant!='no_typed' or c['sequence'] or c['rule'])),key=score,reverse=True)
        best=valid[0] if valid else None
        if variant=='no_typed':
            valid=sorted((c for c in valid if c['support']>=.4),key=lambda c:c['support'],reverse=True)
            best=valid[0] if valid else None
        conflicts=[dict(value=c['value'],reason=c['check'] if c['check']!='supported' else 'competing_span') for c in candidates if c!=best]
        contradictory=contradiction(k,valid) and variant not in ('no_semantics','no_typed')
        risk=round(1-(best['confidence'] if best else 0),5)
        chosen=best
        reason='Corroborated by source role or trained extraction.'
        if best:
            threshold=.43 if best['sequence'] and best['absent']<.29 else .62
            if k==CODE and best['typed']<.9:
                threshold=.64
                # A weak code needs independent model selection and a standalone alphanumeric code.
                if decision and decision['choice']==best['value'] and best['typed']>=.55 and best['sequence']>.5:
                    threshold=.43
            if best['rule'] and best['sequence'] and best['absent']<.32:threshold=.38
            if score(best)<threshold or (best['absent']>.42 and best['typed']<.9):
                chosen=None
                reason='Evidence has excessive wrong-field or absence risk.'
            if decision and not decision['choice'] and not lock(best):
                chosen=None
                reason='The constrained reviewer could not establish the attribution.'
        else:reason='No sufficient source evidence.' if candidates else 'Not specified.'
        initial=chosen
        outcome='accept' if chosen else 'abstain'
        if variant!='no_lock' and old_ok and chosen!=old and not contradictory:
            if not chosen or not (chosen['typed']>=.9 and chosen['confidence']>old['confidence']+.12):
                chosen=old
                outcome='reject'
                reason='Retained independently supported value. The replacement lacked stronger evidence.'
        if contradictory:
            chosen=None
            outcome='escalate'
            reason='Conflicting explicit values. Human review required.'
        if chosen and variant!='no_semantics' and not independent(row,k,chosen):
            chosen=old if old_ok and independent(row,k,old) else None
            outcome='rollback'
            reason='Independent source validation failed. Reverted to the last supported state.'
        if outcome=='abstain' and candidates and any(c['check']!='supported' for c in candidates):
            reason+=' Blocked: '+', '.join(sorted({c['check'] for c in candidates if c['check']!='supported'}))
        v=chosen['value'] if chosen else None
        result[k]=v
        tx=dict(before=f['before'],proposed=best['value'] if best else None,
            preflight=initial['value'] if initial else None,after=v,outcome=outcome,locked=old_ok,
            risk=risk,prior_risk=round(1-old['confidence'],5) if old else None,review=decision,reason=reason)
        records.append(dict(field=k,source_id=str(row['id']),revision=plan['revision'],value=v,
            evidence=chosen['evidence'] if chosen else None,confidence=chosen['confidence'] if chosen else None,
            raw=chosen['raw'] if chosen else None,provenance=chosen['provenance'] if chosen else [],
            status='verified' if chosen else 'escalated' if contradictory else 'abstained',conflicts=conflicts,
            candidates=candidates,history=[tx],reason=reason))
    return dict(values=result,records=records)

def verify(row,result):
    if set(result['values'])!=set(row['fields']) or [c['field'] for c in result['records']]!=row['fields']:raise ValueError('Wrong field schema')
    for r in result['records']:
        k=r['field']
        v=r['value']
        if r['revision']!=sha(row) or result['values'][k]!=v or r['history'][-1]['after']!=v:raise ValueError('Revision mismatch')
        if v is not None:
            c=next((c for c in r['candidates'] if c['value']==v and c['evidence']==r['evidence']),None)
            if not independent(row,k,c) or contradiction(k,r['candidates']):raise ValueError('Unverified claim')
    return True

def fit():
    from sklearn.isotonic import IsotonicRegression
    system=Consensus(False)
    refs={r['id']:r['targets'] for r in read(NEW/'calibration.reference.jsonl')}
    observations=[]
    for row in read(NEW/'calibration.jsonl'):
        plan=system.extract(row)
        for k in KEYS:
            for c in plan['fields'][k]['candidates']:
                if c['check']=='supported':
                    observations.append((c['raw'],int(norm(c['value']) in {norm(x) for x in refs[row['id']][k]})))
    # Identity prior prevents small bins collapsing to hard zeros and ones.
    x,y=zip(*observations)
    prior=np.linspace(0,1,81)
    model=IsotonicRegression(y_min=.01,y_max=.99).fit(np.r_[x,prior],np.r_[y,prior])
    curve=dict(input=model.X_thresholds_.tolist(),output=model.y_thresholds_.tolist(),n=len(x),products=len(refs))
    (ART/'calibration.json').write_text(json.dumps(curve,indent=2))
    print('calibration',len(x),'candidates',len(refs),'products',calibrate(.59,curve))
if __name__=='__main__':fit()
