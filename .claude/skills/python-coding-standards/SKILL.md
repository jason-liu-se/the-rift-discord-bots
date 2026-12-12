---
name: python-coding-standards
description:
    Use when writing, reviewing, or refactoring Python code in this project.
    Provides type hint patterns, error handling, asyncio and discord.py
    patterns, and security guidelines.
allowed-tools: Read, Grep, Glob
---

# Python Coding Standards

General Python guidance for this project.

**Precedence:** this project's own instructions (`CLAUDE.md` and the docs and
rules it loads) override anything here. Formatting is Black's job; don't
hand-format against it.

## When to Apply

- Writing new Python code
- Reviewing or refactoring existing Python code
- Designing helper, manager, or view APIs
- Implementing error handling

## Core Principles

1. **Explicit Over Implicit** - Type hints on signatures, explicit imports.
2. **Simple Over Clever** - Prefer readable code over clever abstractions.
3. **Fail Fast** - Validate input at the command boundary; raise early.
4. **Never Block the Loop** - The bot is one asyncio event loop.

## Quick Reference

### Preferred Patterns

| Pattern                                  | Use Case                                          |
| ---------------------------------------- | ------------------------------------------------- |
| Type hints with `X \| None`, `list[int]` | Every new or changed signature (3.10+ syntax)     |
| `Literal["ASC", "DESC"]`                 | A fixed set of string values                      |
| `TypedDict` / `@dataclass`               | A stored document's or a call context's shape     |
| `enum.Enum` / `IntEnum`                  | A closed set used across modules                  |
| Explicit `None` checks                   | Results of `find_in_collection_by_id`, `.get()`   |
| `ValueError` with a user-facing message  | Invalid command input (`catch_and_log` shows it)  |
| `datetime.now(timezone.utc)`             | The current time; store UTC                       |
| `pathlib.Path`                           | File paths, built from `__file__`                 |

### Must-Avoid Anti-Patterns

| Anti-Pattern                                | Alternative                                    |
| ------------------------------------------- | ---------------------------------------------- |
| Bare `except:` / `except Exception: pass`   | Catch what you expect; log and re-raise        |
| Mutable default arguments (`x: list = []`)  | `x: list \| None = None`, then `x or []`       |
| `from module import *` in new code          | Import the names you use                       |
| `time.sleep` or blocking I/O in a coroutine | `await asyncio.sleep`, `asyncio.to_thread`     |
| A coroutine called without `await`          | `await` it, or `asyncio.gather` several        |
| `datetime.utcnow()` / `utcfromtimestamp()`  | `datetime.now(timezone.utc)`, `fromtimestamp(…, tz=timezone.utc)` |
| `type(x) is str`                            | `isinstance(x, str)`                           |
| `== None`, `!= None`                        | `is None`, `is not None`                       |
| String-formatted Mongo queries from input   | A dict with the value, escaped for `$regex`    |

## Files and Modules

- `snake_case.py`; one cohesive responsibility per file.
- Keep files small enough to read in one sitting. If a file you touch is growing
  past a few hundred lines (the cogs already are), split along a clear boundary
  (a group into its own file, logic into a helper), or raise it with the user.
- Dependencies point inward: managers don't import commands; helpers don't know
  about cogs.

## After Coding

Run the checks listed in `CLAUDE.md` (`black --check`, tests) and fix failures
before calling the work done.

## Detailed Guidelines

- [Type Hints](./type-hints.md) - signatures, optionals, document shapes
- [Error Handling](./error-handling.md) - user errors vs bugs, logging, catch
  scope
- [Async Patterns](./async-patterns.md) - the event loop, concurrency,
  discord.py interactions and views
- [Security](./security.md) - keeping credentials and host details out of code,
  logs, and docs
