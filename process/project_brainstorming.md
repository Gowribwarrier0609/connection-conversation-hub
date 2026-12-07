# Connection and conversation hub

AI-authored synthesis of student inputs. Selected for Q4; Q3 is complete. The Q3 description below is preserved unchanged. It describes the broader idea, not a claim that every feature is implemented.

## Selected Q3 description

**What:** A simple assistant for students recruiting would turn user-entered conversation notes or uploaded transcripts into proposed follow-up actions and personalized conversation topics, connecting contacts, company-linked roles, user-assigned company priorities, and deadlines through company and contact views. **Why:** Disconnected spreadsheets and scattered notes make it easy to miss actions, overlook companies where networking has not started, or lose the context needed for meaningful relationships. **How:** Explore large-language-model information extraction and retrieval-augmented generation (RAG) over user-provided conversation, company, and profile context to suggest relevant actions and topics. AI suits interpreting unstructured notes and connecting prior context; ordinary rules can handle reminders. Sending messages, adding contacts, and setting deadlines require user review, and no automated LinkedIn access is assumed.

## Implemented Q4 scope

Local v2 Python/SQLite prototype: reviewable action and waiting-thread extraction, manual corrections/note saving, tagged action tracker with independent filters, recoverable saved reviews, duplicate/date/evidence checks, context-based conversation questions, and three rule-based attention indicators. Paste text is supported; uploads, separate role/contact CRUD, accounts, external DB and deployment remain deferred.

Recorded validation: 41 Python tests, 9 isolated JS checks, 7 temporary-DB HTTP checks; 18 live extraction scenarios plus 3 suggestion calls returned validated results after pacing. Four semantic outliers remain and visual browser validation is incomplete. [Current handover](handover.md) contains the evidence, limitations, and next steps.

## History and authorization

Current task: documentation reconciliation only; no research or prototype changes. Earlier interview/setup/proposal statuses are preserved in the [pre-reconciliation version](ai_generated/documentation_history/20261103T025554Z/project_brainstorming.md) and the [chronological log](ai_generated/brainstorming_log.md). Broader architecture remains a proposal, not current implementation. Parent Q3 and lending backup are untouched.
