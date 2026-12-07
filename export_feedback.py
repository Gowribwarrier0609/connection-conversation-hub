"""Export synthetic structural copies of local feedback; never export original text.

    python3 export_feedback.py --output data/feedback-synthetic.json

Free text, identifiers, dates and model names are replaced with synthetic values.
Equality/differences within each field are preserved for correction-rate analysis,
but this export cannot evaluate semantic quality or recover the original wording.
"""
import argparse
import datetime as dt
import json
from pathlib import Path
import sqlite3

ROOT = Path(__file__).resolve().parent
ENUMS = {
    'status': {'open', 'waiting', 'done'},
    'actor': {'user', 'other', 'unclear'},
    'category': {'next_action', 'waiting', 'completed_context'},
}
DISPOSITIONS = {'approved', 'unselected', 'removed', 'manual_approved', 'manual_unselected'}


def synthetic_export(database):
    """Read only feedback tables. Unknown keys are dropped, never copied through."""
    maps = {}

    def surrogate(field, value):
        if value is None or value == '':
            return value
        if field in ENUMS:
            return value if isinstance(value, str) and value in ENUMS[field] else 'unknown'
        mapping = maps.setdefault(field, {})
        key = json.dumps(value, sort_keys=True)
        if key not in mapping:
            number = len(mapping) + 1
            mapping[key] = ((dt.date(2000, 1, 1) + dt.timedelta(days=number)).isoformat()
                            if field == 'due_date' else f'Synthetic {field} {number}')
        return mapping[key]

    def fields(raw):
        if raw is None:
            return None
        value = json.loads(raw)
        allowed = ('text', 'status', 'due_date', 'time_window', 'uncertainty',
                   'company_id', 'target_contact_id', 'target_name', 'actor', 'category')
        return {key: surrogate(key, value.get(key)) for key in allowed if key in value}

    db = sqlite3.connect(Path(database).resolve().as_uri() + '?mode=ro', uri=True)
    db.row_factory = sqlite3.Row
    try:
        reviews = []
        for row in db.execute('SELECT * FROM review_feedback ORDER BY id'):
            reviews.append({
                'draft': surrogate('draft', row['draft_id']),
                'disposition': row['disposition'] if row['disposition'] in DISPOSITIONS else 'unknown',
                'original': fields(row['original_json']), 'reviewed': fields(row['reviewed_json']),
                'approved': fields(row['approved_json']), 'model': surrogate('model', row['model'])})
        ratings = []
        for row in db.execute('SELECT * FROM topic_feedback ORDER BY suggestion_id'):
            ratings.append({'question': surrogate('question', row['question']),
                            'contact': surrogate('contact', row['contact_id']),
                            'source_ids': [surrogate('source', x) for x in json.loads(row['source_ids_json'])],
                            'model': surrogate('model', row['model']),
                            'rating': row['rating'] if row['rating'] in ('useful', 'not_useful') else 'unknown'})
        return {'format': 'synthetic-structural-feedback-v1',
                'notice': 'All content, dates, identifiers and model names are synthetic replacements. '
                          'For structural correction/rating analysis only, not semantic evaluation. '
                          'Counts, allowed categories and equality patterns reflect local feedback.',
                'reviews': reviews, 'topic_ratings': ratings}
    finally:
        db.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--database', type=Path, default=ROOT / 'data' / 'local.sqlite3')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    if not output.is_relative_to((ROOT / 'data').resolve()) or output.suffix != '.json':
        parser.error('Choose a new .json file under data/ (ignored by git).')
    try:
        result = synthetic_export(args.database)
        # Never overwrite an existing export or curated fixture.
        with output.open('x', encoding='utf-8') as file:
            json.dump(result, file, indent=2, ensure_ascii=False)
            file.write('\n')
    except (OSError, sqlite3.Error, ValueError, TypeError):
        parser.exit(1, 'Export failed. Use an initialized feedback database and a new output filename.\n')
    print('Synthetic structural feedback exported locally. No original content included.')


if __name__ == '__main__':
    main()
