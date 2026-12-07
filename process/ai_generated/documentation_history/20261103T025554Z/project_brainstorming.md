# Connection and conversation hub

## Current status — 2026-11-02

AI-authored status reconciliation: the local v2 prototype is implemented; deployment, authentication, and external databases remain deferred. Recorded checks: 41 Python tests, 9 isolated JavaScript contracts, 7 temporary-DB HTTP checks, and 18 live extraction scenarios plus 3 suggestion calls. Successful responses do not imply perfect semantic quality. See [live regression results](ai_generated/live_regression_results.md) for four remaining semantic outliers. Browser workflow validation and student usefulness ratings remain pending. Documentation cleanup, handover creation, and browser validation are now authorized. Historical sections below preserve the sequence of earlier decisions; their pending/no-key statements are superseded by this status.


**Status:** Student-confirmed Q4 pilot. Description copied unchanged from the final Q3 review; AI-authored synthesis of student inputs, not evidence of effectiveness or a finalized architecture. Submission of this exact wording has not been independently verified.

**What:** A simple assistant for students recruiting would turn user-entered conversation notes or uploaded transcripts into proposed follow-up actions and personalized conversation topics, connecting contacts, company-linked roles, user-assigned company priorities, and deadlines through company and contact views. **Why:** Disconnected spreadsheets and scattered notes make it easy to miss actions, overlook companies where networking has not started, or lose the context needed for meaningful relationships. **How:** Explore large-language-model information extraction and retrieval-augmented generation (RAG) over user-provided conversation, company, and profile context to suggest relevant actions and topics. AI suits interpreting unstructured notes and connecting prior context; ordinary rules can handle reminders. Sending messages, adding contacts, and setting deadlines require user review, and no automated LinkedIn access is assumed.

## Current scope

Critical-gap interview authorized. The student previously wanted to try note-to-approved-action; the minimum pilot scope is to be confirmed in the interview. Project research, prototyping, and implementation remain deferred. Semester depth will be assessed later through contextual suggestion quality and usefulness beyond a tracker or generic prompt; it is not yet established.

## Q4 interview decisions — 2026-11-02

- **Student-requested functionality:** Company-priority/deadline alerts and indicators that a company may need more networking attention. Exact rules and notification delivery are being clarified.
- **Student-selected data source:** AI-created synthetic inputs, clearly labeled and separate from student originals. Dataset creation has not started; current phase remains interview only.
- **AI assessment:** Simple visible rules can support these indicators without extra ML. Do not imply that unrecorded activity is absent in reality or that a flag establishes objectively insufficient networking.

## Q4 interview update — Alert behavior confirmed — 2026-11-02

- **Student-confirmed delivery:** In-app alerts, with red indicators on the tracker.
- **Student-confirmed triggers:** High-priority company with no recorded conversation; approaching application deadline with no recorded conversation; no recorded interaction for a user-set period.
- **AI-proposed presentation:** Add a short reason label alongside color. Configurable thresholds are proposed; no specific numbers approved yet. These flags reflect recorded data, not an objective measure of relationship quality.
- **Still open:** Local versus shared access, permitted model/API costs, and observable pilot success criteria. No research or prototype started.

## Q4 interview update — Hosted access and success criteria — 2026-11-02

- **Student-requested environment:** Shareable browser app; Render hosting with a free database preferred. Availability/limits are unverified pending authorized research. Student asks about profile/account complexity; authentication and private per-user records are not yet clarified.
- **Student-accepted demo checklist:** Review/edit extracted actions before saving; company/contact views persist approved records after reload; conversation suggestions use relevant prior context; synthetic examples correctly trigger all three attention rules with visible reasons.
- **Remaining blocking clarifications:** Account/sign-in and data-isolation expectations; AI API access and spending constraints. No single top-priority checklist item specified, which does not block proceeding once the above are answered.
- **Current boundary:** Interview only; no project research or prototyping. Hosted accounts are an added implementation requirement rather than a change to the project's underlying purpose.

## Interview complete — 2026-11-02

Basic sign-up/sign-in is sufficient. Student requests free AI initially and a later switch when a possible university API key becomes available; no key exists now. Provider and free-hosting feasibility are research questions, not verified capabilities. Confirmed requirements and accepted success criteria are consolidated in ai_generated/interview_summary.md; original responses are in human_inputs/interview_responses.md. Earlier open interview questions are superseded by that summary. Wait for authorization before research or prototyping.

## Research/proposal checkpoint — 2026-11-02

Focused research is complete for the initial MVP proposal. See ai_generated/research_notes.md and technical_proposal.md for sources, assumptions, architecture, dependency recommendations, and planned validation. Recommended: Django on Render, Supabase Postgres rather than expiring Render free Postgres, and Groq Free with a server-side API key. Proposed retrieval uses owned company/contact records rather than a vector database. All are AI recommendations pending student agreement; no prototype, live AI test, or deployment exists. Final handover and fresh-session testing are deferred per student instruction.

## Local prototype checkpoint — 2026-11-02

Student authorized a narrower local prototype: reviewable extraction, contextual suggestions, and feasible attention rules using synthetic data, with deployment/auth/external database deferred. Code and run instructions: ai_generated/prototype/. Broader architecture preserved in ai_generated/technical_proposal.md. Test guide: ai_generated/prototype_test_guide.md. Eighteen deterministic application tests pass; live AI accuracy/relevance remains untested because no provider key is configured. No final handover or fresh-session test begun.

## V2 repairs implemented — 2026-11-02

Student authorized the combined repairs. Local tracker/review and AI response contracts have been updated; current details in ai_generated/repair_verification.md. Observed checks: 41 Python tests, 9 isolated JS contracts, 7 temporary-DB HTTP checks pass. Existing data migration was verified on a copy; first startup backs up and migrates the actual local DB. Live repaired-model quality remains pending because the keyed server is offline. No deployment/auth/external DB or final handover.
