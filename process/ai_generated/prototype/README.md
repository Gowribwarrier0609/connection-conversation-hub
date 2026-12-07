# Connection and conversation hub — local feasibility prototype

## Current status — 2026-11-02

AI-authored status reconciliation: the local v2 prototype is implemented; deployment, authentication, and external databases remain deferred. Recorded checks: 41 Python tests, 9 isolated JavaScript contracts, 7 temporary-DB HTTP checks, and 18 live extraction scenarios plus 3 suggestion calls. Successful responses do not imply perfect semantic quality. See [live regression results](../live_regression_results.md) for four remaining semantic outliers. Browser workflow validation and student usefulness ratings remain pending. Documentation cleanup, handover creation, and browser validation are now authorized. Historical sections below preserve the sequence of earlier decisions; their pending/no-key statements are superseded by this status.


AI-authored code, documentation, synthetic examples, and tests. Single-user, loopback-only Python 3.12 application; no dependencies to install. No deployment, accounts, external database, or final handover.

## V2 repairs — current behavior

Action tracker now shows all approved items by default with independent company/connection/status/search filters. Review supports company and target-connection tags, To do/Waiting for response/Done, manual additions, and optional explicitly approved new-contact creation. Source connection remains separate. Use Save review progress or Save & close review to recover edits after reload; unsaved changes trigger a navigation warning.

Save note without AI and Add manual action work with no key. Notes are deduplicated, and matching actions are blocked unless intentionally overridden. The first v2 startup backs up populated v1 SQLite records into data/backups/ and adds fields without deleting existing actions/notes. Stop the old server before restarting v2; do not run both versions against the same database. Legacy targets are inherited from source contacts and labeled accordingly.

Extraction now includes unresolved waiting threads and explicit completeness metadata; no five-item cap. Safety/truncated output gets a warning or rejection, not silent acceptance. Suggestions use question+rationale+evidence, with one bounded corrective/schema-fallback attempt. These changes have deterministic coverage; live AI quality after repairs still requires testing.

Current results: 41 Python tests, 9 isolated JavaScript contracts, 7 HTTP acceptance checks. No visual browser pass is claimed. Full evidence: ../repair_verification.md. A key-configured badge still means only that a key exists, not that a call succeeded.

## Run

Use port 8766 for this validation workflow; the CLI default is still 8765. Stop an older process before starting another against the same database.


From this directory:

```sh
python3 app.py --port 8766
```

Open <http://127.0.0.1:8766>. The server creates `data/local.sqlite3` on first launch. Fictional company/contact context is seeded once; records persist locally across reloads/restarts. Attention examples use dates relative to first initialization and will age naturally. Treat this as a synthetic-data workspace, not a shared/public service. Do not bind it publicly.

For live AI, supply your own Groq Free API key through the server environment. In a macOS/zsh terminal, this reads it without displaying or writing it into the shell command:

```sh
read -s 'GROQ_API_KEY?Groq API key (hidden): '
export GROQ_API_KEY
python3 app.py --port 8766
```

If another instance is running, stop it with Control-C first. The key is not saved by the application. Do not paste it into chat or files. The app reads `GROQ_MODEL` if set, otherwise requests `openai/gpt-oss-20b`; availability/quotas depend on your provider account. Calls go from Python to Groq, not from the browser. A later provider adapter is possible; this version implements only Groq. No OpenAI/Codex subscription credentials are used.

Without a key, the app and alert/context browsing work, but AI endpoints explicitly report unavailable. There is no fake AI mode. The key-configured badge is not a successful provider connection check.

## Files

- `app.py`: local HTTP server, SQLite, retrieval, provider call, evidence/schema checks, transactional approval.
- `static/`: local-only interface; no remote assets or JavaScript packages.
- `data/synthetic_seed.json`: fictional initial companies, contacts, and histories.
- `data/evaluation_cases.json`: separate AI-authored evaluation cases/expected meanings, not included in extraction prompts.
- `evaluate.py`: real inference evaluation runner; records explicit skips/errors rather than invented scores.
- `tests/test_app.py`: deterministic application tests with isolated synthetic provider fixtures, not live model tests.

## Validate

```sh
python3 -m unittest discover -s tests -v
python3 evaluate.py
```

For a running v2 server, `python3 test_live_server.py --port 8766` performs eight synthetic extraction tests and two suggestion tests, discarding drafts and leaving approved notes/actions unchanged. `python3 http_acceptance.py` runs isolated HTTP application checks. The historical audit_edge_cases.py runner is restricted to v1.

Evaluation writes timestamped JSON under `data/`. If no key is available, it records that no inference was run. With a key it makes eight extraction requests and two suggestion requests (with/without history); these consume provider quota. Source/date checks do not automatically score semantic correctness. See `../prototype_test_guide.md` for human scoring and interpretation.

## Implemented boundary

Notes → live proposals → review/edit/add/manual corrections → explicit approval → tagged action tracker. Cancel/discard does not approve anything; same-draft repeat approval and same-action duplicate submissions are protected. Known/unknown target connections are independently reviewed; new contacts require explicit consent. Manual-only action entries do not count as recorded networking conversations.

Conversation preparation retrieves the selected contact/company plus up to six recent actual conversation notes; source links and exact quotes are visible. History can be omitted for a baseline comparison. Neither evidence validation nor a question mark proves semantic relevance. No outbound messages or external account access.

Five fictional companies demonstrate all three attention rules and unflagged controls. Defaults (14-day deadline window; over 30-day interaction gap) are adjustable, proposed thresholds; settings apply to the view. Dates are date-only using the local machine calendar.

## Remaining limits

No live quality result for the repaired model calls until a keyed server is restarted and regression cases run. Date checks are conservative and can abstain on legitimate but unrecognized phrasing; users can enter confirmed dates. The 40-item safety limit is explicit and cannot guarantee a model will detect every omission. Deduplication is normalized text/company/target, not semantic similarity.

Local single-user synthetic-data workspace only: no authentication, external DB, deployment, PDF parsing, full contact/role management, or automatic messages. Legacy action targets reflect original source-contact association and may need reviewing; editing every existing row's tags is not implemented. Saved pending-review progress survives reload; unsaved edits are protected by a browser navigation warning rather than guaranteed autosave. Local notes/drafts/backups are unencrypted. Nothing here proves semester-level benefit or production readiness.
