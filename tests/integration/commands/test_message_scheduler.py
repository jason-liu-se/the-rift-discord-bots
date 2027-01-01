import runpy
from contextlib import AbstractContextManager
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
import discord
from bson import ObjectId
from discord.ext import commands

from commands.message_scheduler import message_scheduler
from commands.message_scheduler.message_scheduler import MessageScheduler
from helpers.colours import Colour
from tests.fakes.discord import FakeChannel, FakeInteraction, FakeMember

DATE_ARGS = {"day": 12, "month": 12, "year": 2099, "hour": 15, "minute": 30}


def _guild_channel(channel_type: type, channel_id: int) -> MagicMock:
    return MagicMock(spec=channel_type, id=channel_id)


POSTABLE_CHANNELS = [_guild_channel(discord.TextChannel, 555)]


def _patch_utc_host_clock(now_utc: datetime) -> AbstractContextManager:
    class FakeDatetime(datetime):
        @classmethod
        def now(cls, tz=None):
            return now_utc.astimezone(tz) if tz else now_utc.replace(tzinfo=None)

    return patch("helpers.time.datetime", FakeDatetime)


def _seed_draft(fake_db, guild_id=100, message="Hello scheduled world"):
    fake_db.seed(
        "messages",
        [
            {
                "_id": guild_id,
                "message": message,
                "reactions": [":smile:"],
                "attachments": {"message_id": "", "channel_id": ""},
            }
        ],
    )


def _scheduler():
    bot = commands.Bot(command_prefix="!", intents=discord.Intents.none())
    return MessageScheduler(bot)


@pytest.mark.integration
class TestMessageSchedulerHandlers:
    async def test_handle_add_schedules_message_and_resets_draft(
        self, fake_db, make_interaction
    ):
        guild_id = 100
        fake_db.seed(
            "messages",
            [
                {
                    "_id": guild_id,
                    "message": "Hello scheduled world",
                    "reactions": [":smile:"],
                    "attachments": {"message_id": "", "channel_id": ""},
                }
            ],
        )
        interaction = make_interaction(guild_id=guild_id, channels=POSTABLE_CHANNELS)
        cog = _scheduler()

        await cog.handle_add(
            interaction, subject_type="CHANNEL", subject_id="555", **DATE_ARGS
        )

        schedules = fake_db["schedules"].docs
        assert len(schedules) == 1
        post = next(iter(schedules.values()))
        assert post["server_id"] == guild_id
        assert post["subject_type"] == "channel"
        assert post["subject_id"] == 555
        assert post["source_channel_id"] == interaction.channel.id
        assert post["message"] == "Hello scheduled world"
        assert fake_db["messages"].docs[guild_id]["message"] == ""
        success = interaction.followup.send.await_args.kwargs["embed"]
        assert "Post ID" in success.description
        assert "<#555>" in success.description

    async def test_handle_add_schedules_dm_to_server_member(
        self, fake_db, make_interaction, make_member
    ):
        _seed_draft(fake_db)
        recipient = make_member(user_id=777, name="Bob")
        interaction = make_interaction(extra_members=[recipient])

        await _scheduler().handle_add(
            interaction, subject_type="user", subject_id="777", **DATE_ARGS
        )

        post = next(iter(fake_db["schedules"].docs.values()))
        assert post["subject_type"] == "user"
        assert post["subject_id"] == 777
        assert post["source_channel_id"] == interaction.channel.id
        success = interaction.followup.send.await_args.kwargs["embed"]
        assert "<@777>" in success.description

    @pytest.mark.parametrize(
        "subject_type, subject_id, error",
        [
            ("Role", "555", "type must be one of: channel, user"),
            ("Channel", "#general", "channel ID must be a number"),
            ("channel", "777", "no channel with ID 777 in this server"),
            ("channel", "556", "no channel with ID 556 in this server"),
            ("User", "888", "no member with ID 888"),
            ("User", "999", "can't be sent to bots"),
        ],
    )
    async def test_handle_add_rejects_bad_subject(
        self, fake_db, make_interaction, make_member, subject_type, subject_id, error
    ):
        _seed_draft(fake_db)
        bot_member = make_member(user_id=999, name="Botty", bot=True)
        member = make_member(user_id=777, name="Bob")
        category = _guild_channel(discord.CategoryChannel, 556)
        interaction = make_interaction(
            extra_members=[bot_member, member],
            channels=[*POSTABLE_CHANNELS, category],
        )

        with pytest.raises(ValueError, match=error):
            await _scheduler().handle_add(
                interaction,
                subject_type=subject_type,
                subject_id=subject_id,
                **DATE_ARGS
            )

        assert fake_db["schedules"].docs == {}
        assert fake_db["messages"].docs[100]["message"] == "Hello scheduled world"

    async def test_subject_type_dropdown_offers_lowercase_choices(self):
        choices = await MessageScheduler.ac_add_subject_type(MagicMock(), "")
        assert [choice.value for choice in choices] == ["channel", "user"]

    async def test_add_allows_current_eastern_year_when_utc_is_in_the_next(self):
        # 8:41 PM Eastern on December 31, 2026
        with _patch_utc_host_clock(datetime(2027, 1, 1, 1, 41, tzinfo=timezone.utc)):
            # The year's minimum is set when the module loads, so load a fresh copy
            cog_class = runpy.run_path(message_scheduler.__file__)["MessageScheduler"]
            choices = await cog_class.ac_set_year(MagicMock(), "")

        assert cog_class.add.get_parameter("year").min_value == 2026
        assert [choice.value for choice in choices] == [*range(2026, 2032)]

    async def test_year_dropdown_follows_the_clock_after_startup(self):
        with _patch_utc_host_clock(datetime(2090, 6, 1, tzinfo=timezone.utc)):
            choices = await MessageScheduler.ac_set_year(MagicMock(), "2093")

        assert [choice.value for choice in choices] == [2093]

    async def test_handle_add_requires_set_message(self, fake_db, make_interaction):
        fake_db.seed(
            "messages",
            [
                {
                    "_id": 100,
                    "message": "",
                    "reactions": [],
                    "attachments": {"message_id": "", "channel_id": ""},
                }
            ],
        )
        cog = _scheduler()
        with pytest.raises(ValueError, match="No message was set"):
            await cog.handle_add(
                make_interaction(channels=POSTABLE_CHANNELS),
                subject_type="Channel",
                subject_id="555",
                **DATE_ARGS
            )

    async def test_handle_remove_deletes_post(self, fake_db, make_interaction):
        post_id = ObjectId()
        fake_db.seed(
            "schedules",
            [{"_id": post_id, "server_id": 100, "message": "bye"}],
        )
        cog = _scheduler()
        await cog.handle_remove(make_interaction(), str(post_id))
        assert post_id not in fake_db["schedules"].docs

    async def test_handle_remove_rejects_unknown_post(self, fake_db, make_interaction):
        cog = _scheduler()
        with pytest.raises(ValueError, match="no scheduled post"):
            await cog.handle_remove(make_interaction(), str(ObjectId()))

    async def test_handle_list_empty_schedule_warns(self, fake_db, make_interaction):
        cog = _scheduler()
        interaction = make_interaction()
        await cog.handle_list(interaction)
        embed = interaction.followup.send.await_args.kwargs["embed"]
        assert embed.color.value == Colour.YELLOW
        assert "don't have any scheduled posts" in embed.description

    async def test_handle_list_shows_sorted_posts(self, fake_db, make_interaction):
        now = datetime.now()
        fake_db.seed(
            "schedules",
            [
                {
                    "_id": ObjectId(),
                    "server_id": 100,
                    "subject_type": "user",
                    "subject_id": 777,
                    "message": "second",
                    "time": now + timedelta(hours=2),
                },
                {
                    "_id": ObjectId(),
                    "server_id": 100,
                    "subject_type": "channel",
                    "subject_id": 555,
                    "message": "first",
                    "time": now + timedelta(hours=1),
                },
            ],
        )
        interaction = make_interaction()
        await _scheduler().handle_list(interaction)
        embed = interaction.followup.send.await_args.kwargs["embed"]
        assert embed.title == "Posts"
        assert embed.description.index("first") < embed.description.index("second")
        assert "**To**: <#555>" in embed.description
        assert "**To**: <@777>" in embed.description

    async def test_handle_reset_and_clear(self, fake_db, make_interaction):
        fake_db.seed(
            "messages",
            [
                {
                    "_id": 100,
                    "message": "draft",
                    "reactions": [":x:"],
                    "attachments": {"message_id": "1", "channel_id": "2"},
                }
            ],
        )
        fake_db.seed(
            "schedules",
            [{"_id": ObjectId(), "server_id": 100, "message": "p"}],
        )
        cog = _scheduler()
        interaction = make_interaction()
        await cog.handle_reset(interaction)
        msg = fake_db["messages"].docs[100]
        assert msg["message"] == ""
        assert msg["reactions"] == []
        assert fake_db["schedules"].docs != {}

        await cog.handle_clear(interaction)
        assert fake_db["schedules"].docs == {}

    async def test_handle_preview_rejects_invalid_target(self, make_interaction):
        with pytest.raises(ValueError, match="current"):
            await _scheduler().handle_preview(make_interaction(), "bad")

    async def test_handle_help_includes_command_docs(self, make_interaction):
        interaction = make_interaction()
        await _scheduler().handle_help(interaction)
        embed = interaction.followup.send.await_args.kwargs["embed"]
        assert embed.title == "Message Scheduler Commands"
        assert any(field.name.endswith("add") for field in embed.fields)

    async def test_handle_set_saves_draft_when_server_has_none(
        self, fake_db, make_interaction
    ):
        source_channel = FakeChannel(channel_id=300)
        typed = MagicMock(content="Typed draft", id=42, channel=source_channel)
        cog = _scheduler()
        cog.bot.wait_for = AsyncMock(return_value=typed)
        interaction = make_interaction()

        await cog.handle_set(interaction)

        draft = fake_db["messages"].docs[100]
        assert draft["message"] == "Typed draft"
        assert draft["reactions"] == []
        assert draft["attachments"] == {"message_id": 42, "channel_id": 300}
        success = interaction.followup.send.await_args.kwargs["embed"]
        assert "has been set" in success.description

    async def test_handle_add_without_stored_draft_asks_for_a_message(
        self, fake_db, make_interaction
    ):
        with pytest.raises(ValueError, match="No message was set"):
            await _scheduler().handle_add(
                make_interaction(channels=POSTABLE_CHANNELS),
                subject_type="Channel",
                subject_id="555",
                **DATE_ARGS
            )
        assert fake_db["schedules"].docs == {}

    async def test_preview_current_without_stored_draft_asks_for_a_message(
        self, fake_db, make_interaction
    ):
        with pytest.raises(ValueError, match="No message is set"):
            await _scheduler().handle_preview(make_interaction(), "current")

    async def test_handle_set_reaction_saves_draft_when_server_has_none(
        self, fake_db, make_interaction
    ):
        await _scheduler().handle_set_reaction(make_interaction(), ":wave:")
        assert fake_db["messages"].docs[100]["reactions"] == [":wave:"]

    async def test_handle_set_reaction_extracts_emojis(self, fake_db, make_interaction):
        fake_db.seed(
            "messages",
            [
                {
                    "_id": 100,
                    "message": "hi",
                    "reactions": [],
                    "attachments": {"message_id": "", "channel_id": ""},
                }
            ],
        )
        interaction = make_interaction()
        await _scheduler().handle_set_reaction(interaction, ":smile: extra :wave:")
        assert fake_db["messages"].docs[100]["reactions"] == [":smile:", ":wave:"]
