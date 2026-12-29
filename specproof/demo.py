"""Replay recorded training drafts for an offline kill-and-resume test. No test labels."""
import json
from .data import DATA,RUN,read,strip
from .observe import Monitor
from .workflow import Catalog,Workflow
def main():
    rows={r["id"]:strip(r) for r in read(DATA/"train.jsonl")}
    captures=read(DATA/'pilot.jsonl')
    store=Catalog(RUN/'demo.sqlite')
    monitor=Monitor()
    try:
        worker=Workflow(store,monitor)
        job=store.create([rows[x['id']] for x in captures],'pilot replay')
        for x in captures:
            store.write('UPDATE items SET draft=?,review=? WHERE job=? AND id=?',json.dumps(x['draft']),json.dumps(x['review']),job,str(x['id']))
        worker.run(job,kill_after='stage')
        info=store.info(job)
        print(json.dumps(info),flush=True)
        assert info['count']==len(captures) and info['state']=='done'
        assert any(e['step']=='resume' for e in info['events'])
        raw=store.rows('SELECT decision FROM items WHERE job=?',job)
        for r in raw:
            for claim in json.loads(r['decision'])['records']:
                if claim['draft_issue']:print(claim['field'],claim['draft_issue'],claim['action'])
    finally:monitor.close()
if __name__=='__main__':main()
