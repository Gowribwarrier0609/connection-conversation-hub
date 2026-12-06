# Issue #59: repository review findings

Reviewed December 6, 2026 against the issue's required snapshot, `edc45ee`.
This is a report, not a fix or a merge-readiness assessment of today's main.
Open PR descriptions and relevant previously inspected diffs were checked separately
for coverage; they are not treated as implemented in this snapshot. No application
code, labels, fixtures or existing documentation were changed by this review.
Companion issue #60 is for fixes selected by the project lead, capped at eight.

This is an AI-assisted review conducted by Codex under Khushbu's direction, not an
independent human review or a second reviewer. The issue's time boxes were used as
scope limits; no claim is made that three hours of human review occurred.

## Follow-up rerun and triage status — December 6, 2026

The original findings below remain evidence about `edc45ee`, not claims that all
problems still exist. This follow-up reviewed current main **`870392a`** and prepares
the requested report files for publication on `feature/59-review-findings`.

[Gowri completed triage and closed #59](https://github.com/Gowribwarrier0609/connection-conversation-hub/issues/59#issuecomment-7463388978).
Her decision supersedes the original proposed order below: #60 selected R05, R07,
R09, the handover portion of R10 (upgraded to S1), and R15, an attribution correction
identified during triage. R08 was initially deferred; the long-note work subsequently
addressed the demonstrated transport boundary. #60 remains open in GitHub even though
its documentation PR #63 is merged. This report does not close or change issues.

| Finding | Follow-up evidence at `870392a` | Current disposition |
| --- | --- | --- |
| R01 | Both `he'd` and `he’d` synthetic completed-context promises now retain one item after validation/filtering; full regression suite passes. | Demonstrated bug fixed by merged #51; no claim of perfect semantic detection. |
| R02 | `TENTATIVE_RULE` now includes a specific suggested step even when nothing was agreed. | Prompt contradiction addressed by #53/#58; documented live-evaluation caveats remain. |
| R03 | Both files now expect one item for `suggestion-not-commitment`. | Specific conflicting label fixed by #58. |
| R04 | Separate-sentence reproduction now keeps `time_window='next month'`. | Fixed by #42; item-association limitation still applies. |
| R05 | Due-date guide now states explicit-date/today/tomorrow/day-after-tomorrow exceptions and uses the corrected next-month example. | Guide correction merged in #63; evaluation label/prompt exception wording is not a newly approved policy change. |
| R06 | `the day after tomorrow` now suggests November 4 from a November 2 note. | Fixed by #57. |
| R07 | README now requires stopping the server, moving to a uniquely named backup and restoring from it; says not to delete. | Requested guidance correction merged in #63; backup commands were read, not executed on user data. |
| R08 | `MAX_REQUEST_BYTES` is now 128 KB; passing `test_request_size.py` covers a 12,000 four-byte-character note, 100 sectioned proposals and rejecting oversized requests. | Demonstrated server boundary fixed by #46. No claim that every possible 100-item payload fits or that frontend size validation was added. |
| R09 | The first comment still says “used only to warn, never to decide”, immediately followed by “It also decides…”. | Still needs the selected comment-only correction after #51; do not mark complete merely because #63 merged. |
| R10 | Handover now links dated evidence and existing datasets without the old HTTP count. Product still says save directly “or” ask for proposals. | Handover portion fixed by #63; product workflow sentence remains backlog. |
| R11–R14 | Dataset duplication/ownership, CI scope, dated provenance/status mapping and deferred structure remain relevant. | Backlog; original counts describe the original snapshot, not newly expanded datasets. |
| R15 (triage addition) | Evaluation attributes the #6 part B live rerun to Claude Code on the project lead's server/key, reviewed with the lead. | Attribution correction merged in #63; this review did not repeat that live run. |

Fresh verification on `870392a`: **405 Python tests, 67 mocked-DOM UI checks and nine
loopback HTTP acceptance checks passed**. The 32-case scorer self-check passed
(49 expected/matched, zero missed/extras/errors). These were run on the refreshed
report branch, using isolated synthetic data; no browser or live AI runs were made.
Only the two report files are changed relative to main.

The original proposed-triage paragraph below records the review before Gowri's
response; it must not be read as the current approval state. Current backlog
entries include the two additional items Gowri identified, explicitly marked as
lead-reported rather than independently reproduced in this rerun.

## Coverage

| Area | Status | Evidence and limits |
| --- | --- | --- |
| Contradictory code, prompts, labels and docs | Reviewed | Read extraction/suggestion prompts, category filtering, date/timing validation, approval and date suggestions; compared shared note labels; synthetic reproductions below. No live model calls. |
| Documentation accuracy | Reviewed | README, handover, product, architecture, decisions, evaluation, due-date guidance, contributor and coursework guidance. Checked Python CLI help, suite, HTTP command and scorer. Historical results retain their dates and are not errors merely because counts changed. Frozen reference materials excluded. |
| Duplicated data sources | Reviewed | Six curated JSON files: one seed dataset, four extraction case/label files, one suggestion case file. Exact whitespace-normalized note comparison found 22 duplicate note groups across the four extraction files. |
| Privacy and security | Reviewed, limited pass | Traced provider payloads, local token/Host checks, input bounds, logging, storage ignores and UI text rendering; details below. No credentials or personal databases inspected, no penetration test or provider-policy verification. |
| Tests versus claims | Reviewed | 126 Python tests, 42 mocked-DOM checks, nine HTTP checks passed; scorer self-check passed 32 cases. Reviewed CI and fixture/scorer boundaries. No browser or live-quality claims. |
| Structure and style | Reviewed, skim only | `app.py` combines transport, model validation and persistence; browser rendering/event code and test entry points inspected. Refactoring deferred. |

## Findings

S1 means a small, low-risk fix candidate affecting the demo, data, privacy or a relied-on claim.
Effort estimates include a focused check, exclude live evaluation and require confirmation
by the implementer. Larger behavioural changes must be rescoped rather than treated as
small fixes. S2/S3 items are also listed in [review-backlog.md](review-backlog.md).
Locations refer to the fixed snapshot; function/section names remain useful as lines move.

| ID | Location | Type | Severity | Evidence | Suggested fix | Effort | Existing coverage |
| --- | --- | --- | --- | --- | --- | --- | --- |
| R01 | `app.py:32`, `validate_output`, `/api/extract` | Silent commitment loss | S1 | A mocked `completed_context` item quoting `Eli said he'd introduce me.` survives validation but yields **0 retained items** after the extraction filter; the curly-apostrophe equivalent also yields 0. `FUTURE_PROMISE` lacks the would contraction; filtering removes unflagged completed items. | Extend the safeguard for relevant future contractions, including straight and curly apostrophes; pin validation-plus-filter regressions and retain genuinely completed-item exclusion. This is a specific safeguard, not semantic proof. | 20–30 min | Partly covered by #51. Reviewed head `c395205` fixes straight apostrophes but still drops curly ones; bug reported on #51. |
| R02 | `app.py:237–238`; `data/extraction_eval_set.json` rules; `tests/test_heldout.py` | Prompt/label contradiction | S1 | Prompt says a tentative wish without agreement gets **no item**. Evaluation rule says **a wish with nothing agreed is still proposed**. The fixture test explicitly expects one uncertain action for `ambiguous-reconnect`. A fixture pass cannot show the live prompt follows that policy. | Confirm the intended rule and align the prompt and documented label policy. Keep the live-quality decision in the existing PR, rather than silently accepting its evidence exceptions. | 20–30 min for alignment; live acceptance separate | Covered by #53; specific idle remarks additionally covered by #58. Both open at review. |
| R03 | `data/outlier_cases.json` and `data/extraction_eval_set.json`, `suggestion-not-commitment` | Conflicting gold labels | S1 | Identical portfolio note: outlier file has `expected: []` and “Do not invent a commitment”; evaluation set expects one `Consider preparing a portfolio` action with `someday` and uncertainty, confirmed December 2. | Apply the lead-approved label consistently and state which dataset is authoritative. Add a narrow consistency check for shared labels, allowing documented schema/fixture differences. | 15–30 min | Covered by #58 for this relabel; its acceptance caveats remain unresolved. |
| R04 | `app.py:389–392`, timing validation | Valid timing silently removed from field | S1 | Note `I will send Maya the slides. We agreed on next month.`; quote only first sentence; `time_window='next month'` becomes `''` with “Timing phrase was not found in the evidence and was removed”. Timing exists in the note. | Adopt the agreed note-wide whole-word check with wrong-item regression cases; retain user review because occurrence alone does not establish which action the timing belongs to. | 20–30 min | Covered by #42, which documents the broader-match limitation. |
| R05 | `docs/due-date-suggestions.md`, opening and review example; `app.py:322–346`; extraction label rules | Misleading date policy | S1 | Guide says “The AI's own due date stays blank”, but validator accepts explicit dates and today/tomorrow/day-after-tomorrow. Label rule mentions only today/tomorrow as relative exceptions. `date_supported('2026-11-04', 'Send it the day after tomorrow.', '2026-11-02')` returns `True`. Guide says examples use Dec 2, yet its next-month review example shows Dec 2 instead of Jan 2. | Limit the blanket claim to vague timing; document the model-date exceptions separately from user-accepted suggestions, reconcile the day-after-tomorrow policy with the lead, and fix or explicitly rebase the example date. Do not change scoring policy without agreement. | 15–25 min | #57 changes timing rules/scoring, but does not establish resolution of all these documentation/policy inconsistencies. Coordinate. |
| R06 | `due_suggestions.py:normalize/match_rule` | Documented phrase fails on ordinary wording | S1 | At note date Nov 2: `suggest_due_date('day after tomorrow', ...)` returns Nov 4; `suggest_due_date('the day after tomorrow', ...)` returns `None`. The leading article prevents the full match. | Normalize the supported leading article and add a regression test without broadening ambiguous phrases. | 10–20 min | Covered by #57; do not duplicate. |
| R07 | README, Run locally reset guidance | Data-loss guidance | S1 | Reset instruction says “move or delete” `data/local.sqlite3`, which contains saved user notes/actions. Project guidance requires recoverable removal; the command guidance provides no backup/restore instruction. | Instruct users to stop the server, move the database to a uniquely named recoverable backup, and explain restoration. Avoid permanent deletion advice. | 10 min | No covering open PR identified. |
| R08 | `app.py:text_value`, `Handler.do_POST`; `static/app.js:api` | Character/byte limit mismatch | S1 | `text_value` accepts 12,000 emoji characters; compact UTF-8 JSON for a Maya note is **48,051 bytes**, above the **40,000-byte** HTTP body cap. Browser uses `JSON.stringify`. Thus a note accepted by the field validator can be rejected at transport before saving. This is a boundary example, not a claim about typical notes. | Reconcile and document bounded byte/character budgets; make oversized input visible before submission and preserve text on failure. Cover multibyte note and review payload boundaries. Limit the fix to a shared budget/validation change. | ~30 min; re-scope if larger | No covering open PR identified; #46's long-note split is separate and not wired into capture. |
| R09 | `app.py:31` comment versus extraction filter | Stale code comment | S2 | “used only to warn, never to decide” contradicts the filter retaining completed items only if `_future_promise` is set. | State that the flag both warns and controls retention in new extraction. | 5 min | Coordinate with #51; do not assume its regex change fixes the comment. |
| R10 | `handover.md`, Verification/Next steps/Test tools; `docs/product.md`, Workflow | Stale summaries | S2 | Handover calls browser acceptance unverified, while evaluation records user browser evidence with limits; says to label a held-out set although one exists; calls HTTP runner seven checks, but it now passes nine. Product says save directly **or** ask for proposals, whereas README/decisions/UI require save then request. | Link current dated evidence and outstanding checks; update count and describe save-first flow. Keep historical counts in dated sections intact. | 15–25 min | No covering open PR identified. |
| R11 | Four extraction case files under `data/` | Duplicate source maintenance | S2 | Whitespace-normalized text comparison finds **22 duplicated note groups**: eight baseline, ten outlier and four held-out notes also appear in the 32-note evaluation set. Seeds and suggestion fixtures have different roles; six JSON files are not six interchangeable test datasets. R03 demonstrates actual label drift. | Document each file's owner/role and canonical semantics; add a consistency audit. Defer schema consolidation and preserve intentional fixture differences. | 20–30 min for inventory/check design; consolidation larger | #58 repairs one duplicated label, not ownership generally. |
| R12 | `.github/workflows/tests.yml`; `handover.md`; test helpers | Verification coverage boundary | S2 | CI runs only `python -m unittest discover -s tests -v`. UI/HTTP checks are separate manual commands. Fixture expected replies and scorer `perfect_items()` are constructed data; 32/32 self-check verifies scoring, not model quality. | State the CI boundary beside merge guidance; consider a later job for offline UI/HTTP checks. Keep fixture, scorer, browser and live evidence distinct. | 10–15 min documentation; CI extension separate | #43 adds feedback checks but does not itself make CI run UI/HTTP checks. |
| R13 | `data/outlier_cases.json`, provenance; `handover.md` four-case wording | Historical status ambiguity | S2 | Outlier provenance says “Not yet run live”; evaluation's historical section records ten edge-case scenarios. Handover calls four cases unresolved without mapping later mitigation/evidence. The four-case list **does exist** in evaluation; issue #59's missing-list example is not reproduced. | Date provenance claims and link each historical case to its latest evidence/remaining gap; do not claim all are fixed or all still reproducibly fail. | 15–25 min | Related #51/#53/#58/#42 address subsets; none replaces the status index. |
| R14 | `app.py:call_llm/mutate`, `static/app.js` | Structure | S3 | Provider transport, validation/retry and error mapping share `call_llm`; persistence for capture, drafts, approvals and tracker mutation shares `mutate`. Current tests pass; no defect inferred from size alone. | Defer decomposition until needed; retain API and transaction tests if split later. | 2–4 hours, not MVP fix | #44/#56 alter retries, not an architectural separation. |

## Original proposed S1 triage order — superseded by recorded triage

Recommended order by demo impact versus effort: **R01, R03, R02, R04, R05, R06,
R07, R08** (eight candidates, not eight authorized fixes). R01–R04 and R06 already
have PR coverage, sometimes partial; coordinate there rather than implementing twice
in #60. R05 needs a policy choice before altering labels. R07 is a small documentation
fix; R08 is an edge-case input-boundary fix whose effort must stay within the issue's
S1 definition. The lead may defer candidates. At the time of the original review, no triage call, approval or issue #60
selection had occurred; the follow-up above records the subsequent decision.

## Verification record and reproducibility

All commands ran in an isolated checkout of `edc45ee`, using synthetic data only.

| Check | Observed result |
| --- | --- |
| `python3 -m unittest discover -s tests -v` | 126 tests, OK, Python 3.15.2 |
| Exported `tests/test_ui.cjs` runner through Node REPL | 42 checks; mocked DOM only (the shell Node CLI was not available) |
| `python3 http_acceptance.py` | Nine checks; actual loopback requests, temporary synthetic DB, mocked AI |
| `python3 evaluate_extraction.py --self-check` | 32 runs, 32 perfect, 49 expected/matched, zero missed/extras/errors; scorer consistency only |
| `python3 app.py --help`; `python3 tests/fixture_server.py --help` | Both exit successfully and list `--port` |
| OS launch commands | macOS/Windows command text inspected; Python 3.12 and Windows/PowerShell execution not independently exercised |
| Browser / live AI / reachability diagnostics | Not run; no quota or external provider traffic used |

R01 reproduction: pass a synthetic item with `category='completed_context'`, the
quoted sentence as both note and evidence, `source_id='input'`, no due date and empty
uncertainty through `validate_output`, then apply the `/api/extract` retention condition.
Both apostrophe variants yield zero retained items at this snapshot. R04 uses the
same validator with `category='next_action'`, the two-sentence note shown above and
`time_window='next month'`. R08 uses `json.dumps(body, ensure_ascii=False,
separators=(',', ':')).encode()` to measure the same UTF-8 body shape as the UI;
it establishes the boundary mismatch without storing or transmitting the note.

## Privacy/security observations and limits

Extraction sends the entered note/date and source-contact context to OpenRouter;
suggestions send the selected contact/company context and, when enabled, up to six
recent linked notes. Validated model results and draft input are persisted locally;
discard marks a draft rather than erasing its content. Handover already warns about
disposable synthetic workspaces, retained audit data and unencrypted local storage.
Provider routing requests `require_parameters=True` and `data_collection='deny'`;
this review verified the outgoing configuration, not provider compliance.

The server binds to `127.0.0.1`; GET and POST validate the local Host, mutations also
require a per-process `X-Local-Token`. State returns the token to the local app; it
is not user authentication and does not protect against another local process.
Responses disable caching and set a restrictive CSP; UI text is inserted through
text nodes/textContent in the inspected rendering helpers. Request bodies are capped
and SQL uses bound parameters in the inspected mutation paths. Request logging is
suppressed; errors shown to the client are controlled messages. Ignore rules cover
credentials, SQLite and generated results. No broad security guarantee is inferred
from this skim; the concrete input-limit and reset-guidance findings are R08/R07.

Drafted with assistance from Codex (OpenAI), under the direction of the project author.
