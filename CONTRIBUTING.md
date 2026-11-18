# Team workflow

1. In GitHub Desktop, select `main` and choose **Fetch origin**, then **Pull origin** if offered.
2. Create a branch such as `feature/action-extraction`, `feature/tracker-view`, or `feature/conversation-suggestions`.
3. Make a small focused change. Run the Python tests and manually check the feature in the browser.
4. Review the changed files in GitHub Desktop. Never include keys, local databases, personal notes or generated raw AI outputs.
5. Commit with a short description, then **Publish branch** or **Push origin**.
6. Open a pull request to `main`, explain the change and testing, and request a teammate review.
7. After review and passing checks, merge. Everyone then switches to `main` and pulls the combined version.

Ask a teammate for help with merge conflicts. Avoid independently changing the same part of `app.py` at the same time. Agree function names and data formats before building features that depend on each other.

Prefer fictional data in shared examples. Keep real conversation notes local. All AI-generated actions and contact additions must remain subject to explicit user approval.

Keep a short record in each pull request of your contribution and any AI assistance. During the course, use the [coursework guide](docs/coursework.md) to coordinate submissions and disclosures. GitHub Actions provides checks; it does not enforce review or block merging unless repository rules are configured separately.

AI drafting acknowledgment: Codex drafted these collaboration instructions from the student's team plan.
