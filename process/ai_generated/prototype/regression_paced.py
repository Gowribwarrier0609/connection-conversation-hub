"""Paced, bounded live regression via existing server; never reads API credentials."""
import datetime as dt
import json
from pathlib import Path
import time
import urllib.error
import urllib.request

ROOT=Path(__file__).resolve().parent


def main():
    base='http://127.0.0.1:8766'
    def request(path,body=None,token=''):
        req=urllib.request.Request(base+path,data=json.dumps(body).encode() if body is not None else None,
                    headers={'Content-Type':'application/json','X-Local-Token':token})
        started=time.monotonic()
        try:
            with urllib.request.urlopen(req,timeout=90) as response:return {'status':response.status,'result':json.load(response),'seconds':round(time.monotonic()-started,2)}
        except urllib.error.HTTPError as exc:return {'status':exc.code,'result':json.load(exc),'seconds':round(time.monotonic()-started,2)}
    initial=request('/api/state')['result']
    if initial.get('version')!=2 or not initial['ai_ready']:
        print('Blocked: need v2 and configured AI.',flush=True);return
    token=initial['token']
    report={'started_at':dt.datetime.now(dt.timezone.utc).isoformat(),'model':initial['model'],
            'provenance':'Paced real inference on fictional cases, no credentials saved; test drafts discarded.',
            'baseline':{'actions':len(initial['actions']),'notes':len(initial['notes'])},'checks':[]}
    dest=ROOT/'data'/('paced_regression_'+dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S')+'.json')
    def save():dest.write_text(json.dumps(report,indent=2))
    baseline=json.loads((ROOT/'data/evaluation_cases.json').read_text())['cases']
    tasks=[('baseline',c) for c in baseline if c['id'] in ('waiting-query','seven-actions')]
    tasks += [('suggestions',{'id':'maya-no-history','history':False}),('suggestions',{'id':'maya-with-history-1','history':True}),('suggestions',{'id':'maya-with-history-2','history':True})]
    tasks += [('outlier',c) for c in json.loads((ROOT/'data/outlier_cases.json').read_text())['cases']]
    print('Initial cooldown: 65 seconds, then 20-second spacing.',flush=True)
    time.sleep(65)
    for group,case in tasks:
        path='/api/suggest' if group=='suggestions' else '/api/extract'
        body={'contact_id':'maya','history':case['history']} if group=='suggestions' else {'contact_id':'maya','date':case['date'],'text':case['text']}
        result=request(path,body,token)
        record={'group':group,'case':case,'attempts':[result]}
        report['checks'].append(record);save()
        if result['status']==429:
            print(case['id'],'429; one 65-second cooldown retry.',flush=True)
            time.sleep(65)
            result=request(path,body,token)
            record['attempts'].append(result)
        record['final_status']=result['status']
        if result['status']==200 and path=='/api/extract':
            record['cleanup']=request('/api/discard',{'draft_id':result['result']['draft_id']},token)
        save();print(group,case['id'],result['status'],flush=True)
        if result['status']==429:
            report['stopped']='Provider quota remained exhausted after bounded cooldown retry; remaining cases not attempted.'
            save();break
        time.sleep(20)
    final=request('/api/state')['result']
    report['final']={'actions':len(final['actions']),'notes':len(final['notes'])}
    report['tracker_unchanged']=report['baseline']==report['final']
    report['finished_at']=dt.datetime.now(dt.timezone.utc).isoformat()
    save();print('Saved:',dest,flush=True)


if __name__=='__main__':main()
