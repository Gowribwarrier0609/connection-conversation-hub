# Architecture

## Components and records

[`app.py`](../app.py) runs a loopback HTTP server and reads and writes SQLite. The [browser interface](../static/) uses HTML, CSS, and JavaScript. The first launch loads [fictional seed data](../data/synthetic_seed.json). A saved note counts toward its contact's company unless a row in `note_company` pins it to an earlier one, which happens when the contact moves to another company (issue #47); a database without that table behaves as before.

Companies and contacts provide context for conversation notes. An approved action can link to a company and a target connection separately from the contact on the source note. An uncertain target can remain unlinked. The tracker groups progress into **To do**, **Waiting for response**, and **Done**.

## From note to action

1. A note of more than 4,000 characters is extracted section by section (issue #21): it is split by its own headings or paragraphs, each section goes through the same single extraction call, and the proposals are merged into one review that shows each proposal's section and the date its timing was read against; nothing is saved before approval. Shorter notes take one call. AI extraction (through OpenRouter) may return next actions, waiting threads, and completed context. After validation, the new-extraction path removes plain `completed_context` items, but retains those flagged by validation as `_future_promise` before saving the draft or building review rows. Flagged possible future or conditional promises retain the existing Waiting status, unselected checkbox and uncertainty warning for user review. Only plain completed-only results yield an empty review. This category filter does not infer completion from prose or change the prompt. Each proposal also records any vague timing phrase exactly as written (the exact due date stays blank; the phrase shows under Due / follow-up) and one uncertainty note to keep. Both stay editable in review and are saved with the approved action. The proposal also carries an internal actor (you, someone else, or unclear) for validation; it is not shown, because the status already says who must act. The app validates structure and evidence against the provided sources. It clears unsupported exact dates and handles incomplete responses.
2. The user can edit, select, or remove proposals and add missed items. Saved drafts can be resumed. Existing drafts are not filtered or migrated: completed items already stored retain their original indexes, editable fields and approval behavior. Previously approved actions remain unchanged. Approval persists selected items and reuses an identical saved note. Contact creation requires an explicit selection. Duplicate actions normally trigger a warning and can be allowed intentionally.
3. The tracker opens with all approved records. Only explicit tracker filters narrow the list. The selected contact in note capture controls the note context.

## Conversation prep and alerts

The app retrieves linked contact and company records and up to six recent conversation notes to generate questions with rationales and source evidence. Retrieval uses relationships and recency: the newest six notes are always used, and when a contact has more, up to three older notes are added (first the notes behind an open or waiting tracker action, then notes that share at least three distinctive words with the newest two notes or the open actions), within a 12,000-character budget for note text. Plain word matching, no embeddings; other contacts' notes are never used. Each added note carries a short reason that is shown to the user but never sent to the model. Topics the user marked "do not raise" for a contact (table `avoid_topics`) go to the model as a data list, never as a source, and any suggestion that still mentions one is dropped with a visible notice. The user may also choose one conversation purpose from a fixed list per request (not stored); it goes to the model as a data field, never a source. Each question carries a model-supplied kind (follow up, clarify, their view or next step), validated but never guessed or stored; three questions of one kind get a soft note when no purpose is chosen. Evidence validation checks the citation against supplied material, while the user judges whether the suggestion is supported and useful.

The alert rules flag a priority-one company with no recorded conversation, a company with a deadline within the configured window and no conversation, or a company whose last recorded interaction exceeds the stale threshold. The defaults are 14 and 30 days, respectively. Each flag includes a reason. A manual task alone does not count as a conversation.

## Local feedback

`feedback.py` adds `review_feedback` and `topic_feedback` tables. Approval and review
feedback commit atomically; normal state responses do not expose feedback records.
The approval request includes full review rows for exclusions/removals alongside
selected tracker items. Topic ratings use server-side question snapshots and an
opaque id; only rated questions persist. `export_feedback.py` reads feedback
read-only and exports synthetic field replacements for structural analysis.
See [local feedback](local-feedback.md) for retention and export limits.

## Deferred infrastructure

Shared hosting, authentication, and an external database were explored and deferred. This version keeps tracker data on the local machine. When using AI features, the app sends the material needed for the request to the configured provider. Keep keys and personal data out of commits and shared fixtures.

Local-feedback documentation and issue #31 architecture explanation drafted with assistance from Codex (OpenAI), under the direction of the project author.
