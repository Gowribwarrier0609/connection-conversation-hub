# Connection and conversation hub

The Connection and Conversation Hub helps students and other job seekers keep track of networking conversations, follow up on commitments, and prepare for their next meeting. The current prototype runs locally for a single user.

## How to use the Hub

1. **Capture.** Choose the contact, paste a dated note, and click **Save note**. Saving works without AI. Use **Try an example** for fictional sample text.
2. **Review.** After saving, click **Suggest follow-ups with AI**. Edit the proposals and approve only the ones you want. If you change the note, date, or contact, save again before requesting suggestions. **Add an action manually** remains available without AI; review and approve it before it enters the tracker. If no follow-ups are found, you can add one manually or close the review.
3. **Track.** Approved actions collect in the **Action tracker**. Filter by company, target connection, status, or search text. Use **Clear filters** to see everything again. A saved note or unapproved review does not add tracker items.
4. **Prepare.** Before your next conversation, generate questions grounded in your past notes and the company context.

To return to saved work, select its contact. Use **Open note** under **Saved conversation
notes**, or **Resume** under **Saved reviews**. A saved note with a matching pending
review also offers **Resume saved review**. Save review progress before leaving; only
selected items are saved to the tracker when you approve.

**Your own people and companies.** Use **Add contact** and **Edit this contact** next to the contact picker, and **Add company** and each company's **Edit** button under Company reminders. Nothing is created or changed until you click Save. If a name already exists exactly, the app asks whether it is the same person or company, and for a different one it asks you to add a detail to the name. AI features send a contact's details and notes to the AI provider, so use fictional data unless you are comfortable with that. To move a contact to another company (for example a person who changes jobs), choose the new company in **Edit this contact** and confirm. The contact's saved notes stay credited to the old company, so its reminders still count those conversations; new notes count for the new company, and existing actions keep their company tag. If you add a person who already exists under another company, the prompt can move them instead of adding them twice.

**Company reminders** explains why a company is highlighted. Set **Show upcoming deadlines within (days)** for application deadlines at companies with no saved conversation, and **Show companies with no conversation for more than (days)** for gaps since the latest saved conversation. Choose 1–365 days and click **Apply reminder settings**. Defaults are 14 and 30 days; these page settings are not saved to the database. Priority 1 companies with no saved conversation are also highlighted. These are reminders about recorded activity, not relationship ratings or notifications. Click a company name to filter its approved actions.

AI proposes and you decide: nothing becomes a tracker record until you approve it. AI features send relevant request context to the configured AI provider. Topics you mark as "do not raise" for a contact are stored in your local database and are also sent to the AI provider with every suggestion request for that contact; the model is told not to raise them, and any question that still uses a topic's words is left out. The app does not send messages.

## Local feedback

When you approve a review, the app records the original proposals, your edits,
exclusions and manual additions locally. Topic questions offer optional **Useful**
and **Not useful** ratings. Feedback does not change generation or approval.
See [local feedback](docs/local-feedback.md) for storage details and the
synthetic-only structural export command; original wording is never exported.

## Run locally

From a clone of this repository, run the server with Python 3.12. The app uses the Python standard library and creates a local SQLite database with fictional examples on first launch.

| Platform | Command |
| --- | --- |
| macOS | `python3.12 app.py --port 8766` |
| Windows | `py -3.12 app.py --port 8766` |

Open [the local app](http://127.0.0.1:8766). Keep the terminal open while using it and press Ctrl+C to stop it. Run one server per database and keep it on loopback. Each clone has its own local data, stored in `data/local.sqlite3`. To reset to the fictional seed data without losing your own, stop the server (Ctrl+C), **move the file aside to a uniquely named backup**, and start the app again; it then creates a fresh database with the fictional seed data. Do not delete the file. On Windows (PowerShell, from the project folder):

```powershell
Move-Item data\local.sqlite3 "data\local-backup-$(Get-Date -Format yyyyMMdd-HHmmss).sqlite3"
```

On macOS: `mv data/local.sqlite3 "data/local-backup-$(date +%Y%m%d-%H%M%S).sqlite3"`. To restore your own data later, stop the server, move the fresh `data/local.sqlite3` aside the same way, then move the backup back to `data/local.sqlite3` (for example `Move-Item data\local-backup-20261206-103000.sqlite3 data\local.sqlite3`). Backups stay untracked and are never committed. The seed deadlines and note dates are set relative to the first launch (deadlines 4, 7 and 12 days ahead), so a new database always shows upcoming deadlines; an existing database keeps the dates it was created with.

**Windows tip:** if you clone into a OneDrive folder, OneDrive can lock files and git's automatic cleanup may repeatedly ask "Deletion of directory ... failed. Should I try again?". Clone outside OneDrive (for example into `C:\Users\<you>\Code`) or run `git config gc.auto 0` in the clone.

## Enable AI features

AI extraction and conversation suggestions use OpenRouter and need a key. Manual capture and tracker browsing work without one. Each teammate uses their own key. To enable AI, stop the server and set your key privately in the same terminal you use to launch it. Never paste a key into chat, issues, or commits.

**macOS (zsh)**

```zsh
read -s 'OPENROUTER_API_KEY?Enter your OpenRouter API key privately: '
export OPENROUTER_API_KEY
python3.12 app.py --port 8766
```

**Windows (PowerShell 7.1 or later)**

```powershell
$env:OPENROUTER_API_KEY = Read-Host 'Enter your OpenRouter API key privately' -MaskInput
py -3.12 app.py --port 8766
```

**Windows PowerShell 5.1 (the default on Windows 10 and 11; `-MaskInput` is not available)**

```powershell
$secure = Read-Host 'Enter your OpenRouter API key privately' -AsSecureString
$env:OPENROUTER_API_KEY = [System.Net.NetworkCredential]::new('', $secure).Password
Remove-Variable secure
py -3.12 app.py --port 8766
```

The default model is `openai/gpt-oss-20b`. Set `OPENROUTER_MODEL` to override it. An optional `OPENROUTER_REASONING_EFFORT` (`low`, `medium` or `high`) is off by default; low effort was faster and cheaper but less accurate in testing (see `docs/evaluation.md`, issue #30). [`.env.example`](.env.example) lists the variables. The app reads them from the process environment and does not load `.env` files. The key lasts only for that terminal session.

A fast network failure (DNS lookup, connection reset, TLS hiccup) is retried once, after a one-second pause for a DNS failure; if the retry also fails you see the usual connection message. A timeout is not retried, because in testing the calls that hung once hung again on the retry (see `docs/evaluation.md`, issue #45). HTTP errors, a rejected key and a certificate that fails verification are never retried. An optional `OPENROUTER_TIMEOUT_SECONDS` (2 to 120, default 35) sets how long one call waits.

## Develop and test

The prototype and working documents carry forward relevant progress from the initial feasibility work. The team will review the scope, design, implementation, and evaluation together and revise them as the project develops.

Run `python3.12 -m unittest discover -s tests -v`. On Windows, replace `python3.12` with `py -3.12`. See [Contributing](CONTRIBUTING.md) for the branch and review workflow.

1. [Product](docs/product.md) covers the user problem, workflow, and scope.
2. [Architecture](docs/architecture.md) follows notes through extraction, review, storage, and retrieval.
3. [Evaluation](docs/evaluation.md) covers how to test and what the recorded checks established.
4. [Decisions](docs/decisions.md) explains why the prototype took its current shape.
5. [Background research](docs/background-research.md) records competitor overlap, differentiation, and possible evaluation tools.
6. [Progress](docs/progress.md) preserves the project lead's directions and evidence boundaries; [Handover](handover.md) provides continuity and test-runner guidance.

## AI assistance acknowledgment

AI tools, including Codex and Claude Code, assisted in developing the prototype and drafting this documentation; project direction came from the project lead.
