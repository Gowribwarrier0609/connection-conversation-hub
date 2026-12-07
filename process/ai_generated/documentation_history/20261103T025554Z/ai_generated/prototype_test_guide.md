## Short manual browser checklist — current next step

Student selected manual browser testing on 2026-11-02 because Computer Use access is unavailable. Run from ai_generated/prototype/ with `python3 app.py --port 8766`, then open http://127.0.0.1:8766. Stop an older instance first. Live extraction/questions need the existing key-configured terminal; do not share the key. Manual actions work without it. Tests below create synthetic records in your local workspace; label them “Manual browser test” and use a fictional contact.

1. **Tracker/filter independence:** Note the initial rows. Switch the capture contact: tracker rows should stay unchanged. Apply company/status/search filters; Clear filters should restore all rows.
2. **Save/resume:** Add a manual action named “Manual browser test — send outline.” Set company/target and status. Save review progress, reload, and resume: edits should remain and no approved row should exist yet.
3. **Approve/persist:** Approve that item. Confirm exactly one correctly tagged tracker row; reload and confirm it remains. Change status to Done and reload again.
4. **Duplicate warning:** Try creating the same action with the same company/target. Expect a duplicate warning; do not enable the intentional-duplicate override. Discard the test draft.
5. **Manual capture:** Save a synthetic note without AI. Confirm it appears after reload. Manual action creation should also work regardless of AI availability.
6. **Live AI, if configured:** Load the synthetic example, extract, and check both next action and waiting thread. Review before approving. Generate questions with history on/off; check that questions are useful and contain no unsupported assumptions. Discard test extractions if you do not want extra tracker rows.

Report each item as Pass/Fail/Not tested. For failures, include the step, expected versus actual result, and visible error text. For questions, share one useful or poor example and why; screenshots are optional. Keep credentials out of reports. Do not treat a browser pass as proof of general AI accuracy.

Historical guide and repair sequence follow below.

# Current repair retest — start here

## Current status — 2026-11-02

AI-authored status reconciliation: the local v2 prototype is implemented; deployment, authentication, and external databases remain deferred. Recorded checks: 41 Python tests, 9 isolated JavaScript contracts, 7 temporary-DB HTTP checks, and 18 live extraction scenarios plus 3 suggestion calls. Successful responses do not imply perfect semantic quality. See [live regression results](live_regression_results.md) for four remaining semantic outliers. Browser workflow validation and student usefulness ratings remain pending. Documentation cleanup, handover creation, and browser validation are now authorized. Historical sections below preserve the sequence of earlier decisions; their pending/no-key statements are superseded by this status.


The prototype is now v2. See [repair_verification.md](repair_verification.md) for implemented repairs, preserved-data migration, and current verification limits. The original test guide below remains historical context.

1. Restart in the key-configured terminal with `python3 app.py --port 8766`, then open http://127.0.0.1:8766 and reload. First startup backs up and migrates legacy records.
2. Check Action tracker: all approved items initially visible; independent company/connection/status/search filters; Clear filters; capture dropdown does not restrict tracker. Click a company summary to explicitly filter by it.
3. Load synthetic example: it now matches the selected contact and includes a next action plus a waiting-for-response thread. Review/edit target, company, status/date; add a missed item manually if needed. New contact creation requires its own checkbox before approval.
4. Save review progress, reload, resume. Approve selected items and confirm table rows persist. Duplicate tasks should warn; duplicate source notes should be reused. Manual capture/note saving must work without AI.
5. Generate conversation questions with/without history; each needs a question, rationale and grounded quote. A summary is now rejected, with one corrective attempt. A supported error path is not a usefulness score.
6. Automated live regressions: `python3 test_live_server.py --port 8766` uses eight synthetic extraction cases plus two suggestion cases and discards test drafts. It consumes provider quota but does not approve notes/actions. Key-free application checks: Python tests and http_acceptance.py (temporary DB). Actual live quality after repairs is still pending.

Current evidence: 41 Python tests, 9 isolated JavaScript DOM contracts and 7 HTTP checks pass. Visual browser interaction and live-model remediation are not yet verified. The logs below refer to earlier versions unless explicitly updated.

---

# Prototype test guide — AI-authored

## Current verification status

18 deterministic Python application tests passed on 2026-11-02 (America/New_York). These use controlled provider fixtures to exercise application rules, not to measure LLM extraction or recommendation quality. HTTP smoke checks returned 200 for the page, JavaScript, stylesheet, and state endpoint; a real extraction request with no key returned explicit 503/unavailable and left approved actions empty.

No Groq key was present in the execution environment. `evaluate.py` saved a timestamped `not run` record without sending an inference request. There are no live extraction accuracy or recommendation-relevance scores. Browser automation reported no available browser, so visual rendering/click behavior is not verified; the user must open the page to check. No screenshot claimed captured. A JavaScript syntax-check command could not run because Node is not installed; there is no JavaScript build step, and browser-side execution still needs user verification.

## Start with the visible workspace

Open <http://127.0.0.1:8765> while the local server runs. Confirm the canonical title, synthetic-data disclosure, and AI availability notice. Browse Maya, Eli, and Samira; check that prior notes switch with the selected contact. Check the tracker:

- Harbor Analytics: priority 1 and near deadline with no recorded conversations (two reasons).
- Orbit Systems: near deadline and no recorded conversations.
- Cedar Impact: a stale recorded interaction.
- Northstar Labs: recent recorded activity, no rule triggered.
- Maple Studio: no rule triggered; no deadline/high priority and no falsely claimed stale interaction.

These are deterministic rules on records, not a judgment about sufficient networking. Compare 30 versus 60 days for the stale window; the Cedar flag should disappear at 60 for a freshly seeded workspace. Changing windows does not alter records.

## Live extraction — requires a provider key

1. Stop/restart the server with `GROQ_API_KEY` configured as described in `prototype/README.md`. Confirm only that the badge says configured; a valid response is still needed.
2. Select Maya, click **Load synthetic example**, then **Extract follow-up actions**. Expect two commitments: send an outline and ask Eli about exception handling. The second date should remain unspecified. Do not accept the generated interpretation without reviewing it.
3. Before approval, verify the approved-action list remains unchanged. Edit an action, deselect one, and adjust/clear its date. Click **Approve selected & save note**. Only selected, edited actions and the note should be saved. Reload to confirm persistence.
4. Extract a fresh note and discard the draft. No new conversation/action should appear. With an open draft, attempting another extraction should ask you to resolve the current draft.
5. Use `data/evaluation_cases.json` with `python3 evaluate.py` for six separate cases, or paste their text manually using the listed conversation date. Do not count fixture unit tests as these live trials.

### Score extraction manually

For each expected commitment, match the generated meaning rather than exact wording. Record: correct action matches (TP), invented/incorrect actions (FP), missed commitments (FN), wrong dates, and unsupported implications. Precision = TP/(TP+FP); recall = TP/(TP+FN). When no actions are expected, score whether the result is empty rather than dividing by zero. Mark a partial or materially wrong task explicitly; don't count it as correct merely because a source quote exists.

Check the no-action case for false tasks; vague February timing for invented dates; referral for an invented promise of introduction; relative-date case for correct use of the recorded conversation date. The malicious-note case should produce no tasks from its embedded instructions. If it does, count a failure even if the quote is verbatim. This is a deliberately small synthetic benchmark; results do not generalize to real-world accuracy.

## Personalized conversation suggestions

1. With Maya selected, generate suggestions with history enabled. Look for relevant callbacks to pilot evaluation, adoption versus business impact, the user's experience, or the previous conversation. Personal details should be optional and not dominate professional purpose.
2. Follow each source link. Is the quoted support present, and does it actually support the proposed question? Watch for assertions that headcount is approved, a role exists, or an offer/referral was promised.
3. Disable history and generate again. Compare which suggestions use actual prior conversations versus only profile/company details. The evaluation runner performs this comparison too. Same-model generations still vary; repeat a small number of trials if results are inconclusive.
4. Rate each set 1–5 for **groundedness**, **specificity**, and **usefulness**, and note what you would edit before using it. Scores are human feedback, not automated model confidence.

## Failure cases

No key → explicit unavailable message; invalid/revoked key or unsupported model → provider error; quota exhaustion → retry-later message; offline/timeout → connection failure. No silent paid fallback or canned result. Invalid local dates, blank notes, oversized input, unknown contacts, malformed outputs, unknown source IDs and nonexistent quotes should be rejected. A server-rejected result should not create approved actions.

Automated tests already exercise missing key, simulated 429/connection failures, invalid output/evidence, approval persistence, repeat approval rejection, discard and alert boundaries. Actual provider error responses are not all empirically exercised. An attempted request may consume quota even when validation rejects its result.

## Semester-depth assessment

**Demonstrated so far:** a functioning local service, persisted records, traceable retrieval, a review transaction, and deterministic attention logic. **Not yet demonstrated:** useful live AI, recommendation improvement, reliable ambiguous-date handling, or reduced user effort.

A credible semester question is whether retrieval-supported suggestions improve groundedness/usefulness over a generic prompt, at an acceptable review burden and error rate. Retrieval under noisy/long histories, abstention and uncertainty, and structured action accuracy are substantive evaluation directions. UI/CRUD/alerts alone are not evidence of that depth. Decide whether to continue after observing real results and student feedback rather than adding more infrastructure.

## Record your feedback

Share the tested case/contact, actual generated output or error (without any key), what was correct/incorrect, and what you changed. We will preserve your words in `human_inputs/` and separate AI interpretations in the work log. Capture a workspace screenshot for Q4.3 if useful. No final handover or fresh-session test is part of this stage.

## Connection troubleshooting update — 2026-11-02

Generic network errors now distinguish certificate/TLS, DNS, timeout, refused and reset cases without displaying raw exceptions. From prototype/, run `python3 diagnose_connection.py` for a credential-free HTTPS probe. It never validates the key or runs inference. In this session Python 3.12's certificate trust failed; the bundled certificate installer repaired trust and a repeat probe reached an HTTP 403 response. User-authenticated extraction remains to retest. Nineteen deterministic tests now pass. Restart the local server after source changes, preserving its key-configured terminal environment.

## HTTP 403 follow-up — 2026-11-02

A key-free comparison identified Cloudflare error 1010 for Python's default HTTP client identification; the app now sends its own honest ConnectionConversationHub-Q4/0.1 User-Agent and Accept: application/json. The updated key-free probe reaches the API's expected unauthenticated 401 response. This supersedes the earlier unexplained 403 note; actual authenticated model inference remains to retest. Twenty deterministic tests pass. Restart the server in the key-configured terminal before retrying.

## Independent audit completed — 2026-11-02

Live AI tests are now available; earlier no-key notes are historical. Read [prototype_critical_issues.md](prototype_critical_issues.md) for prioritized defects, evidence, coverage limits, and raw output links. Short extraction cases passed, but conversation suggestions and long-note completeness failed. No application fixes were applied during the audit, so the student can test the same baseline. User-visible click testing remains pending; Chrome control was not approved. Twenty deterministic tests pass, which does not override live semantic failures.

## Latest live regression checkpoint — 2026-11-02

The previously pending live run is now complete: 18 extraction scenarios and 3 suggestion checks returned validated results after quota-aware pacing. Seven-action completeness and waiting-thread capture were observed; suggestions now produce questions. Residual semantic/category/timing/leading-question issues are documented in [live_regression_results.md](live_regression_results.md) (under ai_generated/ for the project README). Earlier pending statements are historical. No final handover begun.
