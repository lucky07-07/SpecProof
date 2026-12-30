"""One production policy. Research comparators cannot stage a revision."""
import re
from specproof.inference import sha
from engine.evidence import clean_text, independent, norm
from engine.consensus import contradiction
from .contract import SCHEMAS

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
    from engine.evidence import COLOR_RE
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
