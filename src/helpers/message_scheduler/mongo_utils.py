from datetime import datetime
import discord
from managers.pymongo_manager import *


def create_empty_draft() -> dict:
    """The shape of a server's `messages` draft, with nothing set."""
    return {
        "message": "",
        "reactions": [],
        "attachments": {"message_id": "", "channel_id": ""},
    }


async def register_server_with_db(guild: discord.Guild) -> None:
    PymongoManager.update_collection_on_insert(
        "messages", guild.id, create_empty_draft()
    )


async def get_message_object(server_id: int) -> dict:
    """Returns the server's stored draft, or an empty one if it has none."""
    # servers the bot joined before drafts were created on join have none
    return (
        PymongoManager.find_in_collection_by_id("messages", server_id)
        or create_empty_draft()
    )


async def get_schedule_by_server_id(server_id: int) -> dict:
    return PymongoManager.find_many_in_collection("schedules", {"server_id": server_id})


async def get_post_by_id(post_id: int | ObjectId) -> dict:
    return PymongoManager.find_in_collection_by_id("schedules", post_id)


async def delete_post_by_id(post_id: int | ObjectId) -> None:
    PymongoManager.delete_by_id("schedules", post_id)


async def delete_server_posts(server_id: int) -> None:
    PymongoManager.delete_all_by_query("schedules", {"server_id": server_id})


async def update_message_object(server_id: int, data: dict) -> None:
    PymongoManager.update_collection("messages", server_id, data)


async def update_schedule(post_id: int | ObjectId, data: dict) -> None:
    PymongoManager.update_collection("schedules", post_id, data)


def get_posts_in_date_range(start: datetime, end: datetime) -> list:
    try:
        return PymongoManager.find_in_range("schedules", "time", start, end)
    except:
        raise RuntimeError(
            f"Failed to retrieve entries in collection 'schedules' for date range {start} to {end}"
        )
