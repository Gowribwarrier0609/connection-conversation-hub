"""Local feedback records. No provider calls, logging, or export of user data."""
import json


def initialize(db):
    db.executescript("""
    CREATE TABLE IF NOT EXISTS review_feedback(
        id INTEGER PRIMARY KEY, draft_id TEXT NOT NULL REFERENCES drafts(id),
        proposal_index INTEGER, disposition TEXT NOT NULL,
        original_json TEXT, reviewed_json TEXT, approved_json TEXT, model TEXT,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE IF NOT EXISTS topic_feedback(
        suggestion_id TEXT PRIMARY KEY, contact_id TEXT NOT NULL REFERENCES contacts(id),
        question TEXT NOT NULL, source_ids_json TEXT NOT NULL, model TEXT,
        rating TEXT NOT NULL CHECK(rating IN ('useful', 'not_useful')),
        updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
    """)


FIELDS = ('text', 'status', 'due_date', 'time_window', 'uncertainty',
          'company_id', 'target_contact_id', 'target_name', 'actor')


def values(row):
    return {key: row.get(key) for key in FIELDS}


def encode(value):
    return None if value is None else json.dumps(value, ensure_ascii=False)


def record_review(db, draft, payload, review, approved, defaults):
    """Runs inside the approval transaction; approved rows use persisted values."""
    originals = payload['result']['items']
    by_index = {r['index']: r for r in review if r.get('index') is not None}
    accepted = {index: row for index, row in approved if index is not None}
    model = payload['result'].get('model')

    def insert(index, disposition, original, edited, final):
        db.execute('''INSERT INTO review_feedback
            (draft_id, proposal_index, disposition, original_json, reviewed_json, approved_json, model)
            VALUES(?,?,?,?,?,?,?)''', (draft['id'], index, disposition, encode(original),
                                      encode(edited), encode(final), model))

    for index, proposal in enumerate(originals):
        original = values(defaults[index])
        original['category'] = proposal.get('category')
        edited = by_index.get(index)
        final = accepted.get(index)
        disposition = 'approved' if final is not None else 'unselected' if edited is not None else 'removed'
        insert(index, disposition, original, values(edited) if edited is not None else None, final)

    # Approval validates that selected review rows equal submitted items in order.
    # Persisted manual rows retain that order; skip unselected rows without consuming
    # this iterator. Legacy clients append their selected items in the same order.
    manual_approved = iter(row for index, row in approved if index is None)
    for row in review:
        if row.get('index') is None:
            final = next(manual_approved) if row.get('selected') is not False else None
            insert(None, 'manual_approved' if final is not None else 'manual_unselected',
                   None, values(row), final)
