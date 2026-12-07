# Connection and conversation hub — handover

AI-authored resume checkpoint, 2026-11-02 (America/New_York).

## Purpose and authorization

Q4 feasibility pilot for recruiting students: reviewed action extraction, contextual conversation questions, and rule-based company attention indicators. The student has authorized documentation cleanup, this handover, and browser workflow validation; ask for input when needed. Hosting, accounts, external DB, and integrations remain deferred. No delegation authorized.

## Current implementation

Python standard-library local server, SQLite, static HTML/CSS/JavaScript. Groq provider, default model openai/gpt-oss-20b. Contact/company context plus up to six recent conversation notes provide transparent retrieval; no vector database or training. Five fictional companies and three contacts seed the workspace.

V2 includes an all-items tracker with independent filters, explicit source versus target associations, next-action/waiting/completed categories, manual note/action capture, saved review recovery, duplicate protection, evidence/date checks, and transactional approval. New contacts require explicit consent. No outbound messages. Attention flags use recorded conversations; manual-only tasks do not count as conversations.

## Resume and run

1. Read AGENTS.md, then this file. Human originals are in human_inputs/; AI records in ai_generated/; reference_materials/ is frozen history.
2. From ai_generated/prototype/, run `python3 app.py --port 8766`; open http://127.0.0.1:8766. CLI default is 8765, but validation examples standardize on 8766.
3. Live inference needs GROQ_API_KEY in the server environment. Never request it in chat, read it from another process, or save it in documentation. No key means explicit AI unavailability; manual workflows still work. See prototype/README.md for hidden terminal entry.
4. Stop old server versions before starting a new one against data/local.sqlite3. Do not run two versions against that DB. Legacy migration backs up populated v1 data before additive changes. Prefer an isolated disposable database for approval tests.

## Evidence and limits

Prior recorded checks: 41 Python tests, 9 isolated JS contracts, 7 real HTTP checks on temporary data. These are application checks, not AI accuracy. Latest live run: 8 baseline + 10 outlier extraction scenarios, 3 suggestion calls, eventually successful after four initial 429s and paced continuation. Seven-task completeness and waiting-thread capture were observed; suggestions became questions. Approved actions/notes were unchanged by those live regressions.

Read ai_generated/live_regression_results.md and live_regression_summary.json for authoritative latest live evidence. Raw artifacts are linked there. Historical pending/no-key sections are superseded by current-status banners. Full visual/click validation is not yet established. Student reported “seems to be working,” which is limited feedback, not comprehensive acceptance.

## Remaining issues and next work

1. Browser validation: tracker filters independent of capture selection; approve/edit/reload; save/resume review; duplicate warnings; manual capture without AI. Use synthetic disposable records.
2. Focused semantic repairs: pending third-party promises mislabeled completed; vague timing omitted; ambiguous reconnect intention rewritten as scheduling; leading questions with unsupported assumptions. Do not silently assign third-party work to the user or invent dates.
3. Regress these cases, then collect student ratings for usefulness and correction effort. Compare with/without history. Precision/recall and human semantic review are needed; validated JSON and exact quotes do not prove meaning.
4. Decide semester depth from evidence before adding infrastructure. Throughput is quota-limited; pace live tests, no paid/provider fallback without a decision.

Additional limits: no PDF parsing/general contact-role CRUD/full existing-row editing; normalized exact deduplication only; unsaved edits have navigation warnings rather than guaranteed autosave; local data/backups are unencrypted. No production-readiness or proven-benefit claim.

## Continuity and assignment evidence

A fresh-session read-only review recovered objectives, decisions, implementation, and outstanding issues from saved files, but found no handover and stale opening summaries. Those documentation gaps are now addressed. Student reflection and Explorer/prototype screenshots remain to collect; no completed screenshot or elapsed-hour claim is made. Parent Q3 files and frozen snapshots must remain untouched.

## This session verification

Documentation updated and handover created. Browser-access investigation and verification results are recorded below as they become available; do not infer a browser pass from this file's existence.

- All 41 Python tests rerun successfully in this session with bytecode writes disabled; no app code changed.
- Neither 8765 nor 8766 was reachable by the local probe (URLError). This does not establish whether a process is running outside the accessible environment.
- Chrome inspection blocked: “Computer Use permissions are not granted.” Student selected manual browser testing. Use the short checklist near the top of ai_generated/prototype_test_guide.md; await actual Pass/Fail/Not tested observations before claiming browser validation or starting repairs based on them.
- No live inference, user-database changes, or new semantic fixes this session.
