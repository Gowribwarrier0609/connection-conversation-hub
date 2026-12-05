"""Repair regressions: isolated data/transport fixtures, not live AI ratings."""
from contextlib import closing
import datetime as dt
import io
import json
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
import urllib.error
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app


class RepairTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.old = app.DB
        app.DB = Path(self.temp.name) / 'test.sqlite3'
        app.initialize()
        self.body = {'contact_id':'maya','date':dt.date.today().isoformat(),'text':'I will connect with Mark. I asked her about AI teams and have not heard back.'}

    def tearDown(self):
        app.DB = self.old
        self.temp.cleanup()

    def item(self, text='Connect with Mark', category='next_action', target='Mark', quote='I will connect with Mark.'):
        return {'text':text,'category':category,'target_name':target,'due_date':None,'source_id':'input','quote':quote,'uncertainty':''}

    def result(self, items):
        return {'items':items,'complete':True,'warnings':[]}

    def draft(self, items=None):
        if items is None:
            items=[self.item()]
        with patch.object(app,'call_llm',return_value=self.result(items)):
            return app.mutate('/api/extract',self.body)['draft']

    def approval(self,d,items=None,**extra):
        return app.mutate('/api/approve',{'draft_id':d['id'],'items':items if items is not None else d['review'],**extra})

    def test_source_and_target_are_distinct_and_new_contact_needs_consent(self):
        d=self.draft()
        self.approval(d)
        a=app.state()['actions'][0]
        self.assertEqual(a['source_contact_id'],'maya')
        self.assertEqual(a['target_name'],'Mark')
        self.assertIsNone(a['target_contact_id'])
        self.assertEqual(len(app.state()['contacts']),3)

    def test_explicit_new_contact_consent_creates_contact(self):
        d=self.draft()
        d['review'][0]['create_contact']=True
        self.approval(d)
        a=app.state()['actions'][0]
        self.assertEqual(a['target_contact_name'],'Mark')
        self.assertEqual(len(app.state()['contacts']),4)

    def test_company_and_target_tags_are_persisted_independently(self):
        d=self.draft()
        d['review'][0].update(company_id='cedar',target_contact_id='samira')
        self.approval(d)
        a=app.state()['actions'][0]
        self.assertEqual(a['company_id'],'cedar')
        self.assertEqual(a['target_contact_name'],'Samira Rao')
        self.assertEqual(a['source_contact_name'],'Maya Chen')

    def test_mismatched_company_contact_approval_rolls_back(self):
        d=self.draft()
        d['review'][0].update(company_id='harbor',target_contact_id='samira')
        with self.assertRaises(app.Problem):self.approval(d)
        self.assertEqual(app.state()['actions'],[])
        self.assertEqual(len(app.state()['notes']),4)

    def test_new_extraction_filters_completed_context_and_keeps_waiting_defaults(self):
        d=self.draft([self.item(category='waiting',text='Await reply about AI teams',target='her',quote='I asked her about AI teams and have not heard back.'),self.item(category='completed_context')])
        self.assertEqual(d['review'][0]['status'],'waiting')
        self.assertTrue(d['review'][0]['selected'])
        self.assertEqual(len(d['review']), 1)
        self.assertEqual(len(d['result']['items']), 1)
        self.approval(d,[d['review'][0]])
        self.assertEqual(app.state()['actions'][0]['status'],'waiting')

    def test_completed_only_extraction_has_empty_review_and_creates_no_action(self):
        before = app.state()
        d = self.draft([self.item(category='completed_context')])
        self.assertEqual(d['result']['items'], [])
        self.assertEqual(d['review'], [])
        self.assertEqual(app.state()['actions'], before['actions'])
        self.assertEqual(app.state()['notes'], before['notes'])
        self.approval(d, [])
        self.assertEqual(app.state()['actions'], [])

    def test_filtered_items_keep_evidence_indexes_aligned_on_approval(self):
        d = self.draft([self.item(category='completed_context'), self.item(),
                        self.item(category='completed_context')])
        self.assertEqual(len(d['review']), 1)
        self.assertEqual(d['review'][0]['index'], 0)
        self.assertEqual(d['review'][0]['status'], 'open')
        self.assertTrue(d['review'][0]['selected'])
        self.approval(d)
        self.assertEqual(app.state()['actions'][0]['evidence'], 'I will connect with Mark.')

    def test_existing_completed_draft_can_resume_edit_save_and_approve(self):
        completed = self.item(text='Already thanked Maya', category='completed_context',
                              target='Maya', quote='I thanked Maya.')
        with app.connect() as db:
            result = self.result([completed, self.item()])
            payload = {'input': self.body, 'result': result,
                       'review': app.default_review(db, 'maya', result['items'])}
            db.execute('INSERT INTO drafts VALUES(?,?,?,?)',
                       ('legacy-completed', 'maya', json.dumps(payload), 'pending'))
        d = next(d for d in app.state()['pending_drafts'] if d['id'] == 'legacy-completed')
        self.assertEqual(len(d['result']['items']), 2)
        self.assertEqual(d['review'][0]['status'], 'done')
        self.assertFalse(d['review'][0]['selected'])
        d['review'][0].update(text='Confirmed: thanked Maya', selected=True)
        app.mutate('/api/draft/save', {'draft_id': d['id'], 'items': d['review']})
        resumed = next(d for d in app.state()['pending_drafts'] if d['id'] == 'legacy-completed')
        self.assertEqual(resumed['review'][0]['text'], 'Confirmed: thanked Maya')
        self.approval(resumed, [resumed['review'][0]])
        action = app.state()['actions'][0]
        self.assertEqual((action['text'], action['status'], action['evidence']),
                         ('Confirmed: thanked Maya', 'done', 'I thanked Maya.'))

    def test_manual_addition_when_model_misses_everything(self):
        d=self.draft([])
        item={'index':None,'text':'Manually captured missing action','status':'open','company_id':'northstar','target_name':'Mark','due_date':None}
        self.approval(d,[item])
        self.assertEqual(app.state()['actions'][0]['provenance'],'manual')

    def test_save_note_and_manual_draft_work_without_ai(self):
        with patch.object(app,'call_llm') as provider:
            saved=app.mutate('/api/save-note',self.body)
            d=app.mutate('/api/manual-draft',self.body)['draft']
        provider.assert_not_called()
        self.approval(d,[])
        self.assertEqual(len(app.state()['notes']),5)
        self.assertEqual(saved['note_id'],app.mutate('/api/save-note',self.body)['note_id'])

    def test_manual_task_is_not_miscounted_as_new_networking_conversation(self):
        body=dict(self.body,contact_id='samira',text='Manual action entry (user created).')
        d=app.mutate('/api/manual-draft',body)['draft']
        self.approval(d,[{'index':None,'text':'Reach out to Samira','company_id':'cedar','target_contact_id':'samira','due_date':None}])
        company=next(c for c in app.state()['companies'] if c['id']=='cedar')
        self.assertTrue(company['reasons'])
        with app.connect() as db:
            sources=app.contact_context(db,'samira')
        self.assertFalse(any(s['text']==body['text'] for s in sources))

    def test_draft_review_progress_recovers_in_state(self):
        d=self.draft()
        d['review'][0]['text']='Edited pending item'
        app.mutate('/api/draft/save',{'draft_id':d['id'],'items':d['review']})
        pending=app.state()['pending_drafts'][0]
        self.assertEqual(pending['review'][0]['text'],'Edited pending item')
        self.assertEqual(app.state()['actions'],[])

    def test_issue4_note_and_selected_review_survive_reopen(self):
        with patch.dict(app.os.environ, {}, clear=True), patch.object(app, 'call_llm') as provider:
            saved = app.mutate('/api/save-note', self.body)
        provider.assert_not_called()
        d = self.draft([self.item(), self.item(text='Await response', category='waiting',
                       quote='I asked her about AI teams and have not heard back.')])
        d['review'][0].update(text='Send Samira the outline', company_id='cedar',
                              target_contact_id='samira', target_name='Samira Rao')
        d['review'][1]['selected'] = False
        app.mutate('/api/draft/save', {'draft_id': d['id'], 'items': d['review']})
        # Reinitialize and read fresh database connections, as after a server restart.
        app.initialize()
        state = app.state()
        note = next(n for n in state['notes'] if n['id'] == saved['note_id'])
        for field in ('contact_id', 'date', 'text'):
            self.assertEqual(note[field], self.body[field])
        recovered = next(x for x in state['pending_drafts'] if x['id'] == d['id'])
        self.assertEqual(recovered['review'], d['review'])
        self.assertEqual(state['actions'], [])
        self.approval(recovered, [r for r in recovered['review'] if r['selected']])
        state = app.state()
        self.assertEqual(len(state['actions']), 1)
        action = state['actions'][0]
        self.assertEqual(action['text'], 'Send Samira the outline')
        self.assertEqual(action['source_note_id'], saved['note_id'])
        self.assertEqual(action['source_contact_id'], 'maya')
        self.assertEqual(action['target_contact_id'], 'samira')
        self.assertEqual(state['pending_drafts'], [])

    def test_same_note_different_draft_duplicate_actions_blocked(self):
        self.approval(self.draft())
        d=self.draft()
        with self.assertRaises(app.Problem) as caught:self.approval(d)
        self.assertEqual(caught.exception.status,409)
        self.assertEqual(len(app.state()['actions']),1)
        self.assertEqual(len(app.state()['notes']),5)
        self.approval(d,allow_duplicate=True)
        self.assertEqual(len(app.state()['actions']),2)
        self.assertEqual(len(app.state()['notes']),5)

    def test_status_update_persists(self):
        self.approval(self.draft())
        a=app.state()['actions'][0]
        app.mutate('/api/action-status',{'id':a['id'],'status':'done'})
        self.assertEqual(app.state()['actions'][0]['status'],'done')

    def test_seven_actions_not_rejected_by_old_cap(self):
        items=[self.item(text='Task '+str(i)) for i in range(7)]
        result=self.result(items)
        self.assertEqual(len(app.validate_output('extract',result,[{'id':'input','text':self.body['text']}],self.body['date'])),7)

    def test_invented_date_is_cleared_with_review_warning(self):
        item=self.item()
        item['due_date']='2099-01-01'
        result=app.validate_output('extract',self.result([item]),[{'id':'input','text':self.body['text']}],self.body['date'])
        self.assertIsNone(result[0]['due_date'])
        self.assertTrue(result[0]['_date_cleared'])

    def test_relative_and_explicit_dates_supported_vague_month_not(self):
        self.assertTrue(app.date_supported('2026-11-03','I will send it tomorrow.','2026-11-02'))
        self.assertTrue(app.date_supported('2026-11-06','by November 6, 2026','2026-11-02'))
        self.assertFalse(app.date_supported('2027-02-01','in February','2026-11-02'))

    def question(self,text='How has pilot evaluation evolved since we spoke?'):
        return {'question':text,'rationale':'Revisit the recorded evaluation discussion.','source_id':'n1','quote':'pilot evaluation'}

    def test_summary_cannot_pass_as_question(self):
        with self.assertRaises(app.Problem):
            app.validate_output('suggest',{'items':[self.question('Maya likes pilot evaluation.')]},[{'id':'n1','text':'pilot evaluation'}])

    def test_question_requires_rationale_and_supported_quote(self):
        item=self.question()
        self.assertEqual(len(app.validate_output('suggest',{'items':[item]},[{'id':'n1','text':'pilot evaluation'}])),1)
        item['quote']='not present'
        with self.assertRaises(app.Problem):app.validate_output('suggest',{'items':[item]},[{'id':'n1','text':'pilot evaluation'}])

    def test_schema_error_gets_one_json_fallback_not_infinite_retry(self):
        failure=urllib.error.HTTPError('https://openrouter.ai/api',400,'bad',{},io.BytesIO(json.dumps({'error':{'code':'json_validate_failed','message':'Failed to generate JSON'}}).encode()))
        envelope={'choices':[{'finish_reason':'stop','message':{'content':json.dumps({'items':[self.question()]})}}]}
        with patch.dict(app.os.environ,{'OPENROUTER_API_KEY':'test-only'}),patch.object(app.urllib.request,'urlopen',side_effect=[failure,io.BytesIO(json.dumps(envelope).encode())]) as transport:
            result=app.call_llm('suggest',[{'id':'n1','text':'pilot evaluation'}],self.body['date'])
        self.assertEqual(transport.call_count,2)
        self.assertEqual(result['response_mode'],'json_object_validated')

    def test_summary_gets_one_corrective_retry(self):
        def response(text):return io.BytesIO(json.dumps({'choices':[{'message':{'content':json.dumps({'items':[self.question(text)]})}}]}).encode())
        with patch.dict(app.os.environ,{'OPENROUTER_API_KEY':'test-only'}),patch.object(app.urllib.request,'urlopen',side_effect=[response('Maya likes evaluation.'),response('How has evaluation evolved?')]) as transport:
            result=app.call_llm('suggest',[{'id':'n1','text':'pilot evaluation'}],self.body['date'])
        self.assertEqual(transport.call_count,2)
        self.assertTrue(result['items'][0]['question'].endswith('?'))

    def test_invalid_model_is_not_retried_and_raw_error_not_exposed(self):
        failure=urllib.error.HTTPError('https://openrouter.ai/api',400,'bad',{},io.BytesIO(json.dumps({'error':{'code':'model_not_found','message':'secret-sample'}}).encode()))
        with patch.dict(app.os.environ,{'OPENROUTER_API_KEY':'test-only'}),patch.object(app.urllib.request,'urlopen',side_effect=failure) as transport,self.assertRaises(app.Problem) as caught:
            app.call_llm('suggest',[],self.body['date'])
        self.assertEqual(transport.call_count,1)
        self.assertNotIn('secret-sample',str(caught.exception))

    def test_request_goes_to_openrouter_with_privacy_routing_and_no_app_headers(self):
        envelope={'choices':[{'finish_reason':'stop','message':{'content':json.dumps({'items':[self.question()]})}}]}
        with patch.dict(app.os.environ,{'OPENROUTER_API_KEY':'test-only'}),patch.object(app.urllib.request,'urlopen',return_value=io.BytesIO(json.dumps(envelope).encode())) as transport:
            app.call_llm('suggest',[{'id':'n1','text':'pilot evaluation'}],self.body['date'])
        request=transport.call_args[0][0]
        self.assertEqual(request.full_url,'https://openrouter.ai/api/v1/chat/completions')
        payload=json.loads(request.data)
        self.assertEqual(payload['provider'],{'require_parameters':True,'data_collection':'deny'})
        names={k.lower() for k in request.headers}
        self.assertNotIn('http-referer',names)
        self.assertNotIn('x-title',names)

    def test_out_of_credits_gets_a_clear_message_without_raw_error(self):
        failure=urllib.error.HTTPError('https://openrouter.ai/api',402,'pay',{},io.BytesIO(json.dumps({'error':{'code':402,'message':'secret-sample'}}).encode()))
        with patch.dict(app.os.environ,{'OPENROUTER_API_KEY':'test-only'}),patch.object(app.urllib.request,'urlopen',side_effect=failure),self.assertRaises(app.Problem) as caught:
            app.call_llm('suggest',[],self.body['date'])
        self.assertIn('credits',str(caught.exception))
        self.assertNotIn('secret-sample',str(caught.exception))

    def test_no_matching_provider_gets_one_json_fallback(self):
        failure=urllib.error.HTTPError('https://openrouter.ai/api',404,'no',{},io.BytesIO(json.dumps({'error':{'code':404,'message':'No endpoints found that can handle the requested parameters'}}).encode()))
        envelope={'choices':[{'finish_reason':'stop','message':{'content':json.dumps({'items':[self.question()]})}}]}
        with patch.dict(app.os.environ,{'OPENROUTER_API_KEY':'test-only'}),patch.object(app.urllib.request,'urlopen',side_effect=[failure,io.BytesIO(json.dumps(envelope).encode())]) as transport:
            result=app.call_llm('suggest',[{'id':'n1','text':'pilot evaluation'}],self.body['date'])
        self.assertEqual(transport.call_count,2)
        self.assertEqual(result['response_mode'],'json_object_validated')

    def test_truncated_result_never_shown_as_complete(self):
        envelope={'choices':[{'finish_reason':'length','message':{'content':'{}'}}]}
        # A cut-off reply is retried once (issue #30), so the provider is called twice before the user sees the message.
        replies=[io.BytesIO(json.dumps(envelope).encode()),io.BytesIO(json.dumps(envelope).encode())]
        with patch.dict(app.os.environ,{'OPENROUTER_API_KEY':'test-only'}),patch.object(app.urllib.request,'urlopen',side_effect=replies),self.assertRaises(app.Problem) as caught:
            app.call_llm('extract',[],self.body['date'])
        self.assertIn('truncated',str(caught.exception))

    def test_legacy_migration_backs_up_and_preserves_approved_records(self):
        # Build an actual v1-shaped DB in a separate temporary path.
        app.DB=Path(self.temp.name)/'legacy.sqlite3'
        with closing(sqlite3.connect(app.DB)) as db:
            db.executescript("""CREATE TABLE companies(id TEXT PRIMARY KEY,name TEXT,priority INTEGER,context TEXT,deadline TEXT);
            CREATE TABLE contacts(id TEXT PRIMARY KEY,company_id TEXT,name TEXT,role TEXT,context TEXT);
            CREATE TABLE notes(id TEXT PRIMARY KEY,contact_id TEXT,date TEXT,text TEXT);
            CREATE TABLE drafts(id TEXT PRIMARY KEY,contact_id TEXT,payload TEXT,state TEXT);
            CREATE TABLE actions(id INTEGER PRIMARY KEY,draft_id TEXT,text TEXT,due_date TEXT,evidence TEXT,status TEXT DEFAULT 'open');
            INSERT INTO companies VALUES('c','Legacy company',1,'',NULL);
            INSERT INTO contacts VALUES('p','c','Legacy person','','');
            INSERT INTO drafts VALUES('d','p','{}','approved');
            INSERT INTO notes VALUES('approved-d','p','2026-11-02','Legacy note');
            INSERT INTO actions VALUES(1,'d','Legacy action',NULL,'Legacy quote','open');""")
        app.initialize()
        a=app.state()['actions'][0]
        self.assertEqual(a['text'],'Legacy action')
        self.assertEqual(a['company_id'],'c')
        self.assertEqual(a['source_note'],'Legacy note')
        self.assertEqual(a['provenance'],'legacy_source_tags')
        self.assertEqual(len(list((app.DB.parent/'backups').glob('*.sqlite3'))),1)
        app.initialize()
        self.assertEqual(len(app.state()['actions']),1)

    def test_connection_is_closed_after_with_block_so_the_file_is_not_locked(self):
        with app.connect() as db:
            db.execute("SELECT 1")
        with self.assertRaises(sqlite3.ProgrammingError):
            db.execute("SELECT 1")  # closed, not just committed
        app.DB.unlink()  # Windows raises PermissionError here if a connection leaked

    def test_with_block_commits_on_success_rolls_back_on_error_and_always_closes(self):
        with app.connect() as db:
            db.execute("UPDATE companies SET priority=3 WHERE id='northstar'")
        with self.assertRaises(RuntimeError):
            with app.connect() as failed:
                failed.execute("UPDATE companies SET priority=1 WHERE id='northstar'")
                raise RuntimeError("boom")
        with self.assertRaises(sqlite3.ProgrammingError):
            failed.execute("SELECT 1")
        with app.connect() as db:
            self.assertEqual(db.execute("SELECT priority FROM companies WHERE id='northstar'").fetchone()[0], 3)

    def test_tracker_across_companies_preserves_sources_targets_and_user_priorities(self):
        # Deliberately change seed priorities: status updates must not replace user choices.
        db = app.connect()
        try:
            with db:
                db.execute("UPDATE companies SET priority=3 WHERE id='northstar'")
                db.execute("UPDATE companies SET priority=1 WHERE id='cedar'")
        finally:
            db.close()
        priorities = {c['id']: c['priority'] for c in app.state()['companies']}
        contacts_before = app.state()['contacts']
        targets = [('northstar', 'eli', 'Eli Brooks'),
                   ('cedar', 'samira', 'Samira Rao'), ('northstar', None, 'Unconfirmed colleague')]
        for i, (company, target, name) in enumerate(targets):
            d = self.draft([self.item(text=f'Follow up on topic {i}')])
            d['review'][0].update(company_id=company, target_contact_id=target, target_name=name)
            app.mutate('/api/draft/save', {'draft_id': d['id'], 'items': d['review']})
            recovered = next(r for r in app.state()['pending_drafts'] if r['id'] == d['id'])
            self.approval(recovered)
        actions = app.state()['actions']
        self.assertEqual(len(actions), 3)
        self.assertEqual({a['company_id'] for a in actions}, {'northstar', 'cedar'})
        self.assertEqual({a['source_contact_id'] for a in actions}, {'maya'})
        for action in actions:
            self.assertEqual(action['source_note'], self.body['text'])
            self.assertEqual(action['source_date'], self.body['date'])
        unlinked = next(a for a in actions if a['target_contact_id'] is None)
        self.assertEqual(unlinked['target_name'], 'Unconfirmed colleague')
        self.assertEqual(app.state()['contacts'], contacts_before)
        linked = next(a for a in actions if a['target_contact_id'] == 'samira')
        self.assertEqual(linked['status'], 'open')
        for progress in ('waiting', 'done'):
            app.mutate('/api/action-status', {'id': linked['id'], 'status': progress})
            app.initialize()  # New reads after initialization, as after restarting the app.
            current = app.state()
            saved = next(a for a in current['actions'] if a['id'] == linked['id'])
            self.assertEqual(saved['status'], progress)
            self.assertEqual(saved['source_contact_id'], 'maya')
            self.assertEqual(saved['target_contact_id'], 'samira')
            self.assertEqual(saved['source_note_id'], linked['source_note_id'])
            self.assertEqual({c['id']: c['priority'] for c in current['companies']}, priorities)


    def test_company_level_target_stays_blank_after_review_save_and_approval(self):
        d = self.draft()
        # Payload after the reviewer switches a linked target back to company-level.
        d['review'][0].update(target_contact_id=None, target_name='', create_contact=False)
        contacts_before = app.state()['contacts']
        app.mutate('/api/draft/save', {'draft_id': d['id'], 'items': d['review']})
        recovered = next(r for r in app.state()['pending_drafts'] if r['id'] == d['id'])
        self.assertEqual(recovered['review'][0]['target_name'], '')
        self.assertIsNone(recovered['review'][0]['target_contact_id'])
        self.approval(recovered)
        action = app.state()['actions'][0]
        self.assertEqual(action['target_name'], '')
        self.assertIsNone(action['target_contact_id'])
        self.assertEqual(action['company_id'], 'northstar')
        self.assertEqual(action['source_contact_id'], 'maya')
        self.assertEqual(app.state()['contacts'], contacts_before)



if __name__=='__main__':unittest.main()
