"""Exercise the field-level safeguards and the public evidence contract."""
import json
import unittest
from pathlib import Path

from trust.pipeline import ownership, allowed, review_proposals
from trust.catalog import candidate
from benchmark.study import lock

def read(path):
    return json.loads(Path(path).read_bytes())

class ReleaseTests(unittest.TestCase):
    def test_context_rejections(self):
        for prefix in ('formerly ', 'for use with ', 'without ', 'compatible with ', 'optional ', 'theme '):
            with self.subTest(prefix=prefix):
                row={'input_title':prefix+'Blue'}
                c=dict(value='Blue',evidence=dict(source='input_title',start=len(prefix),end=len(prefix)+4))
                self.assertIsNotNone(ownership(row,'Color(s)',c))
    def test_nonfood(self):
        row={'input_title':'Rocks Glass Vanilla'}
        c=dict(value='Vanilla',evidence=dict(source='input_title',start=12,end=19))
        self.assertEqual(ownership(row,'Flavor',c),'non_food_context')
    def test_lock(self):
        for v in ('Black',None):
            self.assertFalse(allowed({},dict(records=[dict(field='Color',value=v)]),
                {'Color':dict(protected='Cyan',verdict='supported')}))
    def test_conflict(self):
        self.assertFalse(allowed({},dict(records=[dict(field='Color',value='Blue')]),
            {'Color':dict(protected=None,verdict='conflict')}))
    def test_role_separation(self):
        plan=dict(fields={'Brand':dict(rule=None,suggestion='Maybe')})
        self.assertEqual(review_proposals(plan,{'Brand':None}),{'Brand':'Maybe'})
        self.assertFalse(allowed({},dict(records=[dict(field='Brand',value='Maybe',candidates=[])]),
            {'Brand':dict(protected=None,verdict='missing')}))
    def test_required_evaluations(self):
        p=read('submission/evidence/demo-run.json')['products'][0]
        p['fields']=[c for c in p['fields'] if c['value']]
        p['source']['fields']=[c['field'] for c in p['fields']]
        self.assertIsNotNone(candidate(p)[1])
        for missing in ('postflight','regression'):
            p['review']={x:{'score':1} for x in ('preflight','postflight','regression') if x!=missing}
            self.assertIsNone(candidate(p)[1])
    def test_control(self):
        d=read('submission/evidence/correction.json')
        self.assertEqual([d['review'][k]['score'] for k in ['preflight','postflight','regression']],[0,1,1])
        self.assertEqual((d['duplicates'],d['commits'],d['catalog']['published']),(0,1,False))
        self.assertTrue({'interrupted','resume','complete'}<={r['step'] for r in d['events']})
    def test_freeze(self):
        d=read('benchmark/results.json')
        from benchmark.study import sha
        # Validate both the historical seal (including every original file hash) and the active code.
        manifest=read('benchmark/matched-lock.json')
        self.assertEqual(sha(Path('benchmark/results.json')),'a0229a5c2c1d41d71e07a346caa5206bffd1eb59fcd8b9f20db74fac24913241')
        self.assertEqual(sha(Path('benchmark/results.json')),manifest['historical_sha256'])
        self.assertEqual(lock(),manifest['files'])
        self.assertEqual(sha(Path('benchmark/compare.py')),manifest['script'])
        self.assertEqual(sha(Path('benchmark/matched.json')),manifest['summary'])
        for name,digest in manifest['reference_files'].items():
            self.assertEqual(sha(Path('engine/data')/name),digest)
        for f,digest in d['freeze']['files'].items():
            if f not in ('specproof/inference.py','specproof/workflow.py','engine/runtime.py','trust/pipeline.py'):
                self.assertEqual(manifest['files'][f],digest,f)
        for m in d['methods'].values():
            self.assertAlmostEqual(200*m['correct']/(m['known']+m['correct']+m['wrong']),m['f1'],places=2)
