"""Generate independent, typed evidence and test what a quoted span describes."""
import re,unicodedata
from collections import defaultdict
from specproof.extractor import norm,SOURCES
from specproof.policy import mask, conflict
from specproof.inference import sha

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
