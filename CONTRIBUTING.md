# Team workflow

1. In GitHub Desktop, select `main` and choose **Fetch origin**, then **Pull origin** if offered.
2. Create a branch such as `feature/action-extraction`, `feature/tracker-view`, or `feature/conversation-suggestions`.
3. Make a small focused change. Run the Python tests and manually check the feature in the browser.
4. Review the changed files in GitHub Desktop. Never include keys, local databases, personal notes or generated raw AI outputs.
5. Commit with a short description, then **Publish branch** or **Push origin**.
6. Open a pull request to `main`, explain the change and testing, and request a teammate review.
7. After review and passing checks, merge. Everyone then switches to `main` and pulls the combined version.

## Rules for `main` (team agreement)

GitHub cannot enforce these rules on our private repository's plan, so we follow them ourselves.

- **No direct pushes to `main`.** Every change goes through a branch and a pull request, including documentation.
- **One issue per branch.** Name it after the work, for example `feature/3-extract-uncertainty`, and put `Closes #N` in the pull request description.
- **Someone other than the author approves and merges.** Request a teammate's review. If the author is the only person available, wait or ask in the team chat rather than merging your own pull request.
- **Merge only when the `Python tests` check is green** and review comments are resolved.
- **Rebase or merge `main` into your branch before merging**, especially when others are editing `app.py`. Follow the merge order recorded in the issues when pull requests depend on each other.
- **Never force-push to `main` or delete it.** Force-pushing your own feature branch is fine before review starts.
- **Delete your branch after it merges,** then switch to `main` and pull.
- **Keep private data out of commits:** no API keys, no `.env` files, no local databases, no real contact or conversation data.

Ask a teammate for help with merge conflicts. Avoid independently changing the same part of `app.py` at the same time. Agree function names and data formats before building features that depend on each other.

Prefer fictional data in shared examples. Keep real conversation notes local. All AI-generated actions and contact additions must remain subject to explicit user approval.

Keep a short record in each pull request of your contribution and any AI assistance. During the course, use the [coursework guide](docs/coursework.md) to coordinate submissions and disclosures. GitHub Actions provides checks; it does not enforce review or block merging. Until repository rules are available, the team follows the rules above.

AI drafting acknowledgment: Codex drafted these collaboration instructions from the student's team plan. Claude Code drafted the rules for `main`.
