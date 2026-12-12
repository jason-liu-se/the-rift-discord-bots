# Async Patterns

The bot runs on one asyncio event loop: while one coroutine blocks, every
command, button, and the schedule loop waits.

## Don't Block the Loop

- `await asyncio.sleep(...)`, never `time.sleep(...)`.
- PyMongo is synchronous, so each query blocks briefly. Keep queries few and
  bounded; for something genuinely slow (a large scan, a file or HTTP request),
  run it off the loop with `await asyncio.to_thread(func, *args)`.
- Don't add `requests`; if the bot needs HTTP, use `aiohttp` (already a
  discord.py dependency).

## Await Every Coroutine

```python
# BAD - creates the coroutine and drops it; nothing is sent
send_error(interaction, "Not allowed")

# GOOD
await send_error(interaction, "Not allowed")
```

A function marked `async` that never awaits anything is a smell: make it a
plain function unless an interface needs it to be a coroutine.

## Concurrency

Run independent awaits together:

```python
instigator, target = await asyncio.gather(
    bot.fetch_user(instigator_id), bot.fetch_user(target_id)
)
```

Don't `gather` hundreds of Discord API calls at once: discord.py rate-limits
them anyway, and a burst can get the bot throttled. Batch, or do them in order.

## Interactions

- Discord needs a response within 3 seconds. `enrich_command` and
  `ViewWrapper.handle_interaction` defer immediately, so after that, reply with
  `interaction.followup` (through `helpers/message_utils.py`). An interaction
  can be responded to only once.
- A followup token lasts 15 minutes; a view meant to outlive that needs another
  way to edit its message.

## Views

- Set a `timeout`, `authorized_ids`, and `msg_ref`, so the buttons disable
  themselves and only the right people can press them.
- Two people (or two clicks) can press buttons at nearly the same time. When a
  press changes state (completing a trade, redeeming stock), re-read the stored
  state and check it's still valid before writing, and disable the buttons
  first.

## Tasks

Background work is a `discord.ext.tasks.loop` started once in `on_ready` (check
`is_running()` first: `on_ready` can fire again on reconnect), with
`before_loop` waiting for `wait_until_ready()`. Catch per iteration so one
failure doesn't stop the loop.

## References

- [asyncio: Developing with asyncio](https://docs.python.org/3/library/asyncio-dev.html)
- [discord.py: tasks](https://discordpy.readthedocs.io/en/stable/ext/tasks/index.html)
- [discord.py: Interaction](https://discordpy.readthedocs.io/en/stable/interactions/api.html#interaction)
