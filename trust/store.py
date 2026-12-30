"""One transaction for idempotency, immutable input and queue insertion."""
import json, time, secrets, sqlite3
from contextlib import closing
from engine.ledger import Ledger
from specproof.workflow import enc
from specproof.inference import sha

class Conflict(ValueError): pass

class Store(Ledger):
    def __init__(self,home):
        self.home=home
        super().__init__(home/'trust.sqlite')
        with closing(self.db()) as db, db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS requests(
              job TEXT PRIMARY KEY, token TEXT UNIQUE, fingerprint TEXT, name TEXT, model TEXT, hosted INTEGER,
              crash INTEGER, attempts INTEGER DEFAULT 0, stop_requested INTEGER DEFAULT 0, finished REAL, failure TEXT);
            CREATE TABLE IF NOT EXISTS prior(job TEXT,id TEXT,submitted TEXT,baseline TEXT,PRIMARY KEY(job,id));
            CREATE INDEX IF NOT EXISTS events_job ON events(job,seq);
            CREATE INDEX IF NOT EXISTS queue_state ON jobs(state,created);
            """)
    def submit(self,req,token):
        digest=sha(req.model_dump())
        with closing(self.db()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            prev=db.execute("SELECT * FROM requests WHERE token=?",(token,)).fetchone()
            if prev:
                if prev['fingerprint']!=digest:raise Conflict("This key already belongs to a different request.")
                return prev['job'],False
            if db.execute("SELECT COUNT(*) FROM jobs WHERE state IN ('queued','running')").fetchone()[0]>=20:
                raise Conflict("The queue is full. Try again later.")
            job=secrets.token_hex(12)
            db.execute("INSERT INTO jobs(id,created,kind,state) VALUES(?,?,'live','queued')",(job,time.time()))
            db.execute("INSERT INTO requests(job,token,fingerprint,name,model,hosted,crash) VALUES(?,?,?,?,?,?,?)",
                       (job,token,digest,req.name,req.model,int(req.hosted),int(req.interrupt_after_stage)))
            for r in req.rows:
                db.execute("INSERT INTO items(job,id,source) VALUES(?,?,?)",(job,r.id,enc(r.source())))
                db.execute("INSERT INTO prior(job,id,submitted) VALUES(?,?,?)",(job,r.id,enc(r.claims)))
            db.execute("INSERT INTO events(job,step,at,detail) VALUES(?,'queue',?,'Saved source revision and requested fields')",(job,time.time()))
        return job,True

    def config(self,job):
        row=self.rows('SELECT name,model,hosted,crash,attempts,finished,failure,stop_requested FROM requests WHERE job=?',job)
        if not row:raise KeyError(job)
        return row[0]

    def reserve(self,job):
        with closing(self.db()) as db,db:
            db.execute('BEGIN IMMEDIATE')
            if not db.execute("UPDATE jobs SET state='running' WHERE id=? AND state='queued'",(job,)).rowcount:return False
            db.execute("UPDATE requests SET attempts=attempts+1,stop_requested=0,failure=NULL,finished=NULL WHERE job=?",(job,))
        self.event(job,'prepare','Loading the extraction engine and evaluation SDK')
        return True

    def fail(self,job,reason):
        with closing(self.db()) as db,db:
            db.execute("BEGIN IMMEDIATE")
            if not db.execute("UPDATE jobs SET state='error' WHERE id=? AND state!='done'",(job,)).rowcount:return
            db.execute("UPDATE requests SET failure=?,finished=? WHERE job=?",(reason,time.time(),job))
            db.execute("INSERT INTO events(job,step,at,detail) VALUES(?,'error',?,?)",(job,time.time(),reason))

    def retry(self,job,automatic=False):
        with closing(self.db()) as db,db:
            db.execute('BEGIN IMMEDIATE')
            if db.execute("SELECT 1 FROM journal WHERE job=? AND kind='withdraw'",(job,)).fetchone():
                raise Conflict("This revision was withdrawn. Submit a new revision.")
            if not db.execute("UPDATE jobs SET state='queued' WHERE id=? AND state=?",(job,'running' if automatic else 'error')).rowcount:
                raise Conflict("Only a failed run can be retried.")
            db.execute("UPDATE requests SET finished=NULL,failure=NULL,stop_requested=0 WHERE job=?",(job,))
            db.execute("INSERT INTO events(job,step,at,detail) VALUES(?,'retry',?,?)",(job,time.time(),
                        'Recovered interrupted supervisor after startup' if automatic else 'Operator requested a checkpoint retry'))
    def interrupt(self,job):
        with closing(self.db()) as db,db:
            db.execute('BEGIN IMMEDIATE')
            if not db.execute("UPDATE requests SET stop_requested=1 WHERE job=? AND stop_requested=0 AND job IN (SELECT id FROM jobs WHERE state='running')",(job,)).rowcount:
                raise Conflict('No active worker or a stop is already pending.')
            db.execute("INSERT INTO events(job,step,at,detail) VALUES(?,'control',?,'Operator requested worker interruption')",(job,time.time()))
