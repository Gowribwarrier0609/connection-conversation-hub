# Issue #59 review backlog

Original snapshot: `edc45ee`; status refreshed against `870392a` on December 6, 2026. This is the single backlog;
no new issues were created. See [review-findings.md](review-findings.md) for evidence,
coverage, verification limits and the separate S1 triage candidates.

- **R09 — originally S2; done in #68 (closed #60):** The `FUTURE_PROMISE` comment now says the flag both warns (uncertainty note, review defaults the item to Waiting) and decides which completed items survive the new-extraction filter. Comment-only; the parsed code is unchanged. Kept for traceability.
- **R10 — originally S2; handover portion upgraded to S1 in triage:** Handover updates merged in #63. Remaining backlog: correct product’s save-first workflow sentence (5–10 min); preserve dated historical results.
- **R11 — S2, 20–30 min for inventory/check design:** Define ownership/canonical semantics for the four extraction datasets and a shared-label consistency audit. The 22 duplicate note groups are not themselves errors; reconcile unintended differences. #58 fixes only one label. Defer larger consolidation.
- **R12 — S2, 10–15 min for documentation:** Make Python-only CI coverage explicit; distinguish fixture/scorer checks from browser/live evaluation. Consider UI/HTTP CI separately.
- **R13 — S2, 15–25 min:** Date outlier provenance and map the four historical semantic cases to their latest evidence and remaining gaps. The list exists; no missing-list repair is needed.
- **R14 — S3, 2–4 hours:** Consider separating transport, validation and persistence only when necessary. Preserve transaction/API behaviour; do not refactor for issue #59/#60.

- **R08 — originally S1, deferred at triage, demonstrated boundary now fixed:** #46 raised the bounded request budget and added passing tests for 12,000 four-byte characters and 100 sectioned proposals. Keep the historical disposition for traceability; further frontend guidance is separate and is not claimed implemented.
- **Lead-reported invalid identifier types — later, estimate 30–60 min after reproduction:** Gowri's triage comment reports unhandled errors for list/object `contact_id` or `company_id` values at six endpoints, not reachable through the UI. Independently reproduce before scoping validation changes; this rerun did not establish endpoint-specific results.
- **Lead-reported legacy label format — later, estimate 30–60 min:** `data/outlier_cases.json` uses an older format that the scorer cannot read directly. Define/document an adapter or supported input boundary without silently changing historical expectations. Not independently reproduced in this rerun; preserve the distinct dataset roles from R11.

[Gowri’s triage](https://github.com/Gowribwarrier0609/connection-conversation-hub/issues/59#issuecomment-7463388978) selected the #60 work and requested these reports be pushed. R15 (live-run attribution) was added during triage and corrected by #63; it is not an outstanding backlog item.

Drafted with assistance from Codex (OpenAI), under the direction of the project author.
