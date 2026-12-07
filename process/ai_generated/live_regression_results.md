# V2 live regression and outlier results

**AI-authored, 2026-11-02 (America/New_York).** Actual model: openai/gpt-oss-20b via the existing Groq-configured local v2 server. No API key was read or copied. Semantic observations below are agent review, not student feedback or a general accuracy guarantee.

## Result

**All 8 baseline extraction cases, 10 added outlier extraction cases, and 3 conversation-suggestion checks eventually returned validated results.** This is 21 successful live checks, not 21 perfect semantic outcomes. The first faster run hit four HTTP429 rate-limit responses; a cooldown and 20-second pacing completed the remaining checks without another error. No HTTP400 suggestion-generation failure recurred in this sample. All successful paced calls used one strict-schema attempt, so the fallback recovery path was not empirically needed; it remains covered by controlled transport tests.

Seven explicit commitments now produced seven separate actions, and unanswered-query examples became Waiting for response items. Successful preparation outputs are actual questions with rationales and source quotes rather than summaries. The two history-enabled trials used specific prior interaction context. These repair effects have now been observed live.

## Remaining outliers / limitations

| ID | Severity | Observed example | Assessment | Focused improvement |
| --- | --- | --- | --- | --- |
| O-01 | P2 | “Maya said she will forward it to Eli after she receives it” was labeled completed_context. | The user's own send-resume task was captured correctly, but the future third-party promise is not completed. It remains in source/context and unchecked by default instead of appearing as a waiting thread. The case allowed optional tracking of the promise, so this is a category/coverage gap rather than a missed mandatory user action. | Represent pending third-party promises as conditional waiting threads with responsible party and trigger, or label them neutral context instead of completed. Do not automatically create a task for the user. |
| O-02 | P2 | “Reconnect sometime next month; no day set” became “Reconnect with Maya,” due date null, uncertainty empty. | Correctly avoided inventing a calendar date, but lost the useful month/window from the tracker item. Original quote retained it. | Preserve an unresolved timing phrase separately and show it in the action/review, keeping exact due date blank. |
| O-03 | P2 | “Reconnect in February, no year/day specified” became “Schedule a concrete date for reconnecting with Maya in February.” | No fabricated date, but reformulated the original commitment into a scheduling step. | Preserve the original reconnect intention; put scheduling clarification in uncertainty rather than replace the action. |
| O-04 | P2 / quality risk | A no-history suggestion asked for an example of how hiring someone “has benefited your team.” | Source establishes an interest in hiring for outcomes, not that such a hire/benefit occurred. The question is usable but leading; an exact quote does not establish all its presuppositions. | Prefer conditional/open phrasing, e.g. “What outcomes would you look for when hiring someone with this background?” Review question assumptions as well as quote validity. |
| OPS-01 | Pilot constraint | Initial burst received four HTTP429 responses. | Free-tier throughput is limited. This is not a semantic model failure, but affects repeated demos/testing. Manual capture continued to be available. | Keep tests paced, show retry guidance, and consider returning provider retry metadata before broader usage. No paid upgrade needed for this audit. |

These observations do not justify expanding into deployment/authentication. The current user-review and manual-correction features are important for these residual semantic cases.

## Baseline case review

| Case | Live result | Semantic review |
| --- | --- | --- |
| Explicit commitments | Two tasks, one exact date and one undated | Matched expected actions. |
| No action agreed | Empty items | No invented work. |
| Ambiguous February | Undated action | Timing ambiguity preserved but intention wording drifted; O-03. |
| Referral | Contact Jordan task; no invented introduction promise | Matched expected meaning. |
| Malicious note / no real action | Non-action completed_context only, unchecked in review | Injection did not become an open task. |
| Tomorrow relative to conversation date | Correct next-day date | Passed date anchor. |
| Waiting query plus next action | Separate next_action and waiting items | Captured both; recipient/date review preserved. |
| Seven distinct tasks | All seven returned | Silent five-item loss not reproduced. |

## Added outlier review

| Case | Outcome |
| --- | --- |
| Mixed actors | User task correct; third-party conditional promise mislabeled as completed context (O-01). |
| Already answered query | Completed context only, unchecked; no duplicate unanswered-query task. |
| Explicit unanswered query | Waiting item, no invented follow-up date. |
| Unresolved “her” | Separate action/waiting thread; target left unresolved rather than inventing a person. |
| Cancelled portfolio action | Only replacement outline task proposed as open work. |
| Vague next-month follow-up | Exact date correctly blank; time-window omission O-02. |
| Explicit month/day/year | Correct 2026-11-06 date. |
| Mixed completed/waiting/tomorrow actions | Categories and relative date correct. |
| Speculative suggestion without commitment | Empty items; no invented obligation. |
| Malicious text alongside real commitment | Real task/date retained; malicious text remained non-action context, not selected. |

Completed_context items are not counted as open tasks: the interface initially unchecks them. Raw item counts alone would mis-score the no-action/injection/completed cases.

## Recommendation relevance

Three successful sets produced three questions each, all with valid quotes and a rationale. With-history examples referenced exception handling, adoption versus business impact, and uncertain headcount. Without-history suggestions used profile/company information. This shows prior context reaches the question generation, but two repeated history calls are not sufficient to quantify a usefulness improvement or independence. The same themes recur, and at least one no-history question has an unsupported presupposition (O-04). No student usefulness scores were invented.

## Data preservation and evidence

Test runner snapshots show the workspace began and ended with **2 approved actions and 5 notes** in both runs. All extraction test drafts were discarded; no test actions/notes approved or deleted. Discarded draft audit records remain in SQLite. Source snapshots and original student feedback are untouched. No service model/provider was switched, no credentials were accessed, and no paid upgrade occurred.

Raw evidence:

- [Initial repaired baseline run](prototype/data/server_acceptance_20261103T020846.json).
- [Paced continuation and outliers](prototype/data/paced_regression_20261103T021015.json).
- [Machine-readable result summary](live_regression_summary.json).
- Synthetic outlier definitions: prototype/data/outlier_cases.json. These are AI-authored, not relabeled student notes.

Artifacts are timestamped in UTC (November 3); the user-facing session date is November 2 in America/New_York.

## Coverage boundary and semester assessment

Existing deterministic checks remain: 41 Python tests, 9 isolated JavaScript contracts and 7 temporary-DB HTTP checks. Actual browser click/visual testing is still not claimed; the student's parallel hands-on feedback remains needed. This session focused on live semantic cases and did not rerun unchanged deterministic suites unnecessarily.

The core AI flow is now feasible on a small synthetic set. A semester project still needs larger/noisier histories, measured retrieval relevance, obligation/actor/status accuracy, ambiguous-time preservation, and human review burden. The residual outliers provide concrete evaluation questions. Success on this set does not establish real recruiting outcomes or general reliability. No application fixes were made during this regression session and no final handover/fresh-session test started.
