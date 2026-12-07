# Technical proposal — implemented versus deferred

AI-authored reconciliation. [Handover](../handover.md) is the current resume source; [research notes](research_notes.md) preserve the earlier primary-source investigation. No further research or prototype changes in this cleanup.

## Implemented local architecture

Browser → Python standard-library loopback server → SQLite; server → Groq API for actual extraction and conversation questions. UI is local HTML/CSS/JavaScript. User configures GROQ_API_KEY in the server environment; recorded model is openai/gpt-oss-20b. Manual capture works without inference. No general interchangeable-provider abstraction is claimed; only Groq is implemented.

LLM: interpret notes into next_action / waiting / completed_context proposals, and generate question+rationale+evidence outputs. Linked-record retrieval: selected contact/company and up to six recent conversation notes, with source IDs; no embeddings/vector service or model training. Conventional logic: SQLite persistence, validation, explicit approval, duplicate prevention, filters, progress states and attention rules.

User-approved action creation persists company/target and source associations. New contacts require explicit checkbox consent. Pending review progress can be saved/restored; unsaved edits have a navigation warning. Extraction safety metadata warns on incompleteness/truncation; a supported quote/date does not guarantee semantic correctness.

## Deferred broader architecture

Earlier proposal: one Django app on Render, external Supabase Postgres, basic accounts and ownership controls, plus replaceable AI provider configuration. This remains a possible future design, not the current stack or approved immediate next work. Earlier research noted Render free-DB expiry and free-provider quotas; these are historical findings, not newly reverified prices/terms.

Authentication/isolation, hosting/deployment, external DB integration, general role/contact CRUD, uploads/PDF/audio, integrations and notifications are unimplemented/deferred. The broader idea may use company-linked roles, but the local prototype currently has synthetic company deadlines rather than a full role-management model.

## Validation and next decisions

41 Python, 9 isolated JS, 7 HTTP checks recorded. Live repaired evaluation: 18 extraction cases, 3 suggestion calls; four semantic outliers remain. [Live report](live_regression_results.md) distinguishes meaningful results from HTTP/schema success. No browser pass, general efficacy, or final semester suitability is claimed.

Current permission is documentation only. Suggested future work is student manual validation, then a focused actor/status/timing/question-assumption repair and held-out evaluation if authorized. Add infrastructure only after assessing actual usefulness and correction burden.

## Preserved full proposal

The complete pre-reconciliation document, conceptual schema, alternatives, original included/deferred lists and validation plan are retained [here](../ai_generated/documentation_history/20261103T025554Z/ai_generated/technical_proposal.md). Historical “no key,” “await approval,” and “handover deferred” statements there describe prior stages, not current instructions.
