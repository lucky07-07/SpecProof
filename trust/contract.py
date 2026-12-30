"""The domain adapter exposes only fields supported by the research engine."""
import json
from pathlib import Path
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator
from typing_extensions import Annotated

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SCHEMAS = json.loads((ROOT/'data/fields.json').read_text())
VERSION=json.loads((ROOT/'package.json').read_text())['version']
REPORTS = ROOT/'engine/reports'
SPLITS = {'natural':'Natural listings','challenge':'Stress tests','retrospective':'WDC archive'}
Id = Annotated[str, StringConstraints(pattern=r'^[A-Za-z0-9_.-]{1,60}$')]
Plain = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=250, pattern=r'^[^\x00-\x1f\x7f]+$')]

class Strict(BaseModel):
    model_config=ConfigDict(extra='forbid', strict=True, str_strip_whitespace=True)

class Product(Strict):
    id: Id
    category: str = 'Office Products'
    input_title: str = Field(min_length=1,max_length=400)
    input_description: str = Field(default='',max_length=1600)
    fields: list[str] | None = Field(default=None,min_length=1,max_length=24)
    claims: dict[str,Plain|None] = Field(default_factory=dict,max_length=24)

    @model_validator(mode='after')
    def valid(self):
        if self.category not in SCHEMAS:
            raise ValueError('Unknown product category')
        if self.fields is None:
            self.fields=SCHEMAS[self.category].copy()
        if len(set(self.fields))!=len(self.fields) or not set(self.fields)<=set(SCHEMAS[self.category]):
            raise ValueError('Select unique fields supported by this category')
        if not set(self.claims)<=set(self.fields):
            raise ValueError('Submitted claims must use selected fields')
        if any((ord(c)<32 and c not in '\r\n\t') or c in '\x7f\u202e\u202d\u202c\u202a\u202b' for c in self.input_title+self.input_description):
            raise ValueError('Unsupported control characters')
        return self

    def source(self):
        return self.model_dump(exclude={'claims'})

class Request(Strict):
    name: Plain = 'Playground'
    rows: list[Product] = Field(min_length=1,max_length=25)
    model: Literal['local'] = 'local'
    hosted: bool = False
    interrupt_after_stage: bool = False
    @model_validator(mode='after')
    def unique(self):
        if len({r.id for r in self.rows})!=len(self.rows):
            raise ValueError('IDs must be unique within a run')
        if len(self.name)>64:
            raise ValueError('Run name is limited to 64 characters')
        return self

class Withdrawal(Strict):
    reason: Plain

class Login(Strict):
    key: str = Field(min_length=1,max_length=256)

def openapi():
    schemas={}
    for cls in (Product,Request,Withdrawal,Login):
        obj=cls.model_json_schema(ref_template='#/components/schemas/{model}')
        schemas.update(obj.pop('$defs',{}))
        schemas[cls.__name__]=obj
    text={'type':'string'}
    nullable={'type':['string','null']}
    values={'type':'object','additionalProperties':nullable}
    def ref(name):return {'$ref':'#/components/schemas/'+name}
    def array(items):return {'type':'array','items':items}
    def obj(**properties):return {'type':'object','properties':properties}
    schemas.update(
        Error=obj(error=text,status={'type':'integer'}),
        Submission=obj(id=text,created={'type':'boolean'},state=text),
        Event=obj(at={'type':'number'},step=text,detail=text),
        Evidence=obj(quote=text,source=text,source_id=text,start={'type':'integer'},end={'type':'integer'},revision=text,trusted={'type':'boolean'}),
        Correction=obj(before=nullable,proposed=nullable,preflight=nullable,after=nullable,outcome=text,locked={'type':'boolean'},reason=text),
        Decision=obj(field=text,value=nullable,evidence={'anyOf':[ref('Evidence'),{'type':'null'}]},confidence={'type':['number','null']},
                   status=text,provenance=array(text),history=array(ref('Correction')),candidates=array(obj()),conflicts=array(obj()),reason=text),
        Claim=obj(field=text,original=nullable,original_source=text,original_check=text,value=nullable,status=text,
                  changed={'type':'boolean'},detail=ref('Decision'),reason=text),
        ProductAudit=obj(id=text,title=text,source=obj(),fields=array(ref('Claim')),assessments=obj(),journal=array(obj()),withdrawn={'type':'boolean'}),
        Run=obj(id=text,name=text,state=text,mode=text,model=text,created={'type':'number'},finished={'type':['number','null']},
                trace=nullable,receipt=nullable,completed=array(text),events=array(ref('Event')),duplicates={'type':'integer'}),
        Results=obj(id=text,mode=text,selection={'enum':['source_checked','reference_filtered']},products=array(obj(id=text,values=values)),held=array(text)),
        Audit=obj(run=ref('Run'),products=array(ref('ProductAudit'))),
        ClaimList=obj(id=text,products=array(obj(id=text,fields=array(ref('Claim'))))),
        Runs=obj(runs=array(ref('Run'))),
        Baseline=obj(engine=text,products=array(obj(id=text,values=values,timing=obj()))))
    routes={}
    def add(path,summary,body=None,code=200,auth=True):
        item={'summary':summary,'security':[{'apiKey':[]}] if auth else [],
              'responses':{str(code):{'description':'Successful request','content':{'application/json':{'schema':{'type':'object'}}}},
              'default':{'description':'JSON error with error and status fields'}}}
        if body:item['requestBody']={'required':True,'content':{'application/json':{'schema':{'$ref':'#/components/schemas/'+body}}}}
        args=[{'name':x[1:-1],'in':'path','required':True,'schema':{'type':'string'}} for x in path.split('/') if x.startswith('{')]
        if path=='/api/runs' and body:
            args.append({'name':'Idempotency-Key','in':'header','required':True,'schema':{'type':'string','pattern':'^[A-Za-z0-9_.-]{8,100}$'}})
        if args:item['parameters']=args
        method='post' if body or path.endswith(('/interrupt','/retry','/trace')) else 'get'
        name={'/api/runs':'Submission' if body else 'Runs','/api/baseline':'Baseline','/api/runs/{run}':'Run',
              '/api/runs/{run}/outputs':'Results','/api/runs/{run}/claims':'ClaimList',
              '/api/runs/{run}/audit':'Audit','/api/runs/{run}/products/{sku}':'ProductAudit'}.get(path)
        if name:item['responses'][str(code)]['content']['application/json']['schema']=ref(name)
        item['responses']['default']['content']={'application/json':{'schema':ref('Error')}}
        routes.setdefault(path,{})[method]=item
    add('/healthz','Process health',auth=False)
    add('/readyz','Required dependencies',auth=False)
    add('/api/config','Available fields and capabilities')
    add('/api/runs/{run}/feed','Download active, complete products with source evidence only')
    add('/api/transfer','Frozen OA-Mine external evaluation')
    add('/api/benchmark','Frozen independent evaluation and paired confidence intervals')
    add('/api/guide','Recorded demonstration evidence and hosted receipts')
    add('/api/runs/{run}/catalog','Live only. Ready catalog rows, required-field checks and hold reasons')
    add('/api/baseline','Preview local learned extraction','Request')
    add('/api/runs','List live and recorded runs')
    add('/api/runs','Verify product evidence and optional prior claims','Request',202)
    for suffix,desc in [('', 'State, checkpoint, and event history'),('/claims','Field decisions and per-product evidence summaries'),
        ('/outputs','Source-checked live values or reference-filtered study matches. Use audit for all predictions.'),('/audit','Full evidence, model votes, and correction history'),
        ('/products/{sku}','Inspect one product'),('/interrupt','Stop the current Omega process for automatic recovery'),
        ('/trace','Check the hosted trace ID with configured FI credentials'),('/retry','Retry an interrupted or failed job')]:
        add('/api/runs/{run}'+suffix,desc)
    add('/api/runs/{run}/products/{sku}/withdraw','Withdraw one committed product, preserving history','Withdrawal')
    add('/api/research/{split}','Recorded score tables and comparisons')
    return {'openapi':'3.1.0','info':{'title':'SpecProof API','version':VERSION},
            'paths':routes,'components':{'securitySchemes':{'apiKey':{'type':'http','scheme':'bearer'}},'schemas':schemas}}
