# Error Handling

`.claude/docs/bot.md` "Errors" decides how errors reach the user (`ValueError`
messages are shown, anything else is logged and answered generically). This
file covers handling errors inside the code.

## User Mistakes vs Bugs

- **The user's input or state is wrong** (bad date, not enough tickets, unknown
  reward): raise `ValueError` with a message written for them. Don't log it.
- **Something broke** (database down, Discord API error, a bug): let the
  exception propagate to `catch_and_log`, which logs it and sends a generic
  reply. Don't turn it into a `ValueError`; its text isn't meant for users.
- **An expected "not found" a caller branches on**: return `None` (or an empty
  collection) and let the caller decide, rather than raising for control flow.

```python
# BAD - a PyMongo error message shown to the user
except Exception as error:
    raise ValueError(str(error))

# GOOD
if user["tickets"] < cost:
    raise ValueError(f"You need {cost} tickets; you have {user['tickets']}.")
```

## Catch Narrowly

Catch only what you expect, at the point where you can do something about it:

```python
# BAD - hides every bug, including typos
try:
    channel = await bot.fetch_channel(channel_id)
except:
    pass

# GOOD
try:
    channel = await bot.fetch_channel(channel_id)
except discord.NotFound:
    raise ValueError("That channel no longer exists.")
```

Wrapping is fine when it adds context; keep the cause:

```python
raise RuntimeError(f"Failed to update '{collection_name}'") from error
```

## Logging

- Use `Logger` (`helpers/logger.py`): `Logger.exception(error)` inside an
  `except` for a traceback, `Logger.error(message)` otherwise.
- Say what failed and for which object (`f"Failed to send post {post_id}"`),
  never secrets or full connection strings.
- Log once: the place that handles the error logs it; don't log and re-raise at
  every layer.

## Loops Over Many Items

In a loop that must keep going (the schedule loop sending posts), catch per
item, log, and continue, so one bad post doesn't stop the rest. Everywhere else,
let it fail.

## References

- [Python tutorial: Errors and Exceptions](https://docs.python.org/3/tutorial/errors.html)
- [discord.py: Exceptions](https://discordpy.readthedocs.io/en/stable/api.html#exceptions)
