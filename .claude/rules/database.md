---
paths:
    - "src/managers/**/*"
    - "src/helpers/**/mongo_utils.py"
    - "tests/fakes/mongo.py"
---

# Database

`src/managers/pymongo_manager.py` (`PymongoManager`, static methods over one
synchronous PyMongo client) owns the connection and every query. Each bot's
`src/helpers/<bot>/mongo_utils.py` wraps it with one function per thing the bot
reads or writes (`get_user_object`, `update_schedule`, …), naming the
collection. Commands, views, and other helpers call those, never
`PymongoManager` or PyMongo.

## Layout

One database, named by `DBNAME`; the README's "Database Structure" lists each
collection's fields.

| Collection  | `_id`                  | Wrapped in                              |
| ----------- | ---------------------- | --------------------------------------- |
| `messages`  | Discord server ID      | `helpers/message_scheduler/mongo_utils` |
| `schedules` | `ObjectId`             | `helpers/message_scheduler/mongo_utils` |
| `tickets`   | Discord user ID        | `helpers/ticket_bot/mongo_utils`        |
| `rewards`   | `ObjectId`             | `helpers/ticket_bot/mongo_utils`        |

- Discord IDs are stored as `int`. User input naming a document goes through
  `parse_id` / `is_valid_id` (`helpers/id_helpers.py`), which give an `int` or
  an `ObjectId`.
- `find_many_in_collection` returns a `dict` keyed by `_id` with `_id` removed
  from each document; `find_in_collection_by_id` returns the document or
  `None`; `find_in_range` returns a `list` of whole documents.
- `update_collection` is `$set` with `upsert=True`: updating a missing ID
  creates it. Check the document exists first when that's wrong.
- Reads log and return an empty result on failure; writes raise
  `RuntimeError`. A new method should follow the same split, without a bare
  `except:`.
- There are no transactions: a ticket trade or redemption is several writes.
  Read, check, then write in as few calls as possible, and say in the PR what a
  failure halfway leaves behind.
- Adding a new `PymongoManager` method means adding what it uses to
  `tests/fakes/mongo.py` (`FakeCollection`), or the tests can't reach it.

## Query rules

- Keep reads bounded (`limit`) where a collection can grow.
- Let MongoDB filter, sort, and page, not Python.
- No query per item where one query will do (`$in`, `update_many`).
- Escape user text before it reaches `$regex` (`re.escape`).
- Queries are synchronous and block the event loop: keep them few and fast.
