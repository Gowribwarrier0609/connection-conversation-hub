# Connection and conversation hub

The Connection and Conversation Hub helps students and other job seekers keep track of networking conversations, follow up on commitments, and prepare for their next meeting. The current prototype runs locally for a single user.

## How to use the Hub

1. **Capture a conversation.** Select the contact you spoke with and paste a dated note. Save it directly or ask the app to suggest follow-ups.
2. **Review proposed follow-ups.** Edit the wording, status, due date, company, or target contact. Approve the items you want to save. You can also add actions manually.
3. **Work through your tracker.** Filter by company, contact, status, or search text. Use company flags to spot approaching deadlines and gaps in outreach.
4. **Prepare for the next conversation.** Generate questions using contact and company details and recent notes for the selected contact.

Manual capture and tracker browsing work without AI. Enabling AI sends relevant request context to Groq. AI proposals require your approval before they become tracker records. The app does not send messages.

## Run locally

From a clone of this repository, run the server with Python 3.12. The app uses the Python standard library and creates a local SQLite database with fictional examples on first launch.

| Platform | Command |
| --- | --- |
| macOS | `python3 app.py --port 8766` |
| Windows | `py -3.12 app.py --port 8766` |

Open [the local app](http://127.0.0.1:8766). Keep the terminal open while using it and press Ctrl+C to stop it. Run one server per database and keep it on loopback. Each clone has its own local data.

## Enable optional AI features

Manual capture and tracker browsing work without a key. Extraction and conversation suggestions use Groq. To enable them, stop the server and configure your key privately in the same terminal you use to launch it.

**macOS (zsh)**

```zsh
read -s 'GROQ_API_KEY?Enter your Groq API key privately: '
export GROQ_API_KEY
python3 app.py --port 8766
```

**Windows (PowerShell 7.1 or later)**

```powershell
$env:GROQ_API_KEY = Read-Host 'Enter your Groq API key privately' -MaskInput
py -3.12 app.py --port 8766
```

The default model is `openai/gpt-oss-20b`. Set `GROQ_MODEL` to override it. [`.env.example`](.env.example) lists the variables. The app reads them from the process environment.

## Develop and test

The prototype and working documents carry forward relevant progress from the initial feasibility work. The team will review the scope, design, implementation, and evaluation together and revise them as the project develops.

Run `python3 -m unittest discover -s tests -v`. On Windows, replace `python3` with `py -3.12`. See [Contributing](CONTRIBUTING.md) for the branch and review workflow.

1. [Product](docs/product.md) covers the user problem, workflow, and scope.
2. [Architecture](docs/architecture.md) follows notes through extraction, review, storage, and retrieval.
3. [Evaluation](docs/evaluation.md) covers how to test and what the recorded checks established.
4. [Decisions](docs/decisions.md) explains why the prototype took its current shape.
5. [Background research](docs/background-research.md) records competitor overlap, differentiation, and possible evaluation tools.
6. [Progress](docs/progress.md) preserves the project lead's directions and evidence boundaries; [Handover](handover.md) provides continuity and test-runner guidance.

## AI assistance acknowledgment

Codex helped develop the initial prototype and draft and consolidate these docs. Project direction and reported manual feedback came from the project lead. The app generates optional suggestions through Groq for user review.
