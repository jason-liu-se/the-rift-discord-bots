---
name: pre-pr
description:
    Pre-PR checks for The Rift Discord bots. Runs the Black check and the tests,
    then a code review of the branch. Use before committing a feature or
    opening a pull request.
---

Run every check below, even if an earlier one fails, then report.

## 1. Automated checks

Run these one at a time with the virtual environment's Python and capture each
result (pipe long output through `tail` for the summary and failures):

```bash
python -m black --check src tests
python -m pytest -q
```

Then the extra checks the branch's risk tier needs (`.claude/docs/workflow.md`
"Risk"): for Medium and up, grep for every caller of changed shared code
(helpers, `mongo_utils`, views, `PymongoManager`), including through wildcard
imports, and check each still works. A new or renamed command needs its help
Markdown.

## 2. Code review

Use the `code-reviewer` agent to review the current branch against its base,
including any uncommitted changes. If the changes touch `_allowed_roles`,
ticket balances, trades, reward redemption, or Mongo queries built from user
input, also run `/security-review`.

## 3. Report

Give one short summary:

- **Checks:** pass or fail for each command. For failures, quote the relevant
  error lines.
- **Review:** the findings, most severe first.
- **Risk:** the tier and your confidence, with the evidence behind it.
- **Manual test:** what the user should try in the test server, if anything.
- **Verdict:** ready for a PR, or the list of things to fix first.

Fix failing checks and Critical or Important findings that are in the branch's
scope, then re-run the affected checks. List the rest in the report (and the PR)
for the user to decide.
