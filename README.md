# Connection and conversation hub

A student project that turns networking notes into proposed follow-up actions and suggests conversation questions using contact and company context. AI proposals require user review before being added to the tracker.

## First time setup

1. Accept the GitHub repository invitation using your own GitHub account.
2. Install Python 3.12 and GitHub Desktop if you do not already have them.
3. In GitHub Desktop, choose **File → Clone repository**, select this repository, and choose a folder on your computer.
4. Open a terminal in the cloned folder. On macOS, run `python3 app.py --port 8766`. On Windows, run `py -3.12 app.py --port 8766`.
5. Open **http://127.0.0.1:8766** in your browser. Keep the terminal running; press Control-C to stop the server.

There are no pip packages to install. The first launch creates a local SQLite database with fictional example contacts. Each teammate has a separate local database. GitHub shares code, not the running website or saved tracker records.

## Enable AI features optionally

Manual note capture and tracker browsing work without an API key. AI extraction and suggestions require your own Groq API key, configured privately on your computer. Do not paste keys into chats, code, commits, screenshots or pull requests.

On macOS with zsh, stop the server and enter:

```zsh
read -s 'GROQ_API_KEY?Enter your Groq API key privately: '
export GROQ_API_KEY
python3 app.py --port 8766
```

On Windows PowerShell, stop the server and enter:

```powershell
$env:GROQ_API_KEY = Read-Host 'Enter your Groq API key privately' -MaskInput
py -3.12 app.py --port 8766
```

`-MaskInput` requires PowerShell 7.1 or later. Use a current PowerShell version for this command. A configured key is not proof of successful provider access; availability and quota depend on your account.

The `.env.example` file documents the variables only. The app does not load `.env` files automatically. The default model is `openai/gpt-oss-20b`; optionally set `GROQ_MODEL` in the same terminal to change it.

## Work together

See [CONTRIBUTING.md](CONTRIBUTING.md). Each teammate owns a feature branch and opens a pull request. Agree feature assignments together; suggested areas are extraction, tracker usability, and conversation suggestions/evaluation.

Do not run multiple copies of the server against the same local database. Keep this single-user prototype on `127.0.0.1`; it has no shared accounts or public hosting setup.

## Check changes

```sh
python3 -m unittest discover -s tests -v
```

On Windows, replace `python3` with `py -3.12`. These tests use temporary databases and mocked provider responses. They do not measure live AI quality or verify browser appearance. GitHub Actions runs the Python tests for pushes and pull requests without API keys.

## Files

- `app.py`: local server, database, AI calls and approval logic.
- `static/`: browser interface.
- `data/`: curated synthetic fixtures; generated databases and outputs are ignored.
- `tests/`: application and isolated UI contract tests.
- `.github/`: automated checks and review templates.

## Current limitations

The existing prototype needs better extraction accuracy and a clearer tracker view. Historical live testing identified four semantic outliers involving waiting/completed status, vague timing, ambiguous intentions and unsupported assumptions in questions. These remain unresolved. Do not treat evidence quotes or valid JSON as proof of correctness. Peer testing and a held-out evaluation are planned; no general accuracy or recruiting-outcome claim is made.

Detailed project objectives, team assignments and TA feedback can be added later. No software license is granted by this repository; the team can decide licensing separately.

## AI assistance acknowledgment

Codex assisted with drafting setup documentation, repository configuration, and development of the initial prototype. Project direction and reported manual-testing feedback came from the student. Runtime suggestions are generated through Groq and require user review. This acknowledgment does not imply that teammates have reviewed all code or documentation.
