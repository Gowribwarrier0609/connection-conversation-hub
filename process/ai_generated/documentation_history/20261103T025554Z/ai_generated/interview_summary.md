# Q4 interview summary — AI-authored

## Current status — 2026-11-02

AI-authored status reconciliation: the local v2 prototype is implemented; deployment, authentication, and external databases remain deferred. Recorded checks: 41 Python tests, 9 isolated JavaScript contracts, 7 temporary-DB HTTP checks, and 18 live extraction scenarios plus 3 suggestion calls. Successful responses do not imply perfect semantic quality. See [live regression results](live_regression_results.md) for four remaining semantic outliers. Browser workflow validation and student usefulness ratings remain pending. Documentation cleanup, handover creation, and browser validation are now authorized. Historical sections below preserve the sequence of earlier decisions; their pending/no-key statements are superseded by this status.


## Status

Interview sufficiently complete for the next research/proposal phase, pending student authorization. No project research, dataset generation, dependencies, or prototype has begun. One narrow official-documentation check answered the student's Codex/API-access question; it did not select a provider. Raw responses are in ../human_inputs/interview_responses.md.

## Student-confirmed requirements

- Project: Connection and conversation hub.
- Shareable browser app; Render and a free database preferred. Hosting capabilities/limits are not verified.
- Basic sign-up/sign-in is sufficient. Social login is deferred. Per-user private records are the intended account model from the preceding question; isolation must be verified in the eventual prototype.
- Synthetic inputs requested; no real contacts/notes required now. All generated examples must be labeled AI-generated and separate from student inputs.
- Review/edit extracted actions before saving; linked company/contact views; company-linked roles; user-assigned priorities; records persist after reload; conversation suggestions reference prior context.
- In-app alerts with red tracker indicators: high-priority company/no recorded conversation; approaching deadline/no recorded conversation; no recorded interaction for a user-set period. Exact thresholds remain configurable proposed defaults for later review. Add textual reasons alongside color.
- No messages, contact additions, or deadlines without user review/approval; no account integrations assumed.
- AI access: no API key currently; possible university key later is unconfirmed. Student requests free AI initially and the ability to switch later. Existing Enterprise Codex subscription is not proof of app API entitlements.

## Accepted success checklist

1. Extracted actions can be reviewed and edited before saving.
2. Company/contact records persist after reload.
3. Suggested conversation topics use relevant prior context.
4. Synthetic examples trigger all three attention rules with visible reasons.

**Additional AI-proposed checks from account requirement:** Separate users cannot read/change each other's records. Saved records/actions respect approval boundaries. These extend verification to the requested account model; do not assert that tests exist or have passed.

## Proposed technical direction — not an implemented architecture

Keep the app's AI calls behind a small provider interface so a university-backed API can replace an initial provider with minimal change. Provider substitution still needs output, prompt, and quality checks; it is not guaranteed to be only a key change.

During authorized research, verify a real no-cost inference option, including authentication, quotas, hosting compatibility, and data terms, alongside Render/database constraints. Free inference may still require its own API key/account. Do not promise unlimited free service. If none fits, present the limitation and ask the student to choose a supported route. Do not silently replace live AI with predetermined responses. An explicitly labeled simulation can test workflow but cannot demonstrate AI quality and requires a separate decision.

## Access clarification source

[Official OpenAI authentication documentation](https://learn.chatgpt.com/docs/auth), consulted 2026-11-02: ChatGPT-sign-in Codex access and general app API access are distinct; general API calls use Platform API keys. Enterprise Codex automation tokens are for trusted workflows, not a substitute inference backend for a public app. No credentials or organization settings were inspected.

## Interview stop and remaining work

No more interview questions needed now. Provider/free-tier feasibility, exact stack/model/auth choices, synthetic test cases, default thresholds, and evaluation details should be resolved by research and proposal rather than speculative questioning. Semester-level depth remains unproven and should be assessed through contextual suggestion quality/usefulness beyond basic extraction and tracking.

Next: student authorization for research/technical proposal. Research is not authorization to deploy, create paid resources, or start prototyping unless the student includes those steps.
