# Bot

The commands themselves are listed in each bot's help Markdown
(`src/data/help/<bot>/`) and summarised in the README. This covers how commands
work and the rules for changing them. To add one, use the `add-command` skill.

## Startup

`bot_main.py` loads `.env`, starts `keep_alive()` (a Flask app answering `/`,
served by Waitress outside development, so a host's health check sees the
process alive), connects `PymongoManager`, then calls `bot.run()`. `bot.run()`
builds a `commands.Bot` with the message content, typing, and members intents
(privileged ones must be enabled in the Developer Portal), loads the three
extensions (`commands.message_scheduler.message_scheduler`,
`commands.ticket_bot.ticket_bot`, `commands.ticket_bot.admin.ticket_bot_admin`),
and starts it. A new top-level bot is a new extension loaded there.

On `on_ready` it syncs the command tree and starts the schedule loop. With
`IS_DEV=True`, each extension's `setup` adds its cog to `TEST_DISCORD_SERVER`
only and the tree syncs to that guild (instant); otherwise the cog is global and
the sync can take a while to reach every server. Restart the bot after changing
a command's name, parameters, or description so the sync picks it up.

Events: `on_member_join` creates the member's `tickets` document,
`on_guild_join` the server's `messages` draft (`register_*_with_db`).

## Commands

Each top-level command is a `commands.GroupCog` that also extends `CommandBot`
(for `_allowed_roles`); a nested group (`/ticket trade`, `/ticket rewards`,
`/ticketadmin rewards`) is an `app_commands.Group` built in the cog's class body
with the parent's roles, and gets the bot set in the cog's `__init__`.

A slash command is three layers:

```python
@app_commands.command(name="balance", description="View your balance")
@enrich_command
async def balance(self, interaction: discord.Interaction):
    await self.handle_balance(interaction)
```

1. `@app_commands.command` (plus `describe`, `autocomplete`, `choices`)
   declares it to Discord.
2. `@enrich_command` (`helpers/command_helper.py`) wraps it in `handle_command`,
   which **defers the response first** (so every reply goes through
   `interaction.followup`, via `helpers/message_utils.py`), refuses users
   without one of the cog's `_allowed_roles` (`has_role`, matching role IDs or
   case-insensitive names), and runs the command inside `catch_and_log`.
3. `handle_<name>` holds the logic. Tests call it directly with a fake
   interaction, bypassing the decorators.

### Roles

Access is per cog: `_allowed_roles` lists role IDs (`int`) and role names; one
match is enough. `"@everyone"` (and its ID) lets anyone in the server use it.
Role IDs are specific to The Rift's server, so changing them is a change to who
can run admin commands: treat it as sensitive.

## Errors

`catch_and_log` maps exceptions to replies:

| Raised in a command                     | User sees                                  | Logged             |
| --------------------------------------- | ------------------------------------------ | ------------------ |
| `ValueError(msg)`                       | An error embed with `msg`                  | No                 |
| Anything else                           | `"An error occurred."`                     | `Logger.exception` |
| Missing role                            | `"<user>: insufficient role"`              | No                 |
| Interaction expired (defer gives 10062) | A channel error embed asking them to retry | `Logger.warn`      |

So raise `ValueError` only with a message written for the user (bad input, not
enough tickets, unknown reward), and let anything unexpected propagate. Some
handlers catch a database error themselves and call `handle_error`
(`helpers/exception_helpers.py`), which logs it and sends a fixed message. Never
put exception text from PyMongo or Discord in a reply.

## Replies and views

Send through `helpers/message_utils.py` (`send_message`, `send_embedded_message`,
`send_error`, `send_success`), never `interaction.response` (it's already
deferred). Embeds use the colours in `helpers/colours.py`.

Buttons are `ViewWrapper` subclasses in `src/ui/` (`SingleActionView`,
`DualActionView`, `TernaryActionView`, and `ConfirmActionView` for ticket
confirmations). A view only lets `authorized_ids` press its buttons, defers each
press, runs the callback inside `catch_and_log`, and disables its buttons on
timeout; set `msg_ref` to the sent message so it can. Use `call_context` for the
state a callback needs.

## Help

`helpers/help_messages.py` loads every `*.md` in a bot's help folder at import:
the file name is the command (`_` for a space, so `rewards_list.md` is
`rewards list`) and `description.md` is the embed's description. Each bot's
`/help` lists them. A new command needs its file; a renamed command, its file
renamed.

## Scheduled messages

`EventManager.manage_schedule_loop` (`managers/event_manager.py`) wakes just
after the start of each minute (`POST_BUFFER`), reads every `schedules` post due
by now (`get_posts_in_date_range`), sends each with `send_post`
(`helpers/message_scheduler/post.py`: the message, its attachments copied from
the source message, then the reactions), and deletes it. A post that fails to
send is logged and left for the next minute. Times are stored in UTC; commands
convert from the user's timezone with `helpers/time.py`.

## Known limits

- Message Scheduler drafts (`messages`) are one per server, shared by everyone.
- Ticket balances and rewards are global, not per server (README TODO).
- `PymongoManager` uses the synchronous PyMongo client inside async handlers, so
  each query blocks the event loop briefly. Keep queries few and bounded; don't
  add slow ones without raising it.
