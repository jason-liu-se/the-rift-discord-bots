import discord
from discord.ext.commands.bot import Bot

from helpers.colours import Colour
from helpers.logger import Logger
from helpers.message_utils import (
    add_emojis,
    generate_embedded_message,
    send_message_by_channel_id,
)

SUBJECT_TYPE_CHANNEL = "channel"
SUBJECT_TYPE_USER = "user"


def format_post_subject(post: dict) -> str:
    """Mentions where a scheduled post goes: its user if it's a DM, else its channel."""
    if post["subject_type"] == SUBJECT_TYPE_USER:
        return f"<@{post['subject_id']}>"
    return f"<#{post['subject_id']}>"


async def send_post(post: dict, bot: Bot) -> None:
    """Sends a scheduled post. A DM that Discord refuses is reported in the channel
    it was scheduled from and not raised, so the caller drops it instead of retrying.
    """
    server = await bot.fetch_guild(int(post["server_id"]))

    # adding attachments
    attachments = []

    try:
        if (
            post["attachments"]["message_id"] != ""
            and post["attachments"]["channel_id"] != ""
        ):
            channel = await bot.fetch_channel(int(post["attachments"]["channel_id"]))
            msg = await channel.fetch_message(int(post["attachments"]["message_id"]))

            for f in msg.attachments:
                file = await f.to_file()
                attachments.append(file)
    except Exception as e:
        Logger.error(f"Failed to add attachments to post message: {e}")

    # sending the message
    if post["subject_type"] == SUBJECT_TYPE_USER:
        msg = await _send_direct_message(post, bot, attachments)

        if not msg:
            return
    else:
        msg = await send_message_by_channel_id(
            post["message"], int(post["subject_id"]), bot, attachments, followup=False
        )

    # adding emojis
    try:
        if server:
            await add_emojis(msg, server.emojis, post["reactions"])
    except Exception as e:
        Logger.error(f"Failed to add emojis to post message: {e}")


async def _send_direct_message(
    post: dict, bot: Bot, attachments: list[discord.File]
) -> discord.Message | None:
    """DMs the post to its user, or reports why Discord refused and returns None."""
    try:
        user = await bot.fetch_user(int(post["subject_id"]))
        return await user.send(content=post["message"], files=attachments)
    except discord.Forbidden:
        reason = "they don't accept DMs from the bot"
    except discord.NotFound:
        reason = "their account couldn't be found"

    await _report_dm_failure(post, bot, reason)
    return None


async def _report_dm_failure(post: dict, bot: Bot, reason: str) -> None:
    Logger.warn(
        f"Dropped scheduled DM {post['_id']} to user {post['subject_id']}: {reason}"
    )

    source_channel_id = post.get("source_channel_id")
    channel = bot.get_channel(int(source_channel_id)) if source_channel_id else None

    if not channel:
        Logger.error(
            f"Could not find channel {source_channel_id} to report "
            f"undelivered DM {post['_id']}"
        )
        return

    # an embed so the mention names the user without pinging them
    embed = generate_embedded_message(
        title="Scheduled DM not sent",
        colour=Colour.RED,
        desc=(
            f"Couldn't DM post `{post['_id']}` to {format_post_subject(post)}: "
            f"{reason}. The post was dropped."
        ),
    )

    try:
        await channel.send(embed=embed)
    except discord.HTTPException as e:
        Logger.error(f"Could not report undelivered DM {post['_id']}: {e}")
