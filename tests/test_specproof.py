import copy,json,unittest,tempfile
from pathlib import Path
from specproof.data import DATA,read,strip
from specproof.inference import generation,review_request
from specproof.policy import locate,mask,conflict,verify,Resolver
from specproof.workflow import Catalog
from specproof.benchmark import classify,compare,METHODS
from specproof.server import validate

class Tests(unittest.TestCase):
    def test_role(self):
        text='A round stone. Topaz House is an authorized retailer of the brand.'
        self.assertNotIn('Topaz',mask(text))
        self.assertEqual(len(text),len(mask(text)))
        self.assertIn('Topaz',mask('Material: Topaz.'))
        self.assertTrue(conflict('Color(s)','Glossy'))
        self.assertTrue(conflict('Capacity','5 x 10'))
    def test_scorer(self):
        self.assertEqual(classify('XY',{'n/a':1}),'unsupported')
        self.assertEqual(classify(None,{'n/a':1}),'blank')
        self.assertEqual(classify(' Blue ',{'t':'t','blue':1}),'match')
        self.assertEqual(classify('10',{'10/Pack':1}),'different')
        self.assertEqual(classify(None,{'10':1}),'missed')
    def test_unchanged_totals_hide_losses(self):
        target={1:{'category':'a','target_scores':{'k':{'blue':1},'j':{'up':1},'m':{'n/a':1}}}}
        vals={k:dict(k='blue',j=None,m='made up') for k in METHODS}
        vals['specproof']=dict(k=None,j='up',m=None)
        times=dict(draft_ms=0,review_ms=0,rules_ms=0,literal_ms=0,extract_ms=0,rank_ms=0,resolve_ms=0)
        scored,_=compare([dict(id=1,predictions=vals,times=times)],target)
        self.assertEqual(scored['qwen']['paired']['lost'],1)
        self.assertEqual(scored['qwen']['paired']['gained'],1)
        self.assertEqual(scored['qwen']['paired']['absence_delta_ci'],[-1,-1])
        with self.assertRaises(ValueError):compare([],target)
    def test_no_labels_in_prompt(self):
        row=strip(read(DATA/'train.jsonl')[0])
        for req in (generation(row),review_request(row,{})):
            self.assertNotIn('target_scores',json.dumps(req))
            self.assertNotIn('cluster_id',json.dumps(req))
    def test_staging(self):
        with tempfile.TemporaryDirectory() as d:
            db=Catalog(Path(d)/'db')
            r=dict(id=22,title='a')
            j=db.create([r],'test')
            db.stage(j,r,{'k':1})
            db.stage(j,r,{'k':1})
            self.assertEqual(db.info(j)['count'],1)
            with self.assertRaises(ValueError):db.stage(j,r,{'k':2})
            with self.assertRaises(ValueError):db.stage(j,dict(r,title='b'),{'k':1})
    def test_invalid_input(self):
        row=dict(category='X',id='test',input_title='A')
        self.assertEqual(validate({'rows':[row]},{'X':['Name']})[0]['id'],'test')
        for rows in ([],[row,row],[dict(row,id='../input')],[dict(row,category='Y')],[dict(row,input_title='')]):
            with self.assertRaises(ValueError):validate({'rows':rows},{'X':['Name']})
    def test_real_pilot(self):
        row=next(strip(r) for r in read(DATA/'train.jsonl') if r['id']==5555891)
        draft=next(r for r in read(DATA/'pilot.jsonl') if r['id']==row['id'])
        result=Resolver().resolve(row,draft)
        self.assertTrue(verify(row,result))
        self.assertEqual(result['predictions']['qwen']['Stones Type'],'Diamonds')
        self.assertIsNone(result['predictions']['specproof']['Stones Type'])
        rec=next(x for x in result['records'] if x['evidence'])
        rec['evidence']['end']+=1
        with self.assertRaises(ValueError):verify(row,result)

if __name__=='__main__':unittest.main()
