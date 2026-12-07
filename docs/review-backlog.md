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

## Live check of December 6, 2026: improvements, not blockers

Found by the live check in [evaluation.md](evaluation.md#live-check-of-extraction-and-issue-6-parts-c-to-e-december-6-2026). None blocked closing #6 or #7. Recorded here, not as issues, by the project lead's decision.

1. **Validation failures on suggestions (cause unknown).** 5 of 31 first attempts failed validation; 2 failed again and showed an error (nothing saved). Compare with `main` before parts C to E (546116b) on Sam Ortiz and Jordan Lee requests to see whether the new prompt or `kind` field plays a part. The app keeps no reply content, so a comparison is the only way to tell.
2. **Three-statuses extraction.** One waiting item was typed actor "unclear" instead of "other" and one run returned 2 of 3 items. Extraction code was not changed by parts C to E. Belongs to #19.
3. **Do-not-raise does not refill.** With a marked topic the model returns about three questions, the safety net drops some, and 1 or 2 remain. The "up to five" prompt did not produce more live.
4. **Do-not-raise warning for extraction (C2).** Extraction does not yet warn when a proposed action mentions a marked topic.
5. **Broad questions that invite a marked topic** (for example "biggest challenges when planning migrations" with "migration delay" marked) are not caught by the literal matcher; documented limit.
6. **Purpose is a weak hint.** The follow-up purpose can still cite contact details only; get-to-know and role runs keep a scheduling question; with history off the follow-up purpose returned a question in 1 of 2 runs although the prompt says to return none.
7. **Question kinds are formulaic** (follow up, clarify, perspective in nearly every run).
8. **Do-not-raise control.** The control was uninformative (the model raised the topic unprompted in 1 of 4 runs); a contact whose notes make the topic more likely would test the rule better.
9. **Browser walkthrough with live AI on current `main`** was not repeated; the live check was API level, on the same endpoints.
