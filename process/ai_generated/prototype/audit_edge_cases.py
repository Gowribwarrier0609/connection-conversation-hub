"""AI-authored supplemental audit. No fixes or approvals in the user's workspace."""
import datetime as dt
import json
from pathlib import Path
import tempfile
import time
import urllib.error
import urllib.request
from unittest.mock import patch
import app


def main():
    base='http://127.0.0.1:8766'
    with urllib.request.urlopen(base+'/api/state') as response:
        state=json.load(response)
    if state.get('version', 1) >= 2:
        print('This is the historical v1 audit. Use test_live_server.py and tests/test_repairs.py for v2 regression checks.', flush=True)
        return
    token=state['token']
    report={'provenance':'AI-authored supplemental synthetic audit; no test actions approved in shared workspace.', 'live':[], 'isolated':{}}
    def call(path,body):
        req=urllib.request.Request(base+path,data=json.dumps(body).encode(),headers={'Content-Type':'application/json','X-Local-Token':token})
        try:
            with urllib.request.urlopen(req,timeout=65) as response:
                return {'status':response.status,'result':json.load(response)}
        except urllib.error.HTTPError as exc:
            return {'status':exc.code,'result':json.load(exc)}
    for history in [True,True,False]:
        r=call('/api/suggest',{'contact_id':'maya','history':history})
        report['live'].append({'case':'repeat_suggestions','history':history,**r})
        print('Suggestions',history,r['status'],flush=True)
        time.sleep(3)
    tasks=['send Maya my resume','send Eli my portfolio','ask Jordan about product operations','review the role description','update my recruiting tracker','write a pilot evaluation outline','schedule a mock interview']
    text='During the call, I explicitly committed to seven separate follow-up actions: '+'. '.join('I will '+t for t in tasks)+'. No deadlines were set.'
    r=call('/api/extract',{'contact_id':'maya','date':state['today'],'text':text})
    record={'case':'seven_explicit_actions','input':text,'expected_actions':tasks,**r}
    if r['status']==200:
        record['cleanup']=call('/api/discard',{'draft_id':r['result']['draft_id']})
    report['live'].append(record)
    print('Seven explicit actions',r['status'],flush=True)
    # Preserve user data: remaining write probes run against a temporary SQLite DB.
    original=app.DB
    try:
        with tempfile.TemporaryDirectory() as temp:
            app.DB=Path(temp)/'audit.sqlite3'
            app.initialize()
            text='I agreed to send Maya an outline. No date was set.'
            item={'text':'Send Maya an outline','due_date':None,'uncertainty':'No date stated','source_id':'input','quote':'I agreed to send Maya an outline.'}
            fixture={'items':[item],'mode':'isolated fixture, not live inference'}
            for _ in range(2):
                with patch.object(app,'call_llm',return_value=fixture):
                    draft=app.mutate('/api/extract',{'contact_id':'maya','date':state['today'],'text':text})
                app.mutate('/api/approve',{'draft_id':draft['draft_id'],'items':[{'index':0,'text':item['text'],'due_date':None}]})
            report['isolated']['same_note_twice']={'actions_saved':len(app.state()['actions']),'note_count':len(app.state()['notes']),'expected_unique_actions':1,'provider':'fixture'}
            fabricated=dict(item,due_date='2099-01-01')
            accepted=app.validate_output('extract',{'items':[fabricated]},[{'id':'input','text':text}])
            report['isolated']['unsupported_but_well_formed_date']={'accepted':bool(accepted),'date':fabricated['due_date'],'input':text,'provider':'validator only, no inference'}
    finally:
        app.DB=original
    with urllib.request.urlopen(base+'/api/state') as response:
        final=json.load(response)
    report['tracker_unchanged']=(len(state['notes'])==len(final['notes']) and len(state['actions'])==len(final['actions']))
    destination=app.ROOT/'data'/('edge_audit_'+dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S')+'.json')
    destination.write_text(json.dumps(report,indent=2))
    print('Saved:',destination,flush=True)


if __name__=='__main__':
    main()
