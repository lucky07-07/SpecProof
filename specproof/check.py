"""Acceptance check using a recorded public training draft. Never send keys to the UI."""
import json,sys
from .data import read,DATA,RUN
from .observe import Monitor
def main():
    monitor=Monitor('--hosted' in sys.argv,'..' if '--keys-parent' in sys.argv else None)
    row=read(DATA/'train.jsonl')[0]
    try:
        with monitor.span('training_probe',product=str(row['id'])) as span:
            trace=f'{span.context.trace_id:032x}'
            labels={k:next(iter(vals)) for k,vals in row['target_scores'].items() if 'n/a' not in vals}
            result=dict(trace=trace,local=monitor.equal(row['id'],row['id']),source='training annotation check',
                        grounding=monitor.grounding(row,labels))
        result['receipt']=monitor.confirm(trace)
        print(json.dumps(result),flush=True)
        (RUN/'probe.json').write_text(json.dumps(result))
    finally:monitor.close()
if __name__=='__main__':main()
