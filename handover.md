# Handover

The current project is a local single-user feasibility prototype of Connection and conversation hub. Start with [AGENTS.md](AGENTS.md), [README.md](README.md), [Product](docs/product.md), [Architecture](docs/architecture.md), [Evaluation](docs/evaluation.md), and [Progress](docs/progress.md). [Background research](docs/background-research.md) records competitor overlap and proposed differentiation. Human source records remain separately preserved in the original assignment workspace; this repository contains shared syntheses and curated synthetic fixtures.

## Implemented

- Pasted, dated notes; manual capture without AI; AI extraction (OpenRouter) of next actions, waiting threads, and completed context.
- Review/edit/select before tracker approval; explicit new-contact consent; independent source/target associations; duplicate checks; saved pending reviews.
- Company/contact/status/text filters; task status changes; rule-based deadline, priority, and stale-interaction indicators.
- Conversation questions (optionally for a chosen purpose) with rationales and source evidence, using selected contact/company records, the six newest conversation notes, and up to three relevant older notes (shown with the reason they were added).

## Verification and limits

Historical results and four unresolved semantic cases are in [Evaluation](docs/evaluation.md). Quote/schema validation is not semantic correctness. Dated browser checks are recorded in [Evaluation](docs/evaluation.md) under the feature sections that have one; not every section does. The end-to-end demo (#7), live relevance ratings, and meaningful relationship outcomes remain outstanding. Free-tier rate limits occurred. No deployment, authentication, external database, or transcript-upload feature is implemented. Local databases and backups are not encrypted by this app.

## Test and diagnostic tools

- `python3 -m unittest discover -s tests -v`: isolated tests; no live inference.
- `node --test tests/test_ui.cjs`: isolated UI contracts if Node is available, not browser validation.
- `python3 tests/fixture_server.py`: runs the app on port 8767 with a temporary database and recorded stand-in replies for the held-out notes in `data/heldout_cases.json` and for Maya's conversation suggestions in `data/suggestion_cases.json`. With `--with-actions` it also seeds fictional open, waiting and done tracker actions for Maya and Eli; with `--with-long-history` it adds the fictional contact Priya Nair with nine notes and a waiting action, to try older-note retrieval; with `--with-avoid-topic` it adds the fictional contact Noor Haddad, to try the do-not-raise list; with `--with-variety` it adds the fictional contacts Jordan Lee and Sam Ortiz, to try question kinds and the same-kind note; with `--with-long-notes` the long fictional note in `data/long_note_cases.json` is extracted section by section (`--fail-section N` makes sections time out, `--print-long-note` prints the note). No key, network or quota; not a live model.
- `python3 http_acceptance.py`: real HTTP checks against an ephemeral loopback server and temporary database, without inference. It prints and saves the list of checks it ran (an ignored summary under `data/`).
- `python3 evaluate_extraction.py --self-check`: offline check of the labeled extraction evaluation set (`data/extraction_eval_set.json`); `--responses` scores recorded runs and `--port` scores live runs against your own key-configured server (#17).
- `python3 diagnose_connection.py`: optional external HTTPS reachability check, without a key or inference. Does not validate model access.
- `python3 test_live_server.py --port 8766`: optional live extraction/suggestion checks against a running server. `--cases data/outlier_cases.json` selects edge cases. Requires explicit authorization because it consumes API quota and creates/discards drafts.
- `python3 regression_paced.py`: historical continuation runner with fixed localhost port 8766, cooldowns, and a selected subset plus outliers. Not a replacement for the full baseline runner. Also requires explicit authorization.

Use live runners only against a disposable workspace containing fictional seed data: suggestion requests use the running server's contact/history context. Discarding a draft does not remove its stored audit record. Reports under `data/` stay untracked. Configure keys privately in the server environment; never paste them into chat or files.

## Next steps

Review the four semantic outliers (the held-out notes in `data/heldout_cases.json`, used by the fixture server and `test_live_server.py`, and the development/test evaluation set in `data/extraction_eval_set.json`, scored by `evaluate_extraction.py`, already exist), compare suggestions with/without history, and complete the end-to-end demo (#7) and live relevance ratings, recorded separately by humans. Revisit metrics and alert behavior before expanding infrastructure. These are proposed next steps, not authorization to run inference or implement features automatically.

AI drafting acknowledgment: Codex consolidated this handover from existing implementation and recorded evidence. Historical tests have not been reclassified as current acceptance.
