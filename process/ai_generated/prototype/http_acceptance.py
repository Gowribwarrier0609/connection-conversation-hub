"""Isolated real-HTTP checks for v2. Temporary DB; no credentials or inference."""
import json
from pathlib import Path
import tempfile
import threading
import urllib.error
import urllib.request
from unittest.mock import patch
import app


def main():
    checks=[]
    original=app.DB
    with tempfile.TemporaryDirectory() as temp, patch.dict(app.os.environ, {}, clear=True):
        app.DB=Path(temp)/'http.sqlite3'
        app.initialize()
        server=app.ThreadingHTTPServer(('127.0.0.1',0),app.Handler)
        thread=threading.Thread(target=server.serve_forever,daemon=True)
        thread.start()
        base=f'http://127.0.0.1:{server.server_port}'
        def call(path,body=None):
            request=urllib.request.Request(base+path,data=json.dumps(body).encode() if body is not None else None,
                      headers={'Content-Type':'application/json','X-Local-Token':app.TOKEN})
            try:
                with urllib.request.urlopen(request) as response:return response.status,json.load(response)
            except urllib.error.HTTPError as exc:return exc.code,json.load(exc)
        try:
            status,state=call('/api/state')
            assert status==200 and state['version']==2 and state['actions']==[]
            checks.append('v2 state and empty initial approved tracker')
            note={'contact_id':'maya','date':state['today'],'text':'I asked Maya about AI teams and await a reply.'}
            assert call('/api/save-note',note)[0]==200
            assert call('/api/save-note',note)[1]['reused'] is True
            checks.append('save note without AI and reuse identical note')
            status,draft=call('/api/manual-draft',note)
            assert status==200
            rows=[{'index':None,'text':'Await answer about AI teams','company_id':'northstar','target_contact_id':'maya','target_name':'Maya','status':'waiting','due_date':None,'selected':True}]
            assert call('/api/draft/save',{'draft_id':draft['draft_id'],'items':rows})[0]==200
            recovered=call('/api/state')[1]['pending_drafts'][0]
            assert recovered['review'][0]['text']==rows[0]['text']
            checks.append('pending edited review recovered over HTTP')
            result=call('/api/approve',{'draft_id':draft['draft_id'],'items':rows})
            assert result[0]==200 and result[1]['saved']==1
            state=call('/api/state')[1]
            a=state['actions'][0]
            assert a['status']=='waiting' and a['company_id']=='northstar' and a['target_contact_id']=='maya' and a['source_contact_id']=='maya'
            assert a['provenance']=='manual' and len(state['notes'])==5
            checks.append('approval yields one persisted tagged tracker item; no duplicate note')
            assert call('/api/approve',{'draft_id':draft['draft_id'],'items':rows})[0]==409
            checks.append('repeat approval rejected')
            assert call('/api/action-status',{'id':a['id'],'status':'done'})[0]==200
            assert call('/api/state')[1]['actions'][0]['status']=='done'
            checks.append('user progress status persisted')
            assert call('/api/extract',note)[0]==503
            assert len(call('/api/state')[1]['actions'])==1
            checks.append('missing AI key does not block manual workflow or alter actions')
        finally:
            server.shutdown();server.server_close();thread.join()
            app.DB=original
    result={'passed':len(checks),'checks':checks,'scope':'Actual local HTTP requests against temporary database, no live AI or user database writes.'}
    (app.ROOT.parent/'http_repair_results.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()
