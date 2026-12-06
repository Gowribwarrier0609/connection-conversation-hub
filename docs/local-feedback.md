# Local review and topic feedback

Approval records feedback in the same SQLite transaction as the approved actions.
It does not approve additional items, change generation, or send feedback anywhere.
Save-review and discard operations do not create approval feedback. If approval
fails, both actions and feedback roll back. Repeating approval is rejected.

The additive migration creates two tables without rewriting existing records:

- `review_feedback`: one row per original proposal and per remaining manual addition.
  Stores the draft reference, proposal index, model, disposition, original values,
  latest reviewed values, and actually approved values. Fields include text, status,
  due date, timing, uncertainty, company, target and actor. The original category is
  retained. Dispositions distinguish approved, unselected, removed, manual approved,
  and manual unselected. Removed AI items have no reviewed values; unapproved items
  have no approved values. Note text and evidence quotes are not copied here.
- `topic_feedback`: created only when the user rates a displayed question **Useful**
  or **Not useful**. Stores the question, source ids, model, contact reference and
  latest rating. Clicking the other button changes the rating, rather than creating
  duplicate votes. Rating never triggers generation or changes tracker items.

Unrated question snapshots stay only in bounded server memory (latest 1,000
questions, ratings accepted for up to 24 hours or until restart/eviction). The
browser sends an opaque id and rating; question content, source ids and model come
from the server snapshot. An expired id asks the user to generate topics again.
Already recorded ratings remain in SQLite after restart.

The current frontend submits the entire review alongside the selected actions, so
removal and deselection can be distinguished. Older clients sending only selected
items still work; their exclusions use the last saved review and cannot establish
unsaved removals. New feedback is not backfilled for past approvals. Manually added
rows removed before approval leave no feedback row. Suggested due dates from #20
are not copied into approved values unless the user accepted or entered the date.

Feedback contains local personal content just as notes do. It is excluded from
normal state responses, logs and commits. There is no upload, training or syncing.

## Synthetic-only structural export

After starting this version once (to create the tables), run:

```sh
python3 export_feedback.py --output data/feedback-synthetic.json
```

Windows: replace `python3` with `py -3.12`. Use a new filename for each export.
For an isolated test database, supply `--database /path/to/test.sqlite3`.

The command opens the database read-only and reads only the two feedback tables.
It **never exports original wording**. Text, target/source/contact/draft identifiers,
dates, timing, uncertainty and model names become synthetic replacements. Allowed
status/category/rating values, record counts and equality/change patterns remain.
For example, an edited text differs from its original synthetic label, while an
unchanged field has the same label. Timestamps and raw proposal indexes are omitted.
Unknown fields are dropped. Output must be a new `.json` file under ignored `data/`;
existing files, including curated fixtures, are never overwritten.

This supports correction-rate and rating analysis only. It is not a semantic
evaluation dataset and does not preserve the meaning of user edits. Counts and
patterns still reflect local activity; the export is for local evaluation and is
not automatically safe or authorized for sharing. Exported files stay uncommitted.

## Browser acceptance

Use only a separate synthetic database. Record browser, OS, revision and mode.
Run `python3 tests/fixture_server.py --port 8767` and open
`http://127.0.0.1:8767`. The fixture server supports extraction and Maya Chen
topic suggestions with history on or off; neither uses live AI or quota.

1. Edit one proposal, deselect another, remove another, and add a manual item. Save
   and reopen, then approve. Only selected actions should appear in the tracker.
   Inspect the test database's `review_feedback` to verify each disposition and
   original/reviewed/approved fields.
2. Try an invalid/duplicate approval. Neither actions nor feedback should be added.
3. Select Maya Chen and suggest conversation topics. Click Useful on one topic,
   then Not useful on that same topic, and reload. Suggestions and their button
   state are not restored after reload; verify the latest vote in the synthetic
   database's `topic_feedback`, with the original source ids/model, rather than
   expecting a selected button. No new AI call or action should be caused by
   rating. Unrated questions should have no database row.
4. Open an existing synthetic database with records; verify its notes, drafts,
   contacts and actions survive initialization. Run the synthetic export and check
   that no original wording, identifiers or dates appear.

Drafted with assistance from Codex (OpenAI), under the direction of the project author.
