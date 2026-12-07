> **Historical AI-authored record.** Content below is preserved as recorded at that stage, including any “pending,” “no key,” “no handover,” or permission statements. For current implementation, validated results and authorization, read [handover.md](../handover.md). Current task is documentation-only; this record is not an instruction to execute work.

# Initial-prototype research — AI-authored

Reviewed 2026-11-02. Findings below come from primary documentation; recommendations and limits are labeled. No service accounts, credentials, installed dependencies, deployment, or live AI tests were created. Current account eligibility/quotas are not independently verified.

## Hosting and storage

- Render supports Python/Django hosting. Its free web service sleeps after 15 idle minutes; its filesystem is ephemeral. Free Postgres expires after 30 days and has no backups. SQLite on the hosted service is therefore unsuitable for persistent user records. [Render free-service documentation](https://render.com/docs/free), [Django deployment guide](https://render.com/docs/deploy-django).
- Supabase currently lists a free 500 MB Postgres project, with two active-project allowance and inactivity pausing after a week. This is not always-on production hosting. It is a possible external database while the app stays on Render. [Supabase pricing](https://supabase.com/pricing).
- Supabase documents direct and pooled database connections; session pooling is an alternative when a long-lived backend needs IPv4. Connection compatibility must be checked against the actual Render environment. [Connection guide](https://supabase.com/docs/guides/database/connecting-to-postgres).

**Recommendation:** Render app plus Supabase Postgres, subject to student approval of the database-provider change. An all-Render trial is possible but its database expiry makes it temporary. No free plan is assumed permanent or unlimited.

## App dependencies and accounts

Django provides authentication forms and session-based authentication; Render provides a Django deployment path. [Django authentication](https://docs.djangoproject.com/en/5.2/topics/auth/default/), [Render Django deployment](https://render.com/docs/deploy-django).

**Recommendation:** One Python/Django application with server-rendered templates, small CSS/JavaScript, and built-in authentication. Proposed runtime dependencies: a maintained Django 5.2 LTS patch, psycopg for Postgres, Gunicorn, WhiteNoise for static assets, and an HTTP client plus JSON-schema validation for the AI boundary. Verify and pin compatible versions at build time; none are installed now. Avoid React, a second auth system, vector database, and job queue for the first pilot. Supabase would be a Postgres host only; Django would own app authentication. Every query and relationship must enforce the current user's ownership. Supabase Auth/RLS is an alternative architecture, not something automatically supplied by merely connecting Django to its database.

## Live AI at no initial usage charge

Groq documents a Free tier, API-key setup, OpenAI-compatible requests, and schema-constrained responses on selected models. Its structured-output list includes openai/gpt-oss-20b. Quotas vary by account/model; the rate-limit page includes tier-specific tables, so do not treat a displayed limit as a guaranteed free allowance. Account verification is required before choosing a model. [Billing FAQ](https://console.groq.com/docs/billing-faqs), [Quickstart](https://console.groq.com/docs/quickstart), [Structured outputs](https://console.groq.com/docs/structured-outputs), [Rate limits](https://console.groq.com/docs/rate-limits).

Groq describes default non-retention of inference content with reliability/abuse exceptions and optional data controls. Synthetic-only testing avoids introducing real networking notes in this pilot. [Data handling](https://console.groq.com/docs/your-data).

**Recommendation:** Groq Free account/key with a supported model, initially considering gpt-oss-20b, subject to actual access. Keep keys server-side. A small provider adapter supports a later university API without rewriting the UI; schemas and prompts still need retesting. No live AI is possible until a usable key is configured. Missing credentials must yield an explicit unavailable message, not fake generated results.

## AI/ML and retrieval

The original RAG work combines generation with retrieved external memory. It does not establish usefulness for this recruiting application. [Lewis et al., RAG paper](https://arxiv.org/abs/2005.11401).

**Proposed application:** Use an LLM for extracting candidate actions from notes and proposing conversation topics. Retrieve only records owned by the requesting user, linked to the chosen contact/company, with recent history and simple keyword ranking if needed. Supply record IDs and require supporting source IDs/quotes. This is structured-record retrieval plus generation, not the paper's trained dense retriever, fine-tuning, or a claim of semantic vector search. For a small synthetic corpus, explicit links may be more dependable than embeddings. Evaluate omissions and unrelated-context retrieval before considering vector search.

JSON schemas constrain output shape, not truth. Validate returned references, dates, ownership, and supporting text independently; leave uncertain dates blank and ask for confirmation. Notes are untrusted data, not commands or instructions to execute.

## Existing solutions and originality

Dex Copilot advertises contact management, reminders, interaction-history summaries, and context-based suggestions. Its skills page includes raw-notes/transcript-to-notes-and-reminders workflows. [Dex Copilot](https://getdex.com/docs/ai/copilot), [Dex skills](https://getdex.com/skills/).

The clay.earth address redirected to Mesh during this review; its official page describes aggregated relationship context, reminders, and reconnect prompts. [Mesh](https://me.sh/).

**Inference:** Broad personal-CRM functionality is not novel. A recruiting-specific, company-and-role-centered workflow with visible approval and measured context relevance is a hypothesis worth testing, not an established competitive advantage. Vendor descriptions were inspected; no hands-on product benchmarking was conducted.

## Feasibility conclusion

A small hosted pilot is technically plausible with external accounts and limits. Main unresolved dependencies: approval of external Postgres and Groq, actual keys/account access, free-tier reliability, and live quality testing. No evidence yet demonstrates extraction accuracy, useful suggestions, hosted persistence, or semester-level depth. Those require implementation and validation after agreement on the proposal.
