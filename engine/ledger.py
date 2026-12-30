"""Append-only, source-bound decisions with verifiable chain order and atomic staging."""
from contextlib import closing
import hashlib,json,time
from specproof.inference import sha
from specproof.workflow import Catalog,enc
from .consensus import verify,choose,norm

class Ledger(Catalog):
    def __init__(self,path):
        super().__init__(path)
        with closing(self.db()) as db,db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS journal(seq INTEGER PRIMARY KEY,job TEXT,id TEXT,kind TEXT,at REAL,body TEXT,prev TEXT,link TEXT,UNIQUE(job,id,kind));
            CREATE TRIGGER IF NOT EXISTS immutable_update BEFORE UPDATE ON journal BEGIN SELECT RAISE(ABORT,'append only'); END;
            CREATE TRIGGER IF NOT EXISTS immutable_delete BEFORE DELETE ON journal BEGIN SELECT RAISE(ABORT,'append only'); END;
            """)
    def append(self,db,job,key,kind,doc):
        previous=db.execute("SELECT * FROM journal WHERE job=? AND id=? AND kind=?",(job,key,kind)).fetchone()
        if previous:
            if json.loads(previous['body'])!=doc:raise ValueError('Conflicting retry')
            return previous['link']
        prior=db.execute('SELECT link FROM journal WHERE job=? AND id=? ORDER BY seq DESC LIMIT 1',(job,key)).fetchone()
        prev=prior[0] if prior else ''
        now=time.time()
        digest=sha([job,key,kind,now,prev,doc])
        db.execute('INSERT INTO journal(job,id,kind,at,body,prev,link) VALUES(?,?,?,?,?,?,?)',(job,key,kind,now,enc(doc),prev,digest))
        return digest
    def commit(self,job,row,decision):
        key=str(row['id'])
        values=decision['values']
        verify(row,decision)
        with closing(self.db()) as db,db:
            db.execute('BEGIN IMMEDIATE')
            existing=db.execute('SELECT source FROM items WHERE job=? AND id=?',(job,key)).fetchone()
            if not existing or sha(json.loads(existing[0]))!=sha(row):raise ValueError('Revision changed')
            self.append(db,job,key,'plan',dict(revision=sha(row),before={c['field']:c['history'][0]['before'] for c in decision['records']}))
            self.append(db,job,key,'decide',decision)
            db.execute('INSERT OR IGNORE INTO staged VALUES(?,?,?,?)',(job,key,sha(row),enc(values)))
            actual=db.execute('SELECT * FROM staged WHERE job=? AND id=?',(job,key)).fetchone()
            if actual['revision']!=sha(row) or json.loads(actual['fields'])!=values:raise ValueError('Replay mismatch')
            return self.append(db,job,key,'commit',dict(values=values,revision=sha(row)))
    def withdraw(self,job,key,reason):
        """Revoke the entire revision by a compensating entry. Historical values remain readable."""
        key=str(key)
        with closing(self.db()) as db,db:
            db.execute('BEGIN IMMEDIATE')
            if not db.execute("SELECT 1 FROM journal WHERE job=? AND id=? AND kind='commit'",(job,key)).fetchone():
                raise ValueError('Uncommitted revision')
            return self.append(db,job,key,'withdraw',dict(reason=reason))
    def replay(self,job,row):
        key=str(row['id'])
        log=self.rows('SELECT * FROM journal WHERE job=? AND id=? ORDER BY seq',job,key)
        prev=''
        if [x['kind'] for x in log] not in (['plan','decide','commit'],['plan','decide','commit','withdraw']):raise ValueError('Incomplete journal')
        for r in log:
            doc=json.loads(r['body'])
            if prev!=r['prev'] or sha([job,key,r['kind'],r['at'],prev,doc])!=r['link']:raise ValueError('Broken journal')
            prev=r['link']
        if json.loads(log[0]['body'])['revision']!=sha(row):raise ValueError('Stale revision')
        decision=json.loads(log[1]['body'])
        verify(row,decision)
        expected=json.loads(log[2]['body'])['values']
        if expected!=decision['values']:raise ValueError('Inconsistent result')
        if log[-1]['kind']=='withdraw':return None
        return self.readback(job,row,expected)
def finalize(row,plan,advice):
    original=choose(row,plan,advice)
    # Re-run the deterministic selection from frozen evidence, then audit independent offsets.
    if original!=choose(row,plan,advice):raise ValueError('Non-deterministic proposal')
    for r in original['records']:
        tx=r['history'][0]
        k=r['field']
        if tx['locked'] and norm(tx['after'])!=norm(tx['before']) and tx['outcome']!='escalate':
            old=next(c for c in r['candidates'] if norm(c['value'])==norm(tx['before']))
            replacement=next((c for c in r['candidates'] if c['value']==r['value']),None)
            if not replacement or replacement['typed']<.9 or replacement['confidence']<=old['confidence']+.12:
                raise ValueError('Insufficient override')
    verify(row,original)
    return original
