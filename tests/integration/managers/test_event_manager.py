from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
import discord
from bson import ObjectId

from helpers.colours import Colour
from helpers.message_scheduler.post import format_post_subject, send_post
from managers.event_manager import EventManager
from tests.fakes.discord import FakeChannel


@pytest.mark.integration
class TestSendPost:
    async def test_sends_message_and_reactions(self):
        sent_message = SimpleNamespace(add_reaction=AsyncMock())
        dest = SimpleNamespace(send=AsyncMock(return_value=sent_message))
        bot = SimpleNamespace(
            fetch_guild=AsyncMock(return_value=SimpleNamespace(emojis=[])),
            fetch_channel=AsyncMock(),
            get_channel=lambda _id: dest,
        )
        post = {
            "server_id": 1,
            "subject_type": "channel",
            "subject_id": 2,
            "message": "hello",
            "reactions": [":smile:"],
            "attachments": {"message_id": "", "channel_id": ""},
        }
        with patch(
            "helpers.message_scheduler.post.send_message_by_channel_id",
            new=AsyncMock(return_value=sent_message),
        ) as send_message:
            await send_post(post, bot)

        send_message.assert_awaited_once_with(
            "hello",
            2,
            bot,
            [],
            followup=False,
        )
        sent_message.add_reaction.assert_awaited_once()
        bot.fetch_guild.assert_awaited_once_with(1)

    async def test_copies_attachments_when_present(self):
        attachment = SimpleNamespace(to_file=AsyncMock(return_value="file"))
        source_msg = SimpleNamespace(attachments=[attachment])
        channel = SimpleNamespace(fetch_message=AsyncMock(return_value=source_msg))
        dest = SimpleNamespace(
            send=AsyncMock(return_value=SimpleNamespace(add_reaction=AsyncMock()))
        )
        bot = SimpleNamespace(
            fetch_guild=AsyncMock(return_value=SimpleNamespace(emojis=[])),
            fetch_channel=AsyncMock(return_value=channel),
            get_channel=lambda _id: dest,
        )
        post = {
            "server_id": 1,
            "subject_type": "channel",
            "subject_id": 9,
            "message": "with file",
            "reactions": [],
            "attachments": {"message_id": "11", "channel_id": "22"},
        }
        await send_post(post, bot)
        dest.send.assert_awaited_once()
        assert dest.send.await_args.kwargs["files"] == ["file"]

    async def test_attachment_failure_still_sends_message(self):
        dest = SimpleNamespace(send=AsyncMock(return_value=SimpleNamespace()))
        bot = SimpleNamespace(
            fetch_guild=AsyncMock(return_value=None),
            fetch_channel=AsyncMock(side_effect=RuntimeError("source unavailable")),
            get_channel=lambda _id: dest,
        )
        post = {
            "server_id": 1,
            "subject_type": "channel",
            "subject_id": 9,
            "message": "text survives",
            "reactions": [],
            "attachments": {"message_id": "11", "channel_id": "22"},
        }

        await send_post(post, bot)

        dest.send.assert_awaited_once_with(content="text survives", files=[])

    async def test_emoji_failure_is_logged_after_message_is_sent(self, quiet_logger):
        message = SimpleNamespace(
            add_reaction=AsyncMock(side_effect=RuntimeError("bad emoji"))
        )
        dest = SimpleNamespace(send=AsyncMock(return_value=message))
        bot = SimpleNamespace(
            fetch_guild=AsyncMock(return_value=SimpleNamespace(emojis=[])),
            fetch_channel=AsyncMock(),
            get_channel=lambda _id: dest,
        )
        post = {
            "server_id": 1,
            "subject_type": "channel",
            "subject_id": 9,
            "message": "text",
            "reactions": [":bad:"],
            "attachments": {"message_id": "", "channel_id": ""},
        }

        await send_post(post, bot)

        dest.send.assert_awaited_once()
        quiet_logger.error.assert_called_once()


def _dm_post(**overrides) -> dict:
    return {
        "_id": ObjectId(),
        "server_id": 1,
        "subject_type": "user",
        "subject_id": 777,
        "source_channel_id": 300,
        "message": "psst",
        "reactions": [":smile:"],
        "attachments": {"message_id": "", "channel_id": ""},
        **overrides,
    }


def _http_error(error_type: type[discord.HTTPException]) -> Exception:
    return error_type(SimpleNamespace(status=403, reason="refused"), "refused")


@pytest.mark.integration
class TestSendDirectMessagePost:
    async def test_dms_user_and_adds_reactions(self):
        sent_message = SimpleNamespace(add_reaction=AsyncMock())
        user = SimpleNamespace(send=AsyncMock(return_value=sent_message))
        bot = SimpleNamespace(
            fetch_guild=AsyncMock(return_value=SimpleNamespace(emojis=[])),
            fetch_user=AsyncMock(return_value=user),
            get_channel=lambda _id: FakeChannel(channel_id=300),
        )

        await send_post(_dm_post(), bot)

        bot.fetch_user.assert_awaited_once_with(777)
        user.send.assert_awaited_once_with(content="psst", files=[])
        sent_message.add_reaction.assert_awaited_once()

    async def test_delivered_dm_is_reported_in_source_channel(self):
        source_channel = FakeChannel(channel_id=300)
        user = SimpleNamespace(
            send=AsyncMock(return_value=SimpleNamespace(add_reaction=AsyncMock()))
        )
        bot = SimpleNamespace(
            fetch_guild=AsyncMock(return_value=None),
            fetch_user=AsyncMock(return_value=user),
            get_channel=lambda channel_id: (
                source_channel if channel_id == 300 else None
            ),
        )
        post = _dm_post()

        await send_post(post, bot)

        embed = source_channel.send.await_args.kwargs["embed"]
        assert embed.title == "Scheduled DM sent"
        assert embed.color.value == Colour.GREEN
        assert embed.description.startswith(f"Sent post `{post['_id']}`")
        assert "<@777>" in embed.description

    @pytest.mark.parametrize(
        "error_type, reason",
        [
            (discord.Forbidden, "don't accept DMs"),
            (discord.NotFound, "couldn't be found"),
        ],
    )
    async def test_undeliverable_dm_is_reported_in_source_channel(
        self, quiet_logger, error_type, reason
    ):
        source_channel = FakeChannel(channel_id=300)
        user = SimpleNamespace(send=AsyncMock(side_effect=_http_error(error_type)))
        bot = SimpleNamespace(
            fetch_guild=AsyncMock(return_value=SimpleNamespace(emojis=[])),
            fetch_user=AsyncMock(return_value=user),
            get_channel=lambda channel_id: (
                source_channel if channel_id == 300 else None
            ),
        )
        post = _dm_post()

        await send_post(post, bot)

        embed = source_channel.send.await_args.kwargs["embed"]
        assert embed.color.value == Colour.RED
        assert embed.description.startswith(f"Couldn't send post `{post['_id']}`")
        assert "<@777>" in embed.description
        assert reason in embed.description
        assert "dropped" in embed.description
        quiet_logger.warn.assert_called_once()

    @pytest.mark.parametrize(
        "post", [_dm_post(), _dm_post(source_channel_id=None)], ids=["gone", "unset"]
    )
    async def test_missing_source_channel_is_logged(self, quiet_logger, post):
        user = SimpleNamespace(
            send=AsyncMock(side_effect=_http_error(discord.Forbidden))
        )
        bot = SimpleNamespace(
            fetch_guild=AsyncMock(return_value=None),
            fetch_user=AsyncMock(return_value=user),
            get_channel=lambda _id: None,
        )

        await send_post(post, bot)

        quiet_logger.error.assert_called_once()

    async def test_failed_report_is_logged_not_raised(self, quiet_logger):
        source_channel = FakeChannel(channel_id=300)
        source_channel.send.side_effect = _http_error(discord.Forbidden)
        user = SimpleNamespace(
            send=AsyncMock(side_effect=_http_error(discord.Forbidden))
        )
        bot = SimpleNamespace(
            fetch_guild=AsyncMock(return_value=None),
            fetch_user=AsyncMock(return_value=user),
            get_channel=lambda _id: source_channel,
        )

        await send_post(_dm_post(), bot)

        quiet_logger.error.assert_called_once()

    async def test_other_send_errors_propagate_so_post_is_retried(self):
        user = SimpleNamespace(send=AsyncMock(side_effect=RuntimeError("down")))
        bot = SimpleNamespace(
            fetch_guild=AsyncMock(return_value=None),
            fetch_user=AsyncMock(return_value=user),
        )

        with pytest.raises(RuntimeError):
            await send_post(_dm_post(), bot)


@pytest.mark.unit
class TestFormatPostSubject:
    def test_mentions_user_for_dm_post(self):
        assert format_post_subject({"subject_type": "user", "subject_id": 7}) == "<@7>"

    def test_mentions_channel_for_channel_post(self):
        assert (
            format_post_subject({"subject_type": "channel", "subject_id": 5}) == "<#5>"
        )


@pytest.mark.integration
class TestEventManager:
    @pytest.mark.parametrize("seconds_before_due", [30.4, 0.3])
    async def test_loop_sends_post_just_after_its_time_and_deletes_it(
        self, fake_db, seconds_before_due
    ):
        due = datetime(2026, 10, 3, 8, 0, tzinfo=timezone.utc)
        post = {"_id": ObjectId(), "message": "due", "time": due}
        later_post = {
            "_id": ObjectId(),
            "message": "later",
            "time": due + timedelta(minutes=1),
        }
        fake_db.seed("schedules", [post, later_post])
        current_time = due - timedelta(seconds=seconds_before_due)
        sent = []

        class FakeDatetime(datetime):
            @classmethod
            def now(cls, tz=None):
                return current_time.astimezone(tz)

        async def sleep_waking_early(seconds):
            nonlocal current_time
            early = 0.01 if seconds > 0.01 else 0
            current_time += timedelta(seconds=seconds - early)

        async def record_send(sent_post, _bot):
            sent.append((sent_post["_id"], current_time - due))

        with (
            patch("helpers.time.datetime", FakeDatetime),
            patch("managers.event_manager.datetime", FakeDatetime),
            patch("asyncio.sleep", sleep_waking_early),
            patch("managers.event_manager.send_post", record_send),
        ):
            await EventManager.manage_schedule_loop.coro(EventManager(MagicMock()))

        assert [post_id for post_id, _ in sent] == [post["_id"]]
        assert timedelta(0) <= sent[0][1] <= timedelta(seconds=1)
        remaining = fake_db["schedules"].find({})
        assert [doc["_id"] for doc in remaining] == [later_post["_id"]]

    async def test_before_loop_waits_for_bot_ready(self):
        bot = MagicMock()
        bot.wait_until_ready = AsyncMock()
        manager = EventManager(bot)

        await manager.before_loop()

        bot.wait_until_ready.assert_awaited_once()
