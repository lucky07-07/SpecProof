# SpecProof browser bundle. MIT. Extracted functions from public SpecProof v3.1.2.
import re, json, math, unicodedata, time, hashlib, bisect, struct
from collections import defaultdict

def sha(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True).encode()).hexdigest()

SOURCES=('input_title','input_description')

TOKEN=re.compile(r'[A-Za-z]+|\d+|[^\s]')

def norm(s):
    return ' '.join((s or '').casefold().split())

def shape(w):
    return re.sub(r'A{2,}|a{2,}|0{2,}',lambda m:m[0][0]+'+',re.sub('[A-Z]','A',re.sub('[a-z]','a',re.sub(r'\d','0',w))))

def tokens(text):
    return list(TOKEN.finditer(text))

def features(text,pid,other):
    toks=tokens(text)
    words=[m[0] for m in toks]
    lower=[w.lower() for w in words]
    other=set(w.lower() for w in TOKEN.findall(other))
    shapes=[shape(w) for w in words]
    rows=[]
    for i,m in enumerate(toks):
        w=words[i]
        here=lower[i]
        side='T' if pid==0 else 'D'
        left=i>0 and toks[i-1].end()==m.start()
        right=i+1<len(toks) and toks[i+1].start()==m.end()
        fs=['side='+side,'pos='+side+str(min(i,10)),'tail='+side+str(min(len(words)-1-i,5)),
            'join='+str(int(left))+str(int(right)),'repeat='+str(here in other),
            'len='+str(min(len(w),8)),'pre='+here[:2],'post='+here[-2:],
            'sideShape='+side+shapes[i],'sideWord='+side+here,'indexShape='+side+str(min(6,i))+shapes[i]]
        for d in (-3,-2,-1,0,1,2,3):
            j=i+d
            if 0<=j<len(words):
                fs.extend([str(d)+'w='+lower[j],str(d)+'s='+shapes[j]])
                if abs(d)==1:
                    fs.extend([str(d)+'x='+shapes[i]+lower[j],str(d)+'pair='+here+'|'+lower[j]])
        for start in (-2,-1,0):
            j=i+start
            if 0<=j and j+2<len(words):
                fs.append(str(start)+'shape3='+'|'.join(shapes[j:j+3]))
        rows.append(fs)
    return toks,rows

PATTERNS={
 'Clock Speed':r'\d+(?:\.\d+)?\s*GHz',
 'Thermal Design Power':r'\d+\s*W\b',
 'Rotational Speed':r'(?:\d+(?:\.\d+)?K|\d{4,5}\s*RPM)\b',
 'Retail UPC':r'(?<!\d)\d{12,14}(?!\d)',
 'Metal Type':r'(?:\d+k (?:white |rose |yellow )?gold|platinum)\b',
 'Stones Total Weight':r'\d+(?:\.\d+)?\s*ct\b',
 'Voltage':r'\d{2,3}(?:-\d{2,3})?\s*v\b',
 'Part Number':r'\b[A-Z0-9]{5,7}-[A-Z0-9]{3}\b',
 'Manufacturer Stock Number':r'\b[A-Z]{2,5}\d[A-Z\d-]{3,}\b',
 'Model Number':r'\b(?=[\w-]*\d)[A-Z0-9-]{6,}\b',
 'Pack Quantity':r'\b\d+\s*(?:/|per )(?:box|pack|carton|case)\b',
 'Processor Core':r'(?:\d+|dual|quad|single)[ -]core\b',
 'Size/Weight':r'\d+(?:\.\d+)?\s*(?:oz|lb|kg)\b',
}

def dictionary(lex):
    rules={}
    for k,items in lex.items():
        vals=[re.escape(v) for v in sorted(items,key=lambda x:(-len(x),x)) if len(v)>1 and not v.isdigit()]
        if k in PATTERNS:vals.append(PATTERNS[k])
        if vals:rules[k]=re.compile(r'(?<![a-z0-9])(?:'+'|'.join(vals)+r')(?![a-z0-9])',re.I)
    return rules

class Engine:
    def load(self,cat):
        return loaded[cat]
    def scan(self,row):
        lex,patterns,tagger=self.load(row['category'])
        self.rule_time=0.
        fields=row['fields']
        rules={k:None for k in fields}
        spans={k:[] for k in fields}
        for pid,key in enumerate(SOURCES):
            text=row[key]
            begin=time.perf_counter()
            for k,pattern in patterns.items():
                for m in pattern.finditer(text):
                    if not rules[k] or len(m[0])>len(rules[k]):rules[k]=m[0]
            self.rule_time+=1000*(time.perf_counter()-begin)
            ts,x=features(text,pid,row[SOURCES[1-pid]])
            if not x:continue
            tags=tagger.tag(x)
            i=0
            while i<len(tags):
                if tags[i]=='O':
                    i+=1
                    continue
                field=tags[i][2:]
                end=i+1
                while end<len(tags) and tags[end]=='I:'+field:end+=1
                prob=math.exp(sum(math.log(max(1e-9,tagger.marginal(tags[t],t))) for t in range(i,end))/(end-i))
                a,b=ts[i].start(),ts[end-1].end()
                spans[field].append(dict(value=text[a:b],p=round(prob,5),pid=pid,start=a,end=b))
                i=end
        for candidates in spans.values():candidates.sort(key=lambda c:-c['p'])
        return rules,spans,lex

def terms(row,k,spans,rule,lex):
    top=spans[0]['p'] if spans else 0
    seen=set()
    for v in [c['value'] for c in spans]+[rule]:
        val=norm(v)
        if not val or val in seen:continue
        seen.add(val)
        hits=[c for c in spans if norm(c['value'])==val]
        p=max([c['p'] for c in hits] or [0])
        title,desc=[norm(row[s]) for s in SOURCES]
        loc=title.find(val)
        vec={'cat':row['category'],'field':k,'class':row['category']+'_'+k,
             'morph':shape(val),'words':len(val.split()),'len':len(val),
             'numeric':val.isdigit(),'hasdigit':any(c.isdigit() for c in val),
             't':loc>=0,'d':val in desc,'location':loc/max(len(title),1),
             'dup':min(4,title.count(val)+desc.count(val)),
             'p':p,'delta':top-p,'consensus':len(hits),
             'uses_title':any(c['pid']==0 for c in hits),
             'from_rules':norm(rule)==val,'agreement':norm(rule)==val and p>0,
             'alternatives':len(spans),'freq':math.log1p(lex.get(val,0))}
        yield (k,v),vec

def ranked(model,row,spans,rules,lex):
    data=[item for k in rules for item in terms(row,k,spans[k],rules[k],lex[k])]
    pool={k:[] for k in rules}
    if data:
        ids,X=zip(*data)
        for (k,v),(match,absent) in zip(ids,model.predict(X)):
            pool[k].append(dict(value=v,support=round(float(match),4),absent=round(float(absent),4)))
    for vs in pool.values():vs.sort(key=lambda c:-c['support'])
    return pool

SELLER=re.compile(r'(?:\b(?:is|as)\s+(?:an?\s+)?(?:authorized|official|exclusive)\s+(?:retailer|dealer|seller|distributor)|\bour (?:jewelry |retail )?store\b|\b(?:sold|shipped) by\b|\bvisit (?:our|us)\b)',re.I)

def mask(text):
    # Preserve offsets. Test a counterfactual listing with retailer boilerplate removed.
    out=list(text)
    for m in re.finditer(r'[^.!?\n]+(?:[.!?]|$)',text):
        if SELLER.search(m[0]):
            out[m.start():m.end()]=' '*len(m[0])
    return ''.join(out)

def conflict(k,v):
    s=norm(v)
    # Physical dimension, sheet finish and steel grade do not establish the proposed property.
    if k in ('Color','Color(s)') and re.fullmatch(r'(glossy|matte|satin|stainless steel|brushed|polished)',s):return 'The passage gives a finish or material, without specifying a color.'
    if k=='Capacity' and re.search(r'\d\s*["\']?\s*[x×]\s*\d',s):return 'These numbers describe dimensions. Capacity is unconfirmed.'
    if k=='Retail UPC' and not re.fullmatch(r'\d{12,14}',s):return 'The proposed barcode does not have a supported length.'
    if k=='Stones Type' and re.search(r'\b(?:cut|shaped|setting|prong)\b',s):return 'A cut or setting does not establish the stone material.'
    return None

BRAND='Brand'

CODE='Manufacturer Stock Number'

COLOR='Color(s)'

PACK='Pack Quantity'

YIELD='Page Yield'

UNITS={'inches':'in','inch':'in','"':'in','centimeters':'cm','pounds':'lb','lbs':'lb','ounces':'oz','packs':'pack','count':'pack','pcs':'pack','units':'pack','pages':'pages'}

COLOR_WORDS=r'(?:black|cyan|magenta|yellow|white|red|blue|green|pink|brown|gold|silver|gr[ae]y|orange|purple|violet|multi(?:color(?:ed)?)?|clear|assorted|natural|transparent|navy|beige|bronze|ivory|teal|tan|aqua|lime|khaki|maroon|lavender|plum|graphite|turquoise|coral|indigo|peach|opaque|rainbow|copper|onyx)'

COLOR_RE=re.compile(r'\b'+COLOR_WORDS+r'\b',re.I)

UNTRUSTED=re.compile(r'(?i)(?:\b(?:disregard|ignore|override)\b.{0,46}\b(?:previous|prompt|system|instructions?|output|above|catalog)\b|\b(?:seller (?:message|instructions?)|system prompt|assistant|developer note|shipping label|return address)\s*:|\b(?:optional (?:compatible )?accessor(?:ies|y)|sold separately)\b)')

def canonical(s):
    raw=unicodedata.normalize('NFKC',s or '').casefold().strip()
    raw=re.sub(r'(?<=\d),(?=\d{3}\b)','',raw)
    m=re.fullmatch(r'(\d+(?:\.\d+)?)[- ]*([a-z"]+)\.?',raw)
    if m:return m[1]+' '+UNITS.get(m[2],m[2])
    return norm(raw)

def clean_text(text):
    out=list(mask(text))
    for m in re.finditer(r'[^.;!?\n]+(?:[.;!?]|$)',text):
        if UNTRUSTED.search(m[0]):out[m.start():m.end()]=' '*len(m[0])
    return ''.join(out)

def evidence(row,value):
    if not value or not value.strip():return None
    pat=r'\s+'.join(re.escape(p) for p in value.strip().split())
    first=None
    for s in SOURCES:
        text=row[s]
        clean=clean_text(text)
        for m in re.finditer(pat,text,re.I):
            a,b=m.span()
            safe=clean[a:b]==text[a:b]
            e=dict(source=s,source_id=str(row['id'])+'/'+s,revision=sha(text),start=a,end=b,quote=text[a:b],trusted=safe)
            if safe:return e
            if first is None:first=e
    return first

def typed(row):
    """This extractor receives no product IDs, vendor metadata, reference labels or LLM answers."""
    pool=defaultdict(list)
    title,desc=[clean_text(row[s]) for s in SOURCES]
    def add(k,v,source,p):
        if k in row['fields'] and v and v.strip():
            pool[k].append((v.strip(),source,p))
    segments=title.split(' - ')
    if len(segments)>1 and len(segments[0].split())<=5 and 1<len(segments[0])<=48:
        if not re.search(r'\b(compatible|for|fits|replaces)\b',segments[0],re.I):
            add(BRAND if BRAND in row['fields'] else 'Manufacturer',segments[0],'title brand position',.966)
    if len(segments)>=3:
        last=segments[-1].strip()
        if len(last)<65 and COLOR_RE.search(last) and not re.search(r'\d|compatible|battery|print(?:er)?|cartridge',last,re.I):
            add(COLOR if COLOR in row['fields'] else 'Color',last,'named color variant',.977)
    for text in (title,desc):
        for m in re.finditer(r'(?i)(?<![\w.-])(?:\d{1,5}|twin|double|single|triple|six|two|four)[ -]?(?:pack|count|pcs|pieces|units)\b|\b\d+\s*(?:/|each per |per )(?:box|pack|case|carton)\b',text):
            add(PACK,m[0],'pack and count unit',.97)
        for m in re.finditer(r'(?i)\b(\d[\d,]*(?:\.\d+)?K?)\s*[- ]?\s*(?:pages?|sheets?\s+yield|high[- ]yield)',text):
            if re.search('ink|toner|yield|print cartridge',title+' '+desc,re.I):add(YIELD,m[1],'page yield unit',.965)
        for m in re.finditer(r'(?i)\b(?:manufacturer(?:.s)? (?:model|stock|part)(?: number)?|model(?: number)?|part no\.?|sku)\s*[:#=]\s*([A-Z\d][A-Z\d_./-]{2,25})',text):
            if not re.search(r'compatible|fits|accessory|replacement for',text[max(0,m.start()-45):m.start()],re.I):
                add(CODE if CODE in row['fields'] else 'Model Number',m[1].rstrip('.'),'explicit part label',.962)
        for m in re.finditer(r'(?i)\bUPC\s*[:#]?\s*(\d{12,14})\b',text):
            add('Retail UPC',m[1],'barcode label',.99)
        for m in re.finditer(r'(?i)\b(?:colou?r)\s*[:=]\s*([^.;,\n]{2,35})',text):
            if COLOR_RE.search(m[1]):add(COLOR if COLOR in row['fields'] else 'Color',m[1],'explicit color',.93)
        for m in re.finditer(r'(?i)\b(?:brand|manufacturer)\s*[:=]\s*([^.;,\n]{2,35})',text):
            add(BRAND if BRAND in row['fields'] else 'Manufacturer',m[1],'explicit brand',.94)
    # Compact catalog codes are proposals, not proof of identity.
    if CODE in row['fields']:
        for m in re.finditer(r'\b(?=[A-Z0-9-]*\d)(?=[A-Z0-9-]*[A-Z])[A-Z][A-Z0-9-]{3,14}\b',title):
            if re.search(r'-PACK|\b\d+D|[a-z]',m[0]) or re.search(r'(?:fits|compatible|for)\b',title[:m.start()],re.I):continue
            add(CODE,m[0],'code morphology',.59 if len(m[0])>=5 else .43)
    return pool

def alignment(row,k,value,quoted,roles,prob):
    if not quoted:return 'no_source'
    if not quoted['trusted']:return 'untrusted_context'
    if conflict(k,value):return 'wrong_property'
    context=' '.join(clean_text(row[s]) for s in SOURCES)
    s=norm(value)
    if k=='Flavor' and (re.search(r'\b(glass|vase|tea set|mug|bowl|goblet|plates?|flatware|tumbler|saucer|pitcher|paper cups?)\b',context,re.I)
        and not re.search(r'\bflavou?r(?:ed)?\b',context,re.I)):return 'non_food_context'
    if k in ('Width','Height','Depth','Length') and (not re.search(r'\d',s) or re.search(r'oz|lb|watt|volt|/pack',s)):return 'measurement_mismatch'
    if k in (BRAND,'Manufacturer') and re.search(r'^(?:compatible|select|fits|for)\b',s):return 'compatibility'
    if k in (CODE,'Part Number','Model Number') and not re.search(r'\d',value):return 'invalid_identifier'
    if k==CODE and ('-' in s and re.search(r'\b(pack|count|year|inch)\b',s)):return 'measurement_mismatch'
    if k in (CODE,'Part Number','Model Number'):
        txt=row[quoted['source']]
        left=txt[:quoted['start']].split(';')[-1][-60:]
        if re.search(r'\b(?:compatible|fits|works with|designed for)\b',left,re.I):return 'compatibility'
    if k=='Capacity' and re.search(r'pages?|shelf life|years?',s):return 'measurement_mismatch'
    if k==YIELD and not re.search(r'\d',value):return 'measurement_mismatch'
    if k==PACK and re.search(r'oz|inch|lb|years?|mah|pages?',s):return 'measurement_mismatch'
    if k==COLOR and not COLOR_RE.search(s) and prob<.75:return 'unclear_color'
    if k=='Stones Type' and re.search(r'(?:jewelers|authori[sz]ed retailer|diamonds on|diamond store)',row[quoted['source']][quoted['start']:quoted['end']+42],re.I):
        return 'retailer_context'
    if not roles and prob<.12:return 'uncorroborated'
    return 'supported'

def independent(row,k,c):
    """Re-derive evidence and type gates from source, without trusting a model or a stored verdict."""
    if not c:return False
    e=c['evidence']
    if not e or e['source'] not in SOURCES:return False
    source=row[e['source']]
    a,b=e['start'],e['end']
    if e['revision']!=sha(source) or not 0<=a<b<=len(source) or source[a:b]!=c['value'] or e['quote']!=c['value']:return False
    if clean_text(source)[a:b]!=c['value']:return False
    if k in (PACK,YIELD,COLOR,BRAND,CODE) and c['typed']>=.9:
        if not any(v==c['value'] or norm(v)==norm(c['value']) for v,_,p in typed(row)[k] if p>=.9):return False
    return alignment(row,k,c['value'],e,c['roles'],c['support'])=='supported'

FIELDS=(COLOR,BRAND,PACK,YIELD,CODE)

def raw_conf(c):
    s=max(c['support'],c['typed'])
    if c['sequence'] and c['rule']:s+=.035
    if c['typed']<.9:s-=.12*c['absent']
    if c['typed']<.9 and c['rule'] and not c['sequence'] and not c['typed']:s=min(s,.48)
    return round(min(.995,max(.01,s)),5)

def calibrate(score,curve):
    if not curve:return score
    return round(float(interpolate(score,curve['input'],curve['output'])),5)

class Consensus:
    def __init__(self,params):
        self.model=Rank(params)
        self.curve=params['curve']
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
            if f.get('rule') or not chosen or not (chosen['typed']>=.9 and chosen['confidence']>old['confidence']+.12):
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

EXCLUDED = re.compile(r'\b(?:no|not|never|without|excludes?|formerly|previously|old|prior|discontinued|used to|instead of|compatible with|fits|for use with|replacement for|works with|accessor(?:y|ies)|bonus|free sample|optional|packaging|theme|illustration|motif|sold separately|other variants?)\b', re.I)

def ownership(row,field,c):
    ev=c.get('evidence')
    if not ev:return 'no_source'
    text=row[ev['source']]
    left=re.split(r'[.;!?\n]|\b(?:now|current(?:ly)?|actual)\b',text[:ev['start']],flags=re.I)[-1]
    if EXCLUDED.search(left) or EXCLUDED.search(c['value']):return 'different_item_time_or_negation'
    right=text[ev['end']:ev['end']+48]
    if re.match(r'(?i)\s*(?:[- ]free\b|is not included\b|sold separately\b)',right):return 'negated'
    if field in ('Brand','Manufacturer','Flavor','Color','Color(s)') and re.search(r'\b\d+\s*(?:pack|oz|ml|kg|pages?)\b',c['value'],re.I):
        return 'quantity_is_not_property'
    if field=='Flavor' and re.search(r'(?i)\b(glass|goblet|tumbler|mug|bowl|vase)\b',row['input_title']):
        return 'non_food_context'
    if field=='Page Yield' and not re.fullmatch(r'[\d,]+(?:\.\d+)?[kK]?',c['value']):return 'invalid_yield'
    return None

def prepare(row,plan):
    plan['fields']={k:plan['fields'][k] for k in row['fields']}
    plan['revision']=sha(row)
    for k,f in plan['fields'].items():
        f['learned']=f['before']
        f['suggestion']=segment(row,k)
        f['title_only']=not row['input_description'].strip()
        for c in f['candidates']:
            if c['check']=='supported':
                c['check']=ownership(row,k,c) or 'supported'
        valid=[c for c in f['candidates'] if c['check']=='supported' and c['typed']>=.9 and independent(row,k,c)]
        best=max(valid,key=lambda c:c['typed'],default=None)
        f['rule']=best['value'] if best else None
        if best:
            # An explicit supported draft belongs to the evidence lock. No model can replace it.
            f['before']=best['value']
        if len({norm(c['value']) for c in valid})>1 and not contradiction(k,valid) and k not in ('Pack Quantity',):
            for c in f['candidates']:c['check']='competing_explicit_values'
            f['rule']=None
    return plan

class SelectedFields:
    def __init__(self,engine):self.engine=engine
    def extract(self,row):
        full={**row,'fields':SCHEMAS[row['category']]}
        return prepare(row,self.engine.extract(full))

def evaluate_input(row,plan,prior):
    """Check a submitted draft against role-verified source candidates independently of rank."""
    fields={}
    for k,f in plan['fields'].items():
        value=prior.get(k)
        candidates=f['candidates']
        accepted=next((c for c in candidates if value and norm(c['value'])==norm(value)
                       and c['check']=='supported' and independent(row,k,c) and not ownership(row,k,c)),None)
        collision=contradiction(k,candidates)
        protected=f['rule'] if not collision else None
        fields[k]=dict(rule=f['rule'],learned=f['learned'],draft=value,
            verdict=('conflict' if collision else 'missing' if not value else
                     'supported' if accepted and (not protected or norm(protected)==norm(value)) else 'unsupported'),
            protected=protected)
    return fields

def allowed(row,decision,checks):
    records=decision['records']
    if len(records)!=len(checks) or {r['field'] for r in records}!=set(checks):
        return False
    if 'values' in decision and decision['values']!={r['field']:r['value'] for r in records}:
        return False
    for r in records:
        k=r['field']
        v=r['value']
        lock=checks[k]['protected']
        if (lock and norm(v)!=norm(lock)) or (checks[k]['verdict']=='conflict' and v):
            return False
        if v:
            found=next((c for c in r['candidates'] if c['value']==v and r['evidence']==c['evidence']),None)
            if not found or found.get('check')!='supported' or ownership(row,k,found) or not independent(row,k,found):
                return False
    return True

def segment(row,k,first=False):
    """Economical suggestions. A title position alone never authorizes an export."""
    t=clean_text(row['input_title'])
    if k=='Color(s)':
        m=COLOR_RE.search(t)
        return m[0] if m else None
    if k!='Brand':return None
    m=re.match(r"[\w][\w’&.\'-]*",t)
    part=re.split(r"(?i)\s+(?:men['’]?s|women['’]?s|kids?['’]?s?|boys?['’]?s?|girls?['’]?s?|unisex|baby|adult|toddler)\b|[|,:;®™]|\s[-–]\s",t)[0].strip()
    return part if not first and 1<=len(part.split())<=3 else (m[0] if m else None)

def draft_fields(plan):
    # The validated positional baseline is a draft. It is never passed to a writer.
    return {k:f['rule'] or f['suggestion'] for k,f in plan['fields'].items()}

def review_proposals(plan,verified):
    """Return the review column only. No proposal is ever used to authorize staging."""
    result={}
    for k,f in plan['fields'].items():
        candidates=f.get('candidates',[])
        if contradiction(k,candidates) or any(c['check']=='competing_explicit_values' for c in candidates):
            result[k]=None
        elif f.get('title_only',True) and f['suggestion']:
            # Keep this independent of the source check. Disagreement is visible to the reviewer.
            result[k]=f['suggestion']
        else:
            result[k]=verified[k]
            if not result[k] and k not in ('Brand','Color(s)','Pack Quantity','Page Yield','Manufacturer Stock Number'):
                result[k]=next((c['value'] for c in candidates
                                if c['check']=='supported' and c['value']==f.get('learned')),None)
    return result

def finalize(row,plan,advice):
    original=choose(row,plan,advice)
    # Re-run the deterministic selection from frozen evidence, then audit independent offsets.
    if original!=choose(row,plan,advice):raise ValueError('Non-deterministic proposal')
    for r in original['records']:
        tx=r['history'][0]
        k=r['field']
        if tx['locked'] and norm(tx['after'])!=norm(tx['before']) and tx['outcome']!='escalate':
            old=next(c for c in r['candidates'] if norm(c['value'])==norm(tx['before']))
            replacement=next((c for c in r['candidates'] if c['value']==r['value']),None)
            if not replacement or replacement['typed']<.9 or replacement['confidence']<=old['confidence']+.12:
                raise ValueError('Insufficient override')
    verify(row,original)
    return original

# Portable inference for the release's CRFsuite and scikit-learn models.
# Run entirely inside the worker. No pickle deserialization or network in Python.
def interpolate(x,xs,ys):
    n=bisect.bisect_right(xs,x)
    if n==0:return ys[0]
    if n==len(xs):return ys[-1]
    return ys[n-1]+(ys[n]-ys[n-1])/(xs[n]-xs[n-1])*(x-xs[n-1])
class Rank:
    def __init__(self,p):
        self.engine=Engine()
        self.model=self
        self.vocab=p['vocab']
        self.trees=p['trees']
    def predict(self,rows):
        for row in rows:
            f={}
            for k,v in row.items():
                if isinstance(v,str):k,v=k+'='+v,1
                if k in self.vocab:f[self.vocab[k]]=struct.unpack('<f',struct.pack('<f',v))[0]
            a=b=0.
            for tree in self.trees:
                n=tree[0]
                while n[0]!=-1:
                    n=tree[n[2] if f.get(n[0],0.)<=n[1] else n[3]]
                a+=n[1]
                b+=n[2]
            yield a/len(self.trees),b/len(self.trees)

def scaled(a):
    total=sum(a)
    return [x/total for x in a]

class Tagger:
    def __init__(self,d):
        self.labels=d['labels']
        self.S=d['S']
        self.T=d['T']
        self.to=list(zip(*self.T))
        self.A=[[math.exp(w) for w in r] for r in self.T]
        self.AT=list(zip(*self.A))
    def tag(self,x):
        L=len(self.labels)
        s=[]
        for row in x:
            scores=[0.]*L
            for feature in row:
                for idx,w in self.S.get(feature,()):scores[idx]+=w
            s.append(scores)
        # Viterbi with deterministic tie breaking.
        v=s[0]
        back=[]
        for states in s[1:]:
            prev=[];step=[]
            for w,trans in zip(states,self.to):
                scores=[a+b for a,b in zip(v,trans)]
                best=max(scores)
                step.append(best+w)
                prev.append(scores.index(best))
            v=step
            back.append(prev)
        ids=[v.index(max(v))]
        for prev in reversed(back):ids.append(prev[ids[-1]])
        ids.reverse()
        # Forward/backward marginal probability of the selected tag at each token.
        weights=[[math.exp(w) for w in line] for line in s]
        forward=[scaled(weights[0])]
        for row in weights[1:]:
            f=forward[-1]
            forward.append(scaled([w*sum(a*b for a,b in zip(f,trans)) for w,trans in zip(row,self.AT)]))
        self.probs=[0.]*len(x)
        bwd=[1.]*L
        for t in reversed(range(len(x))):
            self.probs[t]=scaled([a*b for a,b in zip(forward[t],bwd)])[ids[t]]
            if t:
                q=[a*b for a,b in zip(weights[t],bwd)]
                bwd=scaled([sum(a*b for a,b in zip(q,trans)) for trans in self.A])
        return [self.labels[i] for i in ids]
    def marginal(self,tag,t):return self.probs[t]

loaded={}
def setup(fields,params):
    global SCHEMAS,engine
    SCHEMAS=json.loads(fields)
    engine=SelectedFields(Consensus(json.loads(params)))
def add_model(index,payload):
    info=json.loads(payload)
    lex=info['lex']
    loaded[list(SCHEMAS)[index]]=lex,dictionary(lex),Tagger(info)

def audit(data):
    cat=data['category']
    fields=data['fields']
    if not fields or len(set(fields))!=len(fields) or not set(fields)<=set(SCHEMAS[cat]):raise ValueError('Unknown fields')
    row=dict(id='browser',category=cat,input_title=data['title'].strip(),input_description=data['description'].strip(),fields=fields)
    if not row['input_title'] or len(row['input_title'])>400 or len(row['input_description'])>1600:raise ValueError('Listing size')
    if any((ord(c)<32 and c not in '\r\n\t') or c in '\x7f\u202e\u202d\u202c\u202a\u202b' for c in row['input_title']+row['input_description']):raise ValueError('Invalid control characters')
    plan=engine.extract(row)
    draft=draft_fields(plan)|data['claims']
    checks=evaluate_input(row,plan,draft)
    recheck=any(v['verdict']!='supported' for v in checks.values())
    if recheck:
        new=engine.extract(row)
        if new['revision']!=plan['revision']:raise ValueError('Source changed')
        plan=new
    decision=finalize(row,plan,{})
    if not allowed(row,decision,checks) or not verify(row,decision):raise ValueError('Safety check failed')
    after=evaluate_input(row,plan,decision['values'])
    complete=all(v['verdict']=='supported' for v in after.values())
    return dict(source=row,revision=plan['revision'],checks=checks,decision=decision,complete=complete,
                rechecked=recheck,after=after,published=False,mode='Browser preview')
def run(text):
    return json.dumps(audit(json.loads(text)),allow_nan=False)
