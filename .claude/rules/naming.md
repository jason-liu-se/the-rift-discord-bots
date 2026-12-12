---
paths:
    - "src/**/*.py"
    - "tests/**/*.py"
---

# Naming

This is a codebase that people read and review: a name should tell a reader what
something is or does without opening its definition. Short is good when it's
still clear in context (`post` in a loop over posts, `i` in a short loop);
generic is not (`data`, `obj`, `item`, `value`, `info`, `temp`, `res` once a
scope holds more than one candidate).

## Descriptive names

- Name for what it is or does in this domain, not its type or the code's
  mechanics: `reward`, not `data`; `scheduled_posts`, not `list`.
- Disambiguate when a scope holds several similar things: `instigator` and
  `target`, not `user1` and `user2`.
- A function name says what it does to what. If a reader would ask "what?",
  it's too vague: `delete_server_posts`, not `delete`. If the honest name needs
  "and", the function likely does too much (split it).
- Abbreviations common in Discord bots are fine (`id`, `msg`, `ms`, `db`,
  `ctx`); spell out ones a reader would have to decode.

## Casing and form (PEP 8)

- `snake_case` for variables, functions, methods, parameters, and modules.
  Existing camelCase locals (`userObj`, `collectionName`) are debt: use
  snake_case in new code and rename in code you touch.
- `PascalCase` for classes. A cog is named for its bot (`TicketBot`); a view
  for what it offers and ends in `View` (`ConfirmActionView`).
- `SCREAMING_SNAKE_CASE` for fixed module- or class-level constants
  (`MS_HELP_PATH`, `_TRADE_TIMEOUT`). Include the unit when there is one
  (`TRADE_TIMEOUT_SECONDS`).
- A leading `_` for module or class internals.
- Booleans read as a yes/no question with an `is`, `has`, `should`, `can`, or
  `was` prefix: `is_ascending`, not `ascending`; `has_confirmed`, not
  `confirmed`.
  Exception: names fixed outside the code (stored fields, library options).
- Functions are verb phrases. `get_` for a read that returns what was asked
  for, `find_` when it may return nothing, `create_`/`build_`/`generate_` for new
  values, `handle_<command>` for a command's logic, `on_<event>` for a callback.
  A function returning a boolean reads as a question (`has_role`,
  `is_valid_id`).
- Slash command names and parameters are lowercase, as Discord requires; the
  method and its `handle_` share the name.

## Files

- `snake_case.py`, named for the one concept they hold. Tests mirror `src/`
  under `tests/unit/` or `tests/integration/` as `test_<module>.py`.
- Put files where `CLAUDE.md`'s architecture says.
