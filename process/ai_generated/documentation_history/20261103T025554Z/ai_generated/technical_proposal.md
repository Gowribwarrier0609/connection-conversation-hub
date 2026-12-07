# MVP technical proposal — Connection and conversation hub

## Current status — 2026-11-02

AI-authored status reconciliation: the local v2 prototype is implemented; deployment, authentication, and external databases remain deferred. Recorded checks: 41 Python tests, 9 isolated JavaScript contracts, 7 temporary-DB HTTP checks, and 18 live extraction scenarios plus 3 suggestion calls. Successful responses do not imply perfect semantic quality. See [live regression results](live_regression_results.md) for four remaining semantic outliers. Browser workflow validation and student usefulness ratings remain pending. Documentation cleanup, handover creation, and browser validation are now authorized. Historical sections below preserve the sequence of earlier decisions; their pending/no-key statements are superseded by this status.


AI-authored, 2026-11-02. **Status: broader proposed architecture retained; the student authorized a narrower local prototype, as recorded immediately below.** Sources and research limits: research_notes.md. Original requirements: ../human_inputs/interview_responses.md.

## Current student-authorized pilot adjustment — 2026-11-02

The student judged the research/proposal reasonable but explicitly prioritized AI feasibility over hosted infrastructure: reviewed extraction, context-aware suggestions, and feasible rule-based indicators; synthetic data and simplest local setup. Authentication, deployment, and external DB integration are deferred. Implemented pilot: Python standard-library local HTTP server, SQLite, local HTML/CSS/JavaScript, Groq provider call, evidence checks and transactional approval under prototype/. The Django/Render/Supabase architecture below remains a possible later path, not approved immediate infrastructure work. This is a purposeful scope reduction; migrating the prototype is not claimed to require no rewrite.

Current evidence and limitations: prototype_test_guide.md. Live AI is blocked by the absence of a provider key, so no model accuracy or relevance result is claimed. User feedback remains to collect. Final handover/fresh-session test deferred.


## Objective and recommended boundary

Test whether a recruiting student can turn conversation notes into approved follow-ups, prepare a context-aware next conversation, and see which target companies need attention. Keep the account, tracker, and all three confirmed attention rules in the first pilot. Demonstrate the workflow and measure AI errors rather than build a full CRM.

### Included

- Basic username/password sign-up, sign-in, and sign-out, with private per-user records. No social login. Proposed choice: usernames avoid making email delivery a dependency for a synthetic-data classroom trial; email verification/reset is not included initially and must be resolved before broader real-data use.
- One linked dataset with company and contact views. User sets company priorities; roles and application deadlines belong to companies. Each contact can have a current company and multiple recorded interactions. Retain the company at the time of an interaction so history is not silently reassigned when a contact changes jobs.
- Explicitly labeled synthetic scenario loader for each user's account, plus simple forms to add/edit companies, contacts, roles, interactions, and actions. Dataset plan: roughly six fictional companies, eight contacts, and twelve interactions, including repeated conversations, referrals, ambiguous dates, and examples for each flag. Data not generated yet.
- Paste notes or transcript text into a conversation record with a user-set conversation date. Optional plain-text transcript upload if straightforward. PDF parsing, audio transcription, bulk spreadsheet import, and external integrations deferred; this bounds initial formats without dropping the broader Q3 vision.
- AI proposes extracted actions, mentioned new contacts, and dates with evidence. User reviews/edits/selects proposals before approving saved contacts/actions/deadlines. Saving original notes is separate from approving proposed structured additions. Cancelling a draft must not change the approved tracker.
- Conversation preparation: show a small set of topics/questions supported by prior notes and user-provided company/contact context, with links to underlying records. Show missing context rather than invent details. No outbound messaging.
- In-app attention flags, red plus text reasons, computed on page load rather than background jobs. Proposed editable defaults: priority 1 means highest priority; deadline window 14 days; stale period 30 days. These are AI-proposed defaults, not established definitions of sufficient networking.

### Deferred

Email/push/calendar notifications, LinkedIn scraping, automatic sending, advanced contact enrichment, chatbots, team sharing, vector database, fine-tuning, paid resources, final handover, and fresh-session test. Production account lifecycle is beyond a synthetic-data classroom trial; do not call the pilot production-ready.

## Architecture recommendation

Browser → single Django app on Render → Supabase Postgres.
Django app → server-side AI provider adapter → Groq Free initially; later university-supported provider.

Use server-rendered pages with small JavaScript for review panels and view switching. Built-in Django authentication/session/CSRF mechanisms avoid introducing a second framework/auth provider. App checks ownership for every read/write and every retrieved source; compound relationship checks prevent attaching another user's contact/company via a modified request. Use a server-only application database connection, not a public Supabase browser API. Keep application tables out of exposed APIs or explicitly revoke unneeded public grants. Owner scoping still needs tests; it is not guaranteed by the framework.

Proposed source location: ai_generated/prototype/, keeping original inputs and frozen references separate. Local smoke tests may use SQLite; actual hosted persistence must use Postgres and must be tested there before claiming parity. No SQLite on Render ephemeral storage.

### Data model (minimal conceptual schema)

User; Company(owner, priority); Contact(owner, current company, role, relationship); Role(owner, company, deadline); Interaction(owner, contact, company-at-time, date, notes); Action(owner, company, optional contact/role, text, optional due date, status, source interaction); ReviewDraft(owner, candidate JSON, source interaction, state); UserSettings(deadline window, stale period).

Foreign keys alone do not establish same-owner relationships; validate these in every mutation. Approved draft application should be transactional and idempotent to avoid duplicate actions on repeated clicks. Extracted company/application deadlines are suggestions until explicitly approved. User-entered dates are manual decisions. Reject model source IDs outside the supplied context.

## Division of work

| Task | Mechanism | Reason |
| --- | --- | --- |
| Extract candidate actions/referrals and uncertainty | LLM + schema + evidence validation | Natural-language meaning is the AI task. |
| Select relevant prior records | Owner-filtered company/contact links, recency, optional keywords | Small corpus; transparent selection, no embedding dependency initially. |
| Suggest next conversation topics | Retrieved records + LLM, source-linked output | Tests whether prior context yields specificity. |
| Alerts, deadlines, priority ordering, persistence | Conventional rules/database | Reproducible behavior rather than subjective model judgment. |
| Approve and write records | Explicit user action + validated transaction | Model cannot silently alter tracker state. |

Retrieval-augmented generation is the architectural pattern here, not a separate magical component. No model-weight training. Strict JSON reduces formatting failures, not hallucinations or incorrect dates. Date interpretation uses the recorded conversation date; ambiguous month/year remains unresolved for user review.

## Attention rules and edge cases

1. Highest-priority company with zero recorded conversations → attention flag.
2. Active upcoming application deadline within the chosen window and zero recorded conversations → attention flag.
3. Company with a prior recorded interaction older than the chosen stale period → attention flag. Never-contacted companies use the first two flags rather than being falsely described as stale.

Show all applicable reasons without claiming actual absence of networking. Contact creation is not a conversation. Use date-only user-facing deadlines and a documented timezone convention. An overdue role can be labeled overdue separately, not silently treated as a future deadline; reject impossible dates. No ML score of relationship strength.

## External accounts and cost trade-offs

**Recommended:** Keep Render hosting, use Supabase free Postgres, and Groq Free for live AI. Three service accounts, but less custom account infrastructure because Django supplies app auth. Supabase is used only for DB hosting, not Supabase Auth. Free-tier quotas, cold starts, database inactivity pausing, and provider errors remain visible limitations. Confirm the free plan in each dashboard; no paid upgrade or automatic fallback to a paid model.

**Alternative:** All-Render app/database is simpler operationally but free DB expires after 30 days. User approval is needed for the recommended external-DB change. No accounts/resources or secrets have been created/configured. Credentials belong in environment settings, never in notes, prompts, source control, screenshots, or client bundles.

If keys are absent, app can still test tracker/alerts/auth and display AI unavailable. That is partial validation only. Do not implement simulated AI as if it demonstrated live functionality. Provider switch requires new credentials, model configuration, response-schema compatibility, and repeated quality tests.

## Proposed validation plan (not results)

**Conventional checks:** user A cannot access/change B's records or retrieve their notes, including by guessed IDs and altered relationship fields; sign-in/out; persistence across reload/restart; all three flags and boundary cases; review/cancel/approve semantics and duplicate-approval protection; no silent writes from model output; missing-key, timeout, malformed-response, and quota-error paths. Use deterministic isolated provider fixtures only for automated app tests, clearly labeled and excluded from live quality claims.

**Live AI checks:** a small held-out synthetic set, separate from prompt-tuning examples, with expected actions/evidence/dates. Report action precision/recall, unsupported-action and wrong-date counts, valid evidence links, latency, and failures. Include a no-action conversation, ambiguous timing, an introduction referral, and a note containing malicious instructions. Compare topic suggestions using the same model with versus without relevant history; ask the student to rate groundedness, specificity, and usefulness. Proposed initial bar: all conventional ownership/approval/alert cases pass; all shown evidence IDs are valid; no fabricated deadlines auto-saved; manually inspect every generated suggestion. Numeric AI-quality thresholds should be set after a small baseline run, not invented as proven performance.

Synthetic-only results show functional feasibility, not recruiting outcomes, long-term relationship quality, or peer adoption. Hosted validation remains incomplete without configured real services.

## Semester-depth assessment

Basic extraction plus CRUD is a pilot. Stronger semester work could study retrieval relevance under long/noisy histories, ambiguity and abstention, context-aware suggestion quality versus generic prompts, and review effort/error correction. The existing products already overlap substantially; novelty is not assumed. Stop expanding features when the pilot exposes whether these questions are worth pursuing.

## Decision requested before implementation

Approve or revise this bounded MVP and single-app architecture. Specifically: allow Supabase instead of expiring Render free Postgres, and a Groq Free account/key for live AI. Other defaults above are proposed and may be edited; no additional feature interview is needed unless the student wants a scope change. Once agreed, build and validate locally, then arrange service configuration and hosted testing with the student's involvement. No final handover or fresh-session test.
