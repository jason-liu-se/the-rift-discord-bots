# CLAUDE.md

One Python application (discord.py, PyMongo) running The Rift's Discord bots as
slash-command groups: Message Scheduler (`/ms`), Ticket Bot (`/ticket`), and
Ticket Bot Admin (`/ticketadmin`), sharing helpers, MongoDB access, and UI
views. Setup, environment variables, and the database layout are in
`README.md`; library versions in `requirements.txt`.

## Commands

Run from the repository root with the virtual environment active (`.venv` or
`venv`):

```bash
pip install -r requirements.txt        # dependencies, including test and format tools
python -m pytest                       # the whole suite (needs no .env, MongoDB, or Discord)
python -m pytest tests/unit/helpers/test_time.py   # one file
python -m pytest -m unit               # or -m integration
python -m black src tests              # format (black --check to only check)
cd src && python bot_main.py           # run the bot (needs .env, MongoDB, a bot token)
```

Run `black --check` and the tests before calling work done, then commit, push,
and open a PR (`.claude/docs/workflow.md`); never merge into `main`. A
`pre-commit` pre-push hook runs the tests.

## Docs and rules

`.claude/docs/` holds context every session needs, imported below.
`.claude/rules/` holds standards for one area (naming, database access, tests);
each sets `paths` frontmatter so it loads only when matching files are read or
edited.

@.claude/docs/bot.md

@.claude/docs/workflow.md

## Architecture

- **`src/bot_main.py` starts the app** (loads `.env`, starts the keep-alive web
  server, connects to MongoDB, calls `bot.run()`); **`src/bot.py` builds the
  bot** (intents, events, command sync, extension loading). `src/main.py` is a
  wrapper that restarts it after an exit.
- **`src/commands/<bot>/`** holds one `GroupCog` per top-level slash command,
  with nested `app_commands.Group`s (`trade`, `rewards`) in their own files. Each
  slash-command method only delegates to a `handle_<name>` method, which holds
  the logic and is what the tests call.
- **`src/helpers/`** holds logic shared across commands; per-bot helpers sit in
  `helpers/<bot>/`. **`src/ui/`** holds the Discord `View`s (buttons).
- **`src/managers/pymongo_manager.py` owns all MongoDB access**, and each bot's
  `helpers/<bot>/mongo_utils.py` wraps it per collection. Commands never touch
  `PymongoManager` or PyMongo directly. **`src/managers/event_manager.py`** runs
  the loop that posts scheduled messages.
- **`src/data/help/<bot>/`** holds the help text, one Markdown file per command,
  loaded at import by `helpers/help_messages.py`.

## Conventions

- Python 3.12+ (`helpers/logger.py` nests quotes in f-strings). Imports are
  relative to `src/` (`from helpers.validate import has_role`); `pytest.ini`
  puts `src` on the path for tests.
- Formatting is Black's job (default settings); don't hand-format against it.
- Environment variables are listed in the README and loaded from `.env` by
  `bot_main.py`. Use `is_development()` for `IS_DEV` rather than reading it
  again, and add new ones with the `add-env-var` skill.
- Discord IDs are `int` in code and in MongoDB `_id`s.

## Engineering standards

- **Version-specific best practices.** Follow the official docs and current
  patterns for the exact versions in `requirements.txt` (discord.py 2.x
  `app_commands`, PyMongo 4), not deprecated ones. Where existing code is
  outdated (bare `except:`, `datetime.utcfromtimestamp`, wildcard imports), use
  the modern pattern in new code and raise a wider migration with the user.
- **Reuse and design.** Check `helpers/`, the `mongo_utils` modules, and
  `ui/common/` before writing new logic; extract duplication into a shared
  function. Single responsibility, low coupling, pure functions, side effects
  (database, Discord, logging) at the edges.
- **Clarity.** Descriptive names (`.claude/rules/naming.md`), small functions,
  guard clauses, named constants. Simple over clever.
- **Few comments.** Readers skim past walls of comments and miss the ones that
  matter, so each must add what the names and type hints don't.
    - Inline comments say only why: a non-obvious constraint or trade-off, a
      version workaround. Never restate a line (rename instead), and keep them
      to a line or two.
    - A function or class may have a docstring saying what it does, its
      assumptions, and what its parameters and return value mean, as long as it
      isn't longer than it needs to be.
- **Write less code.** Humans review every line. Use what discord.py and PyMongo
  provide, and skip speculative code (unused options, "just in case" branches,
  single-caller abstractions).
- **Type hints** on every new or changed function's parameters and return value.
- **Validate at the boundary.** Check every command argument before use, and
  raise `ValueError` with a message for the user when it's wrong (see
  `.claude/docs/bot.md` "Errors"). Never build a Mongo query from raw user text
  without escaping it (`re.escape` for `$regex`).
- **Errors.** Log details with `Logger`; tell the user only what they need to
  fix their command, never stack traces, IDs of internal objects, or anything
  from `.env`. Don't swallow exceptions with a bare `except:`.
- **Dependencies.** Add a package only for substantial, likely-reused, or
  error-prone functionality, pin it in `requirements.txt`, and justify it to the
  user.
- **Tests.** Test real behaviour (what the user is sent, what's stored) so tests
  fail when it breaks.
- **Scope and debt.** Keep changes scoped. Fix minor debt and remove dead code
  in code you touch; raise major debt or unrelated refactors with the user.
- **Docs.** Update `README.md`, `.claude/docs/`, `.claude/rules/`, skills, the
  help Markdown, and `CLAUDE.md` in the same change when what they describe
  changes. Point to code instead of copying values (versions, IDs, intervals),
  and don't list Claude tooling here.
- **Keep docs brief.** The README holds only what's needed to set up, run, and
  manage the project. Describe a feature in a sentence and link to the code or
  `.claude/docs/` for how it works. Prefer tables and short bullets, and cut any
  sentence a maintainer wouldn't miss.
