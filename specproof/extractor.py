"""Supervised, category-specific BIO sequence taggers and an independent dictionary baseline."""
import json
import re
import math
import time
from collections import defaultdict, Counter
from pathlib import Path
from .data import DATA, ROOT, read

MODEL_DIR=ROOT/'models'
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

def gold(row,pid,toks):
    text=row[SOURCES[pid]]
    starts={m.start():i for i,m in enumerate(toks)}
    ends={m.end():i+1 for i,m in enumerate(toks)}
    choices=[]
    for field,vs in row['target_scores'].items():
        for value,meta in vs.items():
            if value=='n/a' or pid not in meta['pid']:continue
            for m in re.finditer(re.escape(value),text,re.I):
                if m.start() in starts and m.end() in ends:
                    choices.append((-len(value),starts[m.start()],ends[m.end()],field))
    tags=['O']*len(toks)
    for _,a,b,k in sorted(choices):
        if all(tag=='O' for tag in tags[a:b]):
            tags[a:b]=['B:'+k]+['I:'+k]*(b-a-1)
    return tags

def train_category(rows,folder):
    import pycrfsuite
    cat=rows[0]['category']
    trainer=pycrfsuite.Trainer(verbose=False)
    lex=defaultdict(Counter)
    for row in rows:
        for field,vs in row['target_scores'].items():
            for v in vs:
                if v!='n/a':lex[field][norm(v)]+=1
        for pid,key in enumerate(SOURCES):
            ts,x=features(row[key],pid,row[SOURCES[1-pid]])
            if x:trainer.append(x,gold(row,pid,ts))
    trainer.set_params({'c1':0.1,'c2':0.12,'max_iterations':70,'feature.possible_transitions':True})
    trainer.train(str(folder/(cat+'.crf')))
    (folder/(cat+'.json')).write_text(json.dumps(lex,sort_keys=True),encoding='utf8')

def fit(rows,folder=MODEL_DIR):
    from concurrent.futures import ProcessPoolExecutor
    folder.mkdir(parents=True,exist_ok=True)
    groups=defaultdict(list)
    for r in rows:groups[r['category']].append(r)
    with ProcessPoolExecutor(max_workers=3) as pool:
        jobs=[pool.submit(train_category,g,folder) for g in groups.values()]
        for job in jobs:job.result()

# Standalone extraction rules. A unit found in a power rating cannot establish storage.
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
    def __init__(self,folder=MODEL_DIR):
        self.folder,self.loaded=folder,{}
    def load(self,cat):
        import pycrfsuite
        if cat not in self.loaded:
            lex=json.loads((self.folder/(cat+'.json')).read_text(encoding='utf8'))
            tagger=pycrfsuite.Tagger()
            tagger.open(str(self.folder/(cat+'.crf')))
            self.loaded[cat]=lex,dictionary(lex),tagger
        return self.loaded[cat]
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

if __name__=='__main__':
    fit(read(DATA/'train_large.jsonl'))
