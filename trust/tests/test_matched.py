"""Verify the boundary between review-only hints and the catalog writer."""
import json
import unittest
from pathlib import Path
from trust.pipeline import review_proposals, allowed, segment
from benchmark.compare import score

class MatchedTests(unittest.TestCase):
    def test_paired_intervals_reproduce(self):
        from benchmark.paired import report
        result=report()
        self.assertEqual(result,json.loads(Path('benchmark/paired.json').read_bytes()))
        scored=json.loads(Path('benchmark/matched.json').read_bytes())
        for split,comparisons in result['cohorts'].items():
            scores=scored[split]['methods']
            for r in comparisons:
                a,b=scores[r['method']],scores[r['comparator']]
                self.assertEqual(r['gained']-r['lost'],a['correct']-b['correct'])
                self.assertAlmostEqual(r['delta_f1_pp'],a['f1']-b['f1'],delta=.011)

    def test_comparison_recounts(self):
        summary=json.loads(Path('benchmark/matched.json').read_bytes())
        with Path('benchmark/matched-fields.jsonl').open() as file:
            values=[json.loads(line) for line in file]
        for split,body in summary.items():
            rows=[r for r in values if r['split']==split]
            self.assertEqual(len(rows),body['fields'])
            self.assertEqual(len({(x['row'],x['field']) for x in rows}),len(rows))
            self.assertEqual(len({x['row'] for x in rows}),body['products'])
            for key,metrics in body['methods'].items():
                for k,v in score([r['outcomes'][key] for r in rows]).items():
                    self.assertEqual(v,metrics[k],(split,key,k))
        self.assertEqual(summary['natural']['methods']['consensus']['f1'],97.39)
        stress=summary['challenge']['methods']
        self.assertEqual([stress[m]['absent_fills'] for m in ('qwen','checked','guarded')],[38,1,1])
        self.assertEqual(summary['titles']['methods']['checked']['unlabeled_fills'],7)

    def test_multitoken_hint_never_writes(self):
        row=dict(input_title='Lemon Tree - copper',input_description='')
        f=dict(title_only=True,suggestion=segment(row,'Brand'),candidates=[],rule=None)
        values={'Brand':None}
        self.assertEqual(review_proposals({'fields':{'Brand':f}},values)['Brand'],'Lemon Tree')
        self.assertIsNone(values['Brand'])
        self.assertFalse(allowed(row,dict(records=[],values=values),{'Brand':{}}))

    def test_no_conflict_or_unverified_quantity_fallback(self):
        one=dict(value='3-Pack',typed=.99,normalized='3-pack',check='supported')
        two=dict(one,value='8-Pack',normalized='8-pack')
        f=dict(suggestion='3-Pack',learned='3-Pack',title_only=True,candidates=[one,two])
        check=lambda:review_proposals({'fields':{'Pack Quantity':f}},{'Pack Quantity':None})
        self.assertIsNone(check()['Pack Quantity'])
        f.update(title_only=False,candidates=[one])
        self.assertIsNone(check()['Pack Quantity'])

    def test_duplicate_and_mutated_payload_blocked(self):
        r=dict(field='Color',value=None)
        c={'Color':dict(protected=None,verdict='missing')}
        self.assertFalse(allowed({},dict(values={'Color':'Blue'},records=[r]),c))
        self.assertFalse(allowed({},dict(values={'Color':None},records=[r,r]),c))
