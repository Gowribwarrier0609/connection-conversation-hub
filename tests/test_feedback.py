"""Synthetic feedback tests; no live provider or personal database access."""
import copy
import datetime as dt
import json
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app


class FeedbackTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.previous = app.DB
        app.DB = Path(self.temp.name) / 'feedback.sqlite3'
        app.initialize()
        self.note = {'contact_id': 'maya', 'date': dt.date.today().isoformat(),
                     'text': 'Synthetic feedback test. I will send an outline.'}
        self.proposal = {'text': 'Send outline', 'category': 'next_action',
                         'target_name': 'Maya', 'due_date': None, 'source_id': 'input',
                         'quote': 'I will send an outline.', 'uncertainty': '',
                         'time_window': 'next month', 'actor': 'user'}

    def tearDown(self):
        app.DB = self.previous
        self.temp.cleanup()

    def draft(self, count=3):
        items = [dict(self.proposal, text=f'Synthetic proposal {i}') for i in range(count)]
        with patch.object(app, 'call_llm', return_value={'items': items, 'model': 'synthetic-fixture'}):
            return app.mutate('/api/extract', self.note)['draft']

    def records(self, table='review_feedback'):
        with app.connect() as db:
            return [dict(r) for r in db.execute(f'SELECT * FROM {table}')]

    def approve(self, draft, rows):
        return app.mutate('/api/approve', {'draft_id': draft['id'], 'review_items': rows,
                         'items': [r for r in rows if r.get('selected') is not False]})

    def test_original_edits_exclusions_removals_and_manual_additions(self):
        d = self.draft()
        rows = copy.deepcopy(d['review'][:2])  # third proposal removed
        rows[0].update(text='Edited outline', status='waiting', due_date='2027-01-10',
                       time_window='January', uncertainty='If approved', target_contact_id=None,
                       target_name='Unconfirmed colleague')
        rows[1].update(selected=False, text='Edited but excluded')
        rows.append(dict(rows[0], index=None, text='Manual addition', status='open'))
        self.assertEqual(self.records(), [])
        self.approve(d, rows)
        records = self.records()
        self.assertEqual([r['disposition'] for r in records],
                         ['approved', 'unselected', 'removed', 'manual_approved'])
        self.assertEqual(json.loads(records[0]['original_json'])['text'], 'Synthetic proposal 0')
        final = json.loads(records[0]['approved_json'])
        for key in ('text', 'status', 'due_date', 'time_window', 'uncertainty', 'target_name'):
            self.assertEqual(final[key], rows[0][key])
        self.assertEqual(json.loads(records[1]['reviewed_json'])['text'], 'Edited but excluded')
        self.assertIsNone(records[1]['approved_json'])
        self.assertIsNone(records[2]['reviewed_json'])
        self.assertIsNone(records[3]['original_json'])
        self.assertEqual(len(app.state()['actions']), 2)
        self.assertNotIn('review_feedback', app.state())

    def test_feedback_and_actions_roll_back_together_and_no_repeat_approval(self):
        d = self.draft(2)
        rows = copy.deepcopy(d['review'])
        rows[1]['status'] = 'invalid'
        with self.assertRaises(app.Problem):
            self.approve(d, rows)
        self.assertEqual(self.records(), [])
        self.assertEqual(app.state()['actions'], [])
        self.approve(d, d['review'])
        with self.assertRaises(app.Problem):
            self.approve(d, d['review'])
        self.assertEqual(len(self.records()), 2)

    def test_save_discard_and_excluded_manual_do_not_add_actions(self):
        d = self.draft(1)
        rows = [dict(d['review'][0], selected=False),
                dict(d['review'][0], index=None, selected=False, text='')]
        app.mutate('/api/draft/save', {'draft_id': d['id'], 'items': rows})
        self.assertEqual(self.records(), [])
        self.approve(d, rows)
        self.assertEqual([r['disposition'] for r in self.records()], ['unselected', 'manual_unselected'])
        self.assertEqual(app.state()['actions'], [])
        other = self.draft(1)
        app.mutate('/api/discard', {'draft_id': other['id']})
        self.assertEqual(len(self.records()), 2)

    def test_legacy_approval_payload_keeps_tracker_behavior(self):
        d = self.draft(2)
        app.mutate('/api/approve', {'draft_id': d['id'], 'items': [d['review'][0]]})
        self.assertEqual(len(app.state()['actions']), 1)
        self.assertEqual([r['disposition'] for r in self.records()], ['approved', 'unselected'])

    def test_inconsistent_feedback_cannot_change_approved_selection(self):
        d = self.draft(1)
        with self.assertRaises(app.Problem):
            app.mutate('/api/approve', {'draft_id': d['id'], 'items': d['review'], 'review_items': []})
        self.assertEqual(self.records(), [])
        self.assertEqual(app.state()['actions'], [])

    def test_migration_preserves_existing_records_and_is_repeatable(self):
        d = self.draft(1)
        self.approve(d, d['review'])
        # Recreate the pre-feedback schema in a separate synthetic database.
        with app.connect() as db:
            statements = list(db.iterdump())
        old = Path(self.temp.name) / 'old.sqlite3'
        with sqlite3.connect(old, factory=app.ClosingConnection) as db:
            db.executescript('\n'.join(s for s in statements
                                      if 'review_feedback' not in s and 'topic_feedback' not in s))
        app.DB = old
        before = app.state()
        app.initialize()
        app.initialize()
        self.assertEqual(app.state(), before)
        self.assertEqual(self.records(), [])

    def test_export_replaces_private_fields_but_keeps_correction_patterns(self):
        from export_feedback import synthetic_export
        d = self.draft(1)
        rows = copy.deepcopy(d['review'])
        rows[0].update(text='PRIVATE revised phrase', target_name='PRIVATE target',
                       target_contact_id=None, due_date='2044-07-21', uncertainty='PRIVATE condition')
        self.approve(d, rows)
        with app.connect() as db:
            db.execute('UPDATE review_feedback SET model=?', ('PRIVATE model',))
        exported = synthetic_export(app.DB)
        text = json.dumps(exported)
        for private in ('PRIVATE', '2044-07-21', 'Synthetic proposal 0', 'next month', 'Maya', d['id']):
            self.assertNotIn(private, text)
        row = exported['reviews'][0]
        self.assertNotEqual(row['original']['text'], row['approved']['text'])
        self.assertEqual(row['reviewed']['text'], row['approved']['text'])
        self.assertEqual(row['original']['time_window'], row['approved']['time_window'])
        self.assertEqual(row['disposition'], 'approved')
        self.assertEqual(len(self.records()), 1)

    def test_export_command_is_read_only_and_refuses_overwrite(self):
        import export_feedback
        from contextlib import redirect_stdout, redirect_stderr
        import io
        d = self.draft(1)
        self.approve(d, d['review'])
        root = Path(self.temp.name)
        (root / 'data').mkdir()
        output = root / 'data' / 'sample.json'
        args = ['export_feedback.py', '--database', str(app.DB), '--output', str(output)]
        with patch.object(export_feedback, 'ROOT', root), patch.object(sys, 'argv', args), redirect_stdout(io.StringIO()):
            export_feedback.main()
            before = output.read_bytes()
            with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                export_feedback.main()
            self.assertEqual(output.read_bytes(), before)
        self.assertEqual(json.loads(before)['format'], 'synthetic-structural-feedback-v1')
        self.assertEqual(len(self.records()), 1)

    def test_ratings_are_optional_updateable_and_use_server_snapshot(self):
        response = {'items': [{'question': 'How do pilots work?', 'source_id': 'contact:maya',
                    'quote': 'synthetic', 'rationale': 'synthetic'}], 'model': 'synthetic-fixture'}
        with patch.object(app, 'call_llm', return_value=response) as provider:
            result = app.mutate('/api/suggest', {'contact_id': 'maya'})
            self.assertEqual(self.records('topic_feedback'), [])
            key = result['items'][0]['feedback_id']
            for rating in ('useful', 'not_useful'):
                app.mutate('/api/topic-feedback', {'feedback_id': key, 'rating': rating,
                                                  'question': 'tampered', 'model': 'tampered'})
            provider.assert_called_once()
        records = self.records('topic_feedback')
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]['rating'], 'not_useful')
        self.assertEqual(records[0]['question'], 'How do pilots work?')
        self.assertEqual(records[0]['model'], 'synthetic-fixture')
        self.assertEqual(json.loads(records[0]['source_ids_json']), ['contact:maya'])
        self.assertEqual(app.state()['actions'], [])
        for body in ({'feedback_id': key, 'rating': 'invalid'},
                     {'feedback_id': 'unknown', 'rating': 'useful'}):
            with self.assertRaises(app.Problem):
                app.mutate('/api/topic-feedback', body)


if __name__ == '__main__':
    unittest.main()
