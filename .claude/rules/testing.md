---
paths:
    - "tests/**/*"
    - "pytest.ini"
---

# Testing

pytest with pytest-asyncio in auto mode (`pytest.ini`), so `async def` tests and
fixtures need no marker. `pythonpath = src`, so tests import modules the way the
app does (`from helpers.time import ...`). No `.env`, MongoDB, or Discord
connection is needed.

- `tests/unit/` tests one module in isolation (`@pytest.mark.unit` on the
  class); `tests/integration/` runs command handlers against the fakes
  (`@pytest.mark.integration`). Mirror `src/`'s layout: tests for
  `src/helpers/time.py` go in `tests/unit/helpers/test_time.py`.
- `tests/conftest.py` fixtures:
    - `fake_db` swaps `PymongoManager._db` for an in-memory `FakeDB`
      (`tests/fakes/mongo.py`); seed with `fake_db.seed(collection, docs)` and
      read back what a handler stored. It supports the query operators the code
      uses (`$in`, `$gte`, `$lte`, `$regex`): extend it when you add one.
    - `make_member`, `make_interaction`, `moderator_role`, `everyone_role` build
      the fakes in `tests/fakes/discord.py`. A `FakeInteraction`'s `followup.send`
      and `response` are `AsyncMock`s: assert on what was sent
      (`interaction.followup.send.await_args.kwargs["embed"]`).
    - `quiet_logger` (autouse) mocks `Logger`; take it as a fixture to assert an
      error was logged.
- Call `handle_<name>` on a cog built with a real
  `commands.Bot(command_prefix="!", intents=discord.Intents.none())`, not the
  slash-command method (see `tests/integration/commands/test_ticket_bot.py`).
  Role checks live in `enrich_command`, so test them through
  `helpers/command_helper.py`'s tests, or call `has_role`.
- Set environment variables with `monkeypatch.setenv` / `delenv`, never by
  editing `os.environ` directly.
- Assert the user-visible outcome (the embed's title and description, the
  stored document), plus the error path: invalid input sends an `ERROR` embed
  and changes nothing.
