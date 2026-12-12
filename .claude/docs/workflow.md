# Workflow

How a task goes from branch to merged PR, and how much of the user's attention
it needs. The `orchestrate` skill runs this across parallel agents; the `pre-pr`
skill runs the checks and review for one branch.

## Risk

Risk decides where the user must be in the loop. Spend their attention on what
could do real damage, and let confident, low-risk work flow through. Rate each
task before starting it; the highest factor sets its **tier**.

| Factor        | Low                                                  | High                                                                                                                                   |
| ------------- | ---------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------- |
| Blast radius  | One command handler and its tests, its help file     | Shared code: `bot.py`, `bot_main.py`, `helpers/command_helper.py`, `helpers/message_utils.py`, `ui/common/`, `managers/`, `mongo_utils` |
| Reversibility | A revert fixes it                                    | Lingers after a revert: stored documents (ticket balances, rewards, schedules), command names synced to Discord, dependencies          |
| Sensitivity   | Docs, help text, an embed's wording                  | `_allowed_roles`, ticket balance or trade logic, reward redemption, Mongo queries built from user input, scheduled posting              |
| Clarity       | Ready plan, existing pattern                         | Vague plan or a new pattern                                                                                                            |

After the work is done, rate your **confidence** (High / Medium / Low), backed
by evidence: tests that fail when the behaviour breaks, a manual run in the test
server. Confidence can only move a task up a tier, never down: Medium moves it
up one, Low makes it High.

| Tier   | User before starting | Checks                                                                         | Review                                                     | User before merge                                                     |
| ------ | -------------------- | ------------------------------------------------------------------------------ | ---------------------------------------------------------- | --------------------------------------------------------------------- |
| Low    | —                    | `black --check`, tests                                                         | `code-reviewer`                                            | None into a feature branch if confidence is High, CI and review clean |
| Medium | —                    | + every caller of changed shared code checked                                  | `code-reviewer`                                            | Reviews the PR                                                        |
| High   | Approves the plan    | + ask the user for a manual run in `TEST_DISCORD_SERVER` where tests can't reach | + `/security-review` if sensitive, a read of the full diff | Reviews the draft PR and approves the merge                           |

The tests need no services, so every tier runs the whole suite. Agents don't
start the bot themselves: it would connect to the real database and Discord
with the user's token.

## Branches and PRs

- Work on a branch, never `main`: `<type>/<issue>-<slug>` (`feature/14-…`,
  `fix/…`, `refactor/…`, `docs/…`; drop the issue number when there's none).
  Sub-issues branch from, and open PRs into, the parent issue's branch.
- When a task is done and verified, commit in logical steps (one concern each),
  push, and open a PR without waiting to be asked; the PR is the review. Open it
  as a draft when the tier is High or confidence is Low. The body:

    ```markdown
    Closes #<n>.

    ## Summary

    - <what changed, by feature>

    ## Decisions

    - <choices the issue left open, and why>

    ## Testing

    - **Ran:** <each check, pass/fail>
    - **Not run:** <and why>

    ## Risk

    <tier> risk, <confidence> confidence: <one-line reason>. <follow-ups>
    ```

- **Never merge into `main`**: it's what runs. Open the PR and leave the merge
  to the user, whatever the tier.
- Merge your own PR into a feature branch only when it's Low tier with High
  confidence, CI passed, and review left nothing Critical or Important
  (`gh pr merge --squash --delete-branch`, or `gh stack merge --rebase <pr>` for
  a stacked PR; both prompt the user, so check the PR's base first). Everything
  else waits for the user.
- Never push to `main`, and never force-push by hand.
- Stacked PRs (each based on the one before) are managed with `gh stack` (the
  `github/gh-stack` extension), so the history stays linear and each PR holds
  only its own commits:
    - Start or adopt a stack with `gh stack init -b <base> <branches…>`, bottom
      to top.
    - Fix a lower branch on that branch, then `gh stack rebase` and
      `gh stack push` (per-branch `--force-with-lease`).
    - Merge with `gh stack merge --rebase <pr>` (`gh pr merge` doesn't work on a
      stacked PR), then `gh stack sync` to rebase and push the rest.
    - It rewrites only the stack's branches, never `main` or the stack's base
      branch. The `gh stack` commands are allowed in `.claude/settings.json`;
      plain `git push --force` stays denied.
- A change to stored document shapes must keep reading documents already in
  MongoDB (missing fields get a default), or come with a migration the user
  runs; raise it before starting.
- Several independent tasks can run in parallel agents and worktrees (the
  `orchestrate` skill; `.worktreeinclude` copies `.env`; each worktree makes its
  own virtual environment).
