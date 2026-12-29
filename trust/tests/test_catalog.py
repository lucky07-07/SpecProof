"""Independent release-gate checks. Operate on copies of a saved audit."""
import json, unittest
from pathlib import Path
from collections import Counter
from trust.catalog import candidate, catalog, guide
from trust.store import Conflict

def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))

class CatalogTest(unittest.TestCase):
    def setUp(self):
        p=read('submission/evidence/demo-run.json')['products'][0]
        self.assertIsNone(candidate(p)[1])
        # Exercise the pure per-row check with a smaller, complete requested set.
        p['fields']=[x for x in p['fields'] if x['value']]
        p['source']['fields']=[x['field'] for x in p['fields']]
        self.p=p

    def test_active(self):
        review,row=candidate(self.p)
        self.assertFalse(review['reasons'])
        self.assertEqual(set(row['attributes']),set(self.p['source']['fields']))
        self.assertEqual(row['commit'],self.p['journal'][-1]['link'])

    def test_stale_quote(self):
        ev=self.p['fields'][0]['detail']['evidence']
        self.p['source'][ev['source']]+=' later version'
        self.assertIsNone(candidate(self.p)[1])

    def test_unsupported(self):
        self.p['fields'][0]['value']='unsubstantiated change'
        self.assertIsNone(candidate(self.p)[1])

    def test_approval_is_not_evidence(self):
        self.p['assessments']['grounding']={'score':1,'status':'measured'}
        self.p['fields'][0]['status']='conflict'
        self.assertIsNone(candidate(self.p,True)[1])

    def test_missing_grade(self):
        self.p['assessments'].pop('grounding',None)
        self.assertIsNone(candidate(self.p,True)[1])
        self.assertIsNotNone(candidate(self.p)[1])

    def test_withdrawal(self):
        self.p['withdrawn']=True
        self.assertIsNone(candidate(self.p)[1])

    def test_no_historical_feed(self):
        with self.assertRaises(Conflict):catalog(None,'natural')

    def test_archive(self):
        g=guide()
        self.assertIn(g['flavor']['previous_version'],g['title'])
        self.assertFalse(g['flavor']['value'])
        self.assertEqual(g['stock']['detail']['evidence']['quote'],g['stock']['value'])
        self.assertIn(g['protected']['detail']['history'][0]['after'],g['protected']['reference'].split(' | '))
        self.assertEqual(g['protected']['result'],'match')

    def test_field_accounting(self):
        fields=read('transfer/fields.json')
        d=read('transfer/scores.json')
        self.assertEqual(len({(x['id'],x['field']) for x in fields}),d['projected_fields'])
        self.assertEqual(len({x['id'] for x in fields}),d['products'])
        for name,m in d['methods'].items():
            c=Counter(x[name] for x in fields)
            for key in ('match','wrong','miss','extra','blank'):
                self.assertEqual(c[key],m[key])
            self.assertAlmostEqual(2*c['match']/(2*(c['match']+c['wrong'])+c['miss']+c['extra']),m['f1'])
            self.assertAlmostEqual((c['match']+c['blank'])/len(fields),m['accuracy'])
            self.assertEqual(sum(x[name]!='match' and x['specproof']=='match' for x in fields),m['gained_by_specproof'])
            self.assertEqual(sum(x[name]=='match' and x['specproof']!='match' for x in fields),m['lost_by_specproof'])
        self.assertEqual(sum(x['advice_changed'] for x in fields),d['advice_changed'])
