"""Resolve the source, property and value separately. Keep rejected drafts in the audit."""
import re,time
from .extractor import Engine, MODEL_DIR, norm, SOURCES
from .rank import ranked

SELLER=re.compile(r'(?:\b(?:is|as)\s+(?:an?\s+)?(?:authorized|official|exclusive)\s+(?:retailer|dealer|seller|distributor)|\bour (?:jewelry |retail )?store\b|\b(?:sold|shipped) by\b|\bvisit (?:our|us)\b)',re.I)
def mask(text):
    # Preserve offsets. Test a counterfactual listing with retailer boilerplate removed.
    out=list(text)
    for m in re.finditer(r'[^.!?\n]+(?:[.!?]|$)',text):
        if SELLER.search(m[0]):
            out[m.start():m.end()]=' '*len(m[0])
    return ''.join(out)

def locate(row,v):
    if not norm(v):return None
    pattern=r'\s+'.join(re.escape(t) for t in v.split())
    for key in SOURCES:
        for m in re.finditer(pattern,row[key],re.I):
            a,b=m.span()
            return {'source':key,'start':a,'end':b,'quote':row[key][a:b]}
    return None

def clean(v):
    if norm(v) in ('','n/a','null','unknown','not specified'):return None
    return v.strip()

def candidates(row,model):
    raw={k:clean(v) for k,v in model['draft']['values'].items()}
    literal={k:v if locate(row,v) else None for k,v in raw.items()}
    direct={k:v if model['review']['values'].get(k)=='DIRECT' else None for k,v in raw.items()}
    return raw,literal,direct

def conflict(k,v):
    s=norm(v)
    # Physical dimension, sheet finish and steel grade do not establish the proposed property.
    if k in ('Color','Color(s)') and re.fullmatch(r'(glossy|matte|satin|stainless steel|brushed|polished)',s):return 'The passage gives a finish or material, without specifying a color.'
    if k=='Capacity' and re.search(r'\d\s*["\']?\s*[x×]\s*\d',s):return 'These numbers describe dimensions. Capacity is unconfirmed.'
    if k=='Retail UPC' and not re.fullmatch(r'\d{12,14}',s):return 'The proposed barcode does not have a supported length.'
    if k=='Stones Type' and re.search(r'\b(?:cut|shaped|setting|prong)\b',s):return 'A cut or setting does not establish the stone material.'
    return None

def decide(row,masked,k,draft,verdict,pool,spans,rule,lex):
    source=locate(masked,draft)
    veto=conflict(k,draft) if draft else None
    if draft and not source:
        veto=('The value only appears in seller or store text.' if locate(row,draft)
              else 'The draft value is missing from the source.')
    direct=bool(draft and source and not veto and verdict=='DIRECT')
    viable=[]
    for c in pool:
        v=c['value']
        if not locate(masked,v) or conflict(k,v):continue
        same=norm(v)==norm(draft)
        q=c['support']
        risk=c['absent']
        bonus=.19 if direct and same else (.05 if same else 0)
        if same and verdict in ('OTHER_PROPERTY','OTHER_ENTITY') and q<.6:bonus-=.13
        if risk>(.57 if direct and same else .36):continue
        if q+bonus>=.32 or (risk<.13 and q>=.17):
            viable.append((q+bonus,v,c))
    viable.sort(key=lambda x:-x[0])
    selected=None
    if viable:
        _,selected,_=viable[0]
        reason='The trained extractor matched the value to this property in the source.'
        if direct and norm(draft)==norm(selected):reason='The draft, role review and independent extraction agree.'
        elif draft and norm(draft)!=norm(selected):reason='A different source span has stronger evidence for this property.'
    elif direct and (k in ('Product Type','Manufacturer','Brand','Model Number','Part Number','Manufacturer Stock Number')
                     or (lex.get(norm(draft),0)>=3 and norm(rule)==norm(draft))):
        selected=draft
        reason='The reviewer linked this source phrase to the item and its property.'
    else:
        reason=veto or ('The reviewer could not link this claim to the item.' if draft and not direct
                 else 'Evidence is too weak to publish this value.' if draft or pool else 'No value identified.')
    evidence=locate(masked,selected)
    if evidence:
        # A blanked interval must never become a fabricated continuous quote.
        a,b=evidence['start'],evidence['end']
        if row[evidence['source']][a:b]!=evidence['quote']:
            evidence=None
            reason='The match crossed a removed retailer passage.'
    value=evidence['quote'] if evidence else None
    action=('retained' if norm(value)==norm(draft) else 'corrected' if draft else 'recovered') if value else ('withheld' if draft else 'blank')
    return dict(field=k,draft=draft,review=verdict or 'NO_CLAIM',action=action,value=value,reason=reason,
        evidence=evidence,draft_evidence=locate(row,draft),draft_issue=veto,alternatives=pool,sequence_spans=spans,rule=rule)

class Resolver:
    def __init__(self):
        import joblib
        self.engine=Engine()
        self.model=joblib.load(MODEL_DIR/'rank.joblib')
    def resolve(self,row,model):
        start=time.perf_counter()
        raw,literal,direct=candidates(row,model)
        after_llm=time.perf_counter()
        rules,spans,lex=self.engine.scan(row)
        scanned=time.perf_counter()
        crf={k:vs[0]['value'] if vs else None for k,vs in spans.items()}
        pool=ranked(self.model,row,spans,rules,lex)
        rerank={k:vs[0]['value'] if vs and vs[0]['support']>=.4 else None for k,vs in pool.items()}
        ranked_at=time.perf_counter()
        masked={**row,**{s:mask(row[s]) for s in SOURCES}}
        records=[decide(row,masked,k,raw[k],model['review']['values'].get(k),pool[k],spans[k],rules[k],lex[k]) for k in row['fields']]
        out={r['field']:r['value'] for r in records}
        predictions=dict(rules=rules,sequence=crf,reranked=rerank,qwen=raw,literal=literal,review=direct,specproof=out)
        return dict(predictions=predictions,records=records,
          times=dict(literal_ms=1000*(after_llm-start),rules_ms=self.engine.rule_time,extract_ms=1000*(scanned-after_llm),rank_ms=1000*(ranked_at-scanned),resolve_ms=1000*(time.perf_counter()-ranked_at)))

def verify(row,decisions):
    """Replay offset checks against the original offer. This gate proves provenance only."""
    fields=row['fields']
    records=decisions['records']
    if sorted(r['field'] for r in records)!=sorted(fields):raise ValueError('Field set changed')
    output=decisions['predictions']['specproof']
    if set(output)!=set(fields):raise ValueError('Invalid output keys')
    for r in records:
        v=r['value']
        if output[r['field']]!=v:raise ValueError('Record mismatch')
        if v is None:continue
        e=r['evidence']
        if not e or e['source'] not in SOURCES:raise ValueError('Missing source')
        text=row[e['source']]
        a,b=e['start'],e['end']
        if not 0<=a<b<=len(text) or v!=text[a:b] or v!=e['quote'] or mask(text)[a:b]!=v:
            raise ValueError('Evidence changed')
        if conflict(r['field'],v):raise ValueError('Role conflict')
    return sum(v is not None for v in output.values())
