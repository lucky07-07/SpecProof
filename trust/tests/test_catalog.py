"""Independent release-gate checks. Operate on copies of a saved audit."""
import json, unittest
from pathlib import Path
from collections import Counter
from unittest.mock import patch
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
        assert row is not None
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

    def test_live_export_requires_complete_measured_review(self):
        run=dict(state='done',verified_items=1,total=1,duplicates=0,hosted=False)
        with patch('trust.catalog.status',return_value=run), patch('trust.catalog.products',return_value=[self.p]):
            for missing in ('preflight','postflight','regression',None):
                self.p['review']={k:dict(score=int(k!='preflight'),status='measured')
                                  for k in ('preflight','postflight','regression') if k!=missing}
                with self.subTest(missing=missing):
                    ready=catalog(None,'live')['ready']
                    assert isinstance(ready,list)
                    self.assertEqual(len(ready),int(missing is None))
            self.p['review']['postflight']['status']='error'
            self.assertFalse(catalog(None,'live')['ready'])
            self.p['review']={}
            self.assertFalse(catalog(None,'live')['ready'])

    def test_incomplete_quote_or_failed_measurement_holds_item(self):
        self.p['assessments']['readback']['status']='error'
        self.assertIsNone(candidate(self.p)[1])
        self.p['assessments']['readback']['status']='measured'
        del self.p['fields'][0]['detail']['evidence']['end']
        self.assertIsNone(candidate(self.p)[1])

    def test_guide_links_each_hosted_repeat_to_its_own_receipt(self):
        g=guide()
        receipts=g['receipts']
        self.assertEqual(len({r['trace'] for r in receipts}),3)
        self.assertEqual(g['control']['trace'],receipts[-1]['trace'])
        for item in receipts:
            actual=read('submission/evidence/'+item['name']+'.json')
            self.assertEqual(item['trace'],actual['trace'])
            self.assertEqual(item['revision'],actual['catalog']['ready'][0]['source_revision'])
            self.assertEqual(item['before'],actual['review']['before_grounding']['score'])
            self.assertEqual(item['after'],actual['after']['grounding']['score'])
            self.assertEqual((item['commits'],item['duplicates']),(1,0))
        self.assertEqual(len({r['revision'] for r in receipts}),1)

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
