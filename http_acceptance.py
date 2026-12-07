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
            # Issue #10: save first, request proposals separately, approve only one.
            captured={'contact_id':'maya','date':state['today'],
                      'text':'I will send a summary. I asked Maya about the team.'}
            with patch.object(app,'call_llm') as provider:
                saved=call('/api/save-note',captured)
            assert saved[0]==200
            provider.assert_not_called()
            saved_id=saved[1]['note_id']
            assert len(call('/api/state')[1]['actions'])==1
            result={'items':[
                {'text':'Send a summary','category':'next_action','target_name':'Maya',
                 'due_date':None,'source_id':'input','quote':'I will send a summary.','uncertainty':''},
                {'text':'Await team answer','category':'waiting','target_name':'Maya',
                 'due_date':None,'source_id':'input','quote':'I asked Maya about the team.','uncertainty':''}],
                'complete':True,'warnings':[]}
            with patch.object(app,'call_llm',return_value=result):
                code,proposed=call('/api/extract',captured)
            assert code==200 and len(proposed['draft']['review'])==2
            assert len(call('/api/state')[1]['actions'])==1
            approved=call('/api/approve',{'draft_id':proposed['draft']['id'],
                                         'items':[proposed['draft']['review'][0]]})
            assert approved[0]==200 and approved[1]['saved']==1 and approved[1]['note_reused']
            updated=call('/api/state')[1]
            assert len(updated['actions'])==2
            assert updated['actions'][0]['source_note_id']==saved_id
            assert len([n for n in updated['notes'] if n['text']==captured['text']])==1
            checks.append('save then extract then selected approval reuses the saved source note')
            with patch.object(app,'call_llm',return_value={'items':[],'complete':True,'warnings':[]}):
                code,empty=call('/api/extract',captured)
            assert code==200 and empty['draft']['review']==[]
            assert len(call('/api/state')[1]['actions'])==2
            checks.append('empty extraction leaves saved note and approved tracker intact')
            # Issue #6 part C: a marked topic is stored, sent to suggestions as data, listed in state and removable.
            code,added=call('/api/avoid-topic',{'contact_id':'maya','topic':'the reorg'})
            assert code==200 and added['added']
            assert [x['topic'] for x in call('/api/state')[1]['avoid_topics']]==['the reorg']
            assert call('/api/avoid-topic',{'contact_id':'nobody','topic':'x'})[0]==404
            with patch.object(app,'call_llm',return_value={'items':[],'warnings':[],'mode':'test fixture'}) as provider:
                code,suggested=call('/api/suggest',{'contact_id':'maya','history':False})
            assert code==200 and suggested['avoided_topics']==['the reorg']
            assert provider.call_args.kwargs=={'avoid_topics':['the reorg']}
            assert len(call('/api/state')[1]['actions'])==2
            assert call('/api/avoid-topic/remove',{'id':added['id']})[0]==200 and call('/api/state')[1]['avoid_topics']==[]
            checks.append('do-not-raise topic stored, passed to suggestions as data, listed in state and removed over HTTP')
            # Issue #6 part D: an optional purpose from a fixed list, passed as data; anything else is rejected.
            with patch.object(app,'call_llm') as provider:
                assert call('/api/suggest',{'contact_id':'maya','purpose':'sales'})[0]==400
                provider.assert_not_called()
            with patch.object(app,'call_llm',return_value={'items':[],'warnings':[],'mode':'test fixture'}) as provider:
                code,purposeful=call('/api/suggest',{'contact_id':'maya','history':False,'purpose':'follow_up'})
            assert code==200 and provider.call_args.kwargs=={'purpose':'follow_up'}
            assert purposeful['purpose_label']=='Follow up on something we discussed'
            assert purposeful['warnings']==['No saved conversation to follow up on.']
            assert len(call('/api/state')[1]['actions'])==2
            checks.append('optional conversation purpose accepted from a fixed list, rejected otherwise, and follow-up without history says so')
            # Issue #18: feedback is committed with approval, not exposed in state.
            with app.connect() as db:
                feedback_rows = db.execute('SELECT disposition FROM review_feedback ORDER BY id').fetchall()
            assert [r['disposition'] for r in feedback_rows] == ['manual_approved', 'approved', 'unselected']
            assert 'review_feedback' not in call('/api/state')[1]
            checks.append('approval feedback recorded locally without exposing records in state')
            with patch.object(app, 'call_llm', return_value={'items': [
                {'question':'How do pilots work?', 'source_id':'contact:maya', 'quote':'Synthetic',
                 'rationale':'Synthetic'}], 'model':'synthetic-fixture'}) as provider:
                code, topics = call('/api/suggest', {'contact_id':'maya'})
                assert code == 200
                key = topics['items'][0]['feedback_id']
                for rating in ('useful', 'not_useful'):
                    code, response = call('/api/topic-feedback', {'feedback_id':key, 'rating':rating})
                    assert code == 200 and response['saved']
                provider.assert_called_once()
            assert call('/api/topic-feedback', {'feedback_id':key, 'rating':'invalid'})[0] == 400
            with app.connect() as db:
                ratings = db.execute('SELECT * FROM topic_feedback').fetchall()
            assert len(ratings) == 1 and ratings[0]['rating'] == 'not_useful'
            assert len(call('/api/state')[1]['actions']) == 2
            checks.append('optional topic rating persists and updates through HTTP without generation or approval')

        finally:
            server.shutdown();server.server_close();thread.join()
            app.DB=original
    result={'passed':len(checks),'checks':checks,'scope':'Actual local HTTP requests against temporary database, no live AI or user database writes.'}
    (app.ROOT/'data'/'http_repair_results.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()
