---
name: add-command
description:
    Add or change a slash command of The Rift Discord bots (a new command or
    subcommand, a parameter, or what it replies). Use when asked to add,
    change, rename, or remove a bot command.
argument-hint: <command and what it does>
---

Add or change the command described in: $ARGUMENTS

Read `.claude/docs/bot.md` ("Commands", "Errors", "Help") first, and
`.claude/rules/database.md` if it reads or writes MongoDB.

## 1. Pick its home

| Command                       | File                                                        |
| ----------------------------- | ----------------------------------------------------------- |
| `/ms …`                       | `src/commands/message_scheduler/message_scheduler.py`        |
| `/ticket …`                   | `src/commands/ticket_bot/ticket_bot.py`                     |
| `/ticket trade …`             | `src/commands/ticket_bot/ticket_bot_trade.py`               |
| `/ticket rewards …`           | `src/commands/ticket_bot/ticket_bot_rewards.py`             |
| `/ticketadmin …`              | `src/commands/ticket_bot/admin/ticket_bot_admin.py`         |
| `/ticketadmin rewards …`      | `src/commands/ticket_bot/admin/ticket_bot_admin_rewards.py` |

The cog's `_allowed_roles` decide who can run it. If the command needs
different roles than its cog, stop and ask the user where it belongs. A new top-
level bot is a new cog with a `setup` like the others, loaded in `src/bot.py`.

## 2. Declare it

In the file's COMMANDS section:

```python
@app_commands.command(name="history", description="Show your recent trades")
@app_commands.describe(limit="How many trades to show")
@enrich_command
async def history(self, interaction: discord.Interaction, limit: int = 10):
    await self.handle_history(interaction, limit=limit)
```

Keep the method to the one `handle_` call. Use `app_commands.Range`,
`choices`, or an autocomplete (`generate_autocomplete` in
`helpers/command_helper.py`, or the cog's AUTOCOMPLETE section) to narrow input
before it arrives.

## 3. Handle it

In HANDLERS, `async def handle_<name>(self, interaction, ...) -> None`:

- Validate input; raise `ValueError("<message for the user>")` when it's wrong.
- Read and write through the bot's `mongo_utils.py`, adding a function there
  (and a `PymongoManager` method plus `FakeDB` support only if none fits).
- Reply through `helpers/message_utils.py`, never `interaction.response`.
- For buttons, reuse a view from `src/ui/`, with `authorized_ids` set to who may
  press them and `msg_ref` set to the sent message.

## 4. Help

Add `src/data/help/<bot>/<name>.md` (a subcommand: `<group>_<name>.md`), in the
style of its neighbours: what it does, its parameters, an example. Rename or
delete the file with the command.

## 5. Tests

Add tests in `tests/integration/commands/test_<cog file>.py`
(`.claude/rules/testing.md`): call `handle_<name>` with `fake_db` and
`make_interaction`, and assert the embed sent and what's stored, for success
and each `ValueError` path. Pure logic moved into a helper gets unit tests in
`tests/unit/helpers/`. Then run:

```bash
python -m black src tests && python -m pytest -q
```

## 6. Finish

- Update the README if it lists the command or its behaviour changed there.
- Tell the user to restart the bot so the command syncs, and what to try in the
  test server (`IS_DEV=True` syncs to `TEST_DISCORD_SERVER` only). A renamed or
  removed command lingers in Discord until the next sync.
