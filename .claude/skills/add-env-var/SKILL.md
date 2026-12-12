---
name: add-env-var
description:
    Add, rename, or remove an environment variable of The Rift Discord bots. Use
    when asked to make something configurable through `.env`.
argument-hint: <variable name and purpose>
---

Add the variable described in: $ARGUMENTS

1. Decide whether it should be a variable at all: a value that differs between
   deployments (IDs of a server or user, secrets, the database) is; a value
   that's the same everywhere but may need tuning is a named constant in the
   module that uses it.
2. Read it where it's used with `os.environ["NAME"]` when it's required (a
   missing one fails loudly) or `os.getenv("NAME", default)` with a named
   default when optional. Convert types there (`int(...)` for Discord IDs).
   Prefer reading it once, at setup or in a small helper like
   `is_development()`, over reading it in every handler.
3. Tests that depend on it set it with `monkeypatch.setenv`.
4. Add it to the README's `.env` example and describe what it's for.
5. Ask the user to add it to their `.env` and the production environment.
   Don't read or edit `.env` yourself.
6. Run `python -m pytest -q`.
