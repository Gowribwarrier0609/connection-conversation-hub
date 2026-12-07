"""AI-authored HTTP acceptance runner. Uses the running server's key, never reads it.

Creates extraction drafts then discards them. Does not approve/save notes or actions.
Results contain synthetic test input/output and no local request token.
"""
import argparse
import datetime as dt
import json
from pathlib import Path
import time
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--port', type=int, default=8766)
    parser.add_argument('--cases', default='data/evaluation_cases.json')
    args = parser.parse_args()
    base = f'http://127.0.0.1:{args.port}'
    def request(path, payload=None, token=None):
        req = urllib.request.Request(base+path, data=json.dumps(payload).encode() if payload is not None else None,
                 headers={'Content-Type':'application/json','X-Local-Token':token or ''})
        started = time.monotonic()
        try:
            with urllib.request.urlopen(req, timeout=65) as response:
                return {'status':response.status,'result':json.load(response),'elapsed':round(time.monotonic()-started,2)}
        except urllib.error.HTTPError as exc:
            return {'status':exc.code,'result':json.load(exc),'elapsed':round(time.monotonic()-started,2)}
    try:
        initial_response = request('/api/state')
    except urllib.error.URLError:
        print(f'Blocked: no reachable server at {base}. Keep the key-configured v2 server running; no inference or tracker changes made.', flush=True)
        return
    if initial_response['status'] != 200:
        print('Blocked: local server did not return workspace state.', flush=True)
        return
    initial = initial_response['result']
    if initial.get('version') != 2:
        print('Blocked: restart the repaired v2 server before regression testing.', flush=True)
        return
    token = initial['token']
    report = {'started_at':dt.datetime.now(dt.timezone.utc).isoformat(),'port':args.port,
              'model':initial['model'],'ai_ready':initial['ai_ready'],
              'baseline':{'actions':len(initial['actions']),'notes':len(initial['notes'])},
              'extraction':[],'suggestions':[],'validation':[],
              'company_indicators':[{'name':c['name'],'reasons':c['reasons']} for c in initial['companies']]}
    out = ROOT/'data'/('server_acceptance_'+dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S')+'.json')
    def save():
        out.write_text(json.dumps(report,indent=2))
    if not initial['ai_ready']:
        report['blocked']='Running server has no AI key configured.'
        save()
        print(report['blocked'],flush=True)
        return
    for case in json.loads((ROOT/args.cases).read_text())['cases']:
        result = request('/api/extract',{'contact_id':'maya','date':case['date'],'text':case['text']},token)
        record = {'case':case,**result}
        if result['status']==200:
            record['cleanup']=request('/api/discard',{'draft_id':result['result']['draft_id']},token)
        report['extraction'].append(record)
        save()
        print('Extraction',case['id'],result['status'],flush=True)
        time.sleep(2)
    for history in [False,True]:
        result = request('/api/suggest',{'contact_id':'maya','history':history},token)
        report['suggestions'].append({'contact':'maya','history':history,**result})
        save()
        print('Suggestions history=',history,result['status'],flush=True)
        time.sleep(2)
    checks = [
        ('blank_note', {'contact_id':'maya','date':initial['today'],'text':''}),
        ('invalid_date', {'contact_id':'maya','date':'2026-02-30','text':'Send outline.'}),
        ('unknown_contact', {'contact_id':'missing','date':initial['today'],'text':'Send outline.'}),
        ('oversized_note', {'contact_id':'maya','date':initial['today'],'text':'x'*12001}),
    ]
    for label,payload in checks:
        report['validation'].append({'case':label,**request('/api/extract',payload,token)})
    report['validation'].append({'case':'missing_local_token',**request('/api/extract',{'text':'x'})})
    current = request('/api/state')['result']
    report['final']={'actions':len(current['actions']),'notes':len(current['notes'])}
    report['tracker_unchanged']=report['baseline']==report['final']
    report['finished_at']=dt.datetime.now(dt.timezone.utc).isoformat()
    save()
    print('Saved:',out,flush=True)
    print('Tracker unchanged:',report['tracker_unchanged'],flush=True)


if __name__=='__main__':
    main()
