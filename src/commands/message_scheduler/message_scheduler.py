import re
from bson import ObjectId
import discord
from discord.ext import commands
from discord.ext.commands.bot import Bot
from discord import app_commands

from commands.command_bot import CommandBot
from helpers.colours import Colour
from helpers.command_helper import *
from helpers.help_messages import MS_HELP_MSGS
from helpers.id_helpers import *
from helpers.message_scheduler.mongo_utils import *
from helpers.message_scheduler.post import (
    SUBJECT_TYPE_CHANNEL,
    SUBJECT_TYPE_USER,
    format_post_subject,
)
from helpers.logger import Logger
from helpers.message_utils import *
from helpers.time import *
from helpers.validate import *
from ui.common.dual_action import DualActionView
from ui.common.single_action import SingleActionView
from ui.common.ternary_action import TernaryActionView

SUBJECT_TYPE_CHOICES = [SUBJECT_TYPE_CHANNEL, SUBJECT_TYPE_USER]
YEAR_CHOICE_COUNT = 6


class MessageScheduler(
    commands.GroupCog,
    CommandBot,
    group_name="ms",
    group_description="Tools to schedule messages",
):
    def __init__(self, bot: Bot) -> None:
        self.bot = bot

        self._allowed_roles = [
            807340774781878333,
            838169320461697085,
            807340024088625192,
            "👁‍🗨 Head Moderator 👁‍🗨",
            "1145485853641146498",
            "Moderator",
            "Administrator",
        ]

    ####################################################################################
    ################################ AUTOCOMPLETE ######################################
    ####################################################################################
    # add
    ac_add_subject_type = generate_autocomplete(SUBJECT_TYPE_CHOICES)

    async def get_month_choices(
        interaction: discord.Interaction, current: str
    ) -> list[app_commands.Choice]:
        choices = []

        months = {
            1: "January",
            2: "February",
            3: "March",
            4: "April",
            5: "May",
            6: "June",
            7: "July",
            8: "August",
            9: "September",
            10: "October",
            11: "November",
            12: "December",
        }

        for key, value in months.items():
            if current.lower() in f"{key}" or current.lower() in f"{value}":
                choices.append(app_commands.Choice(name=f"{key} | {value}", value=key))

        return choices

    async def get_year_choices(
        interaction: discord.Interaction, current: str
    ) -> list[app_commands.Choice]:
        current_year = get_current_year()

        return [
            app_commands.Choice(name=f"{year}", value=year)
            for year in range(current_year, current_year + YEAR_CHOICE_COUNT)
            if current in f"{year}"
        ]

    ac_set_day = generate_autocomplete(range(1, 32))
    ac_set_month = generate_autocomplete([], get_month_choices)
    ac_set_year = generate_autocomplete([], get_year_choices)
    ac_set_hour = generate_autocomplete(range(0, 24))
    ac_set_minute = generate_autocomplete(range(0, 60, 5))

    # remove
    async def get_postid_choices(
        interaction: discord.Interaction, current: str
    ) -> list[app_commands.Choice]:
        choices = []

        posts = await get_schedule_by_server_id(interaction.guild.id)
        posts = sort_schedules_by_date(posts)

        for post_id, post in posts.items():
            if current.lower() in f"{post_id}":
                choices.append(
                    app_commands.Choice(
                        name=f"{post_id} | {post["message"][:30]}", value=f"{post_id}"
                    )
                )

        return choices

    ac_remove_postid = generate_autocomplete([], get_postid_choices)

    # reaction
    ac_reaction_emojis = generate_autocomplete(["clear"])

    # preview
    ac_preview_target = generate_autocomplete(["current"], get_postid_choices)

    ####################################################################################
    ################################### COMMANDS #######################################
    ####################################################################################
    @app_commands.command(name="add", description="Adds a set message to the schedule")
    @app_commands.rename(subject_type="type", subject_id="id")
    @app_commands.describe(
        subject_type="Whether the ID is a channel's or a user's",
        subject_id="The channel to post in, or the server member to DM",
        day="Post day (1-31)",
        month="Post month (1-12)",
        year="Post year",
        hour="Post hour (0-23)",
        minute="Post minute (0-59)",
    )
    @app_commands.autocomplete(
        subject_type=ac_add_subject_type,
        day=ac_set_day,
        month=ac_set_month,
        year=ac_set_year,
        hour=ac_set_hour,
        minute=ac_set_minute,
    )
    @enrich_command
    async def add(
        self,
        interaction: discord.Interaction,
        subject_type: str,
        subject_id: str,
        day: app_commands.Range[int, 1, 31],
        month: app_commands.Range[int, 1, 12],
        year: app_commands.Range[int, get_current_year()],
        hour: app_commands.Range[int, 0, 23],
        minute: app_commands.Range[int, 0, 59],
    ):
        await self.handle_add(
            interaction,
            subject_type=subject_type,
            subject_id=subject_id,
            day=day,
            month=month,
            year=year,
            hour=hour,
            minute=minute,
        )

    @app_commands.command(
        name="remove", description="Removes a message from the schedule"
    )
    @app_commands.describe(postid="The scheduled post that you'd like to remove")
    @app_commands.autocomplete(postid=ac_remove_postid)
    @enrich_command
    async def remove(self, interaction: discord.Interaction, postid: str):
        await self.handle_remove(interaction, post_id=postid)

    @app_commands.command(
        name="set", description="Sets a message that'll be added to the schedule later"
    )
    @enrich_command
    async def set(self, interaction: discord.Interaction):
        await self.handle_set(interaction)

    @app_commands.command(
        name="reaction", description="Adds reactions to the current message"
    )
    @app_commands.describe(emojis="A space-separated list of emojis")
    @app_commands.autocomplete(emojis=ac_reaction_emojis)
    @enrich_command
    async def reaction(self, interaction: discord.Interaction, emojis: str):
        await self.handle_set_reaction(interaction, msg=emojis)

    @app_commands.command(name="reset", description="Clears the current message")
    @enrich_command
    async def reset(self, interaction: discord.Interaction):
        await self.handle_reset(interaction)

    @app_commands.command(
        name="clearschedule", description="Removes all scheduled messages"
    )
    @enrich_command
    async def clear_schedule(self, interaction: discord.Interaction):
        await self.handle_clear(interaction)

    @app_commands.command(name="preview", description="Previews a specified message")
    @app_commands.describe(target="Either 'current' or the scheduled post id")
    @app_commands.autocomplete(target=ac_preview_target)
    @enrich_command
    async def preview(self, interaction: discord.Interaction, target: str):
        await self.handle_preview(interaction, target=target)

    @app_commands.command(name="list", description="Lists all scheduled messages")
    @enrich_command
    async def list(self, interaction: discord.Interaction):
        await self.handle_list(interaction)

    @app_commands.command(
        name="help", description="List more info about Message Scheduler commands"
    )
    @enrich_command
    async def help(self, interaction: discord.Interaction):
        await self.handle_help(interaction)

    ####################################################################################
    ############################## COMMON UI HANDLERS ##################################
    ####################################################################################
    async def on_list(
        self,
        interaction: discord.Interaction,
        view: discord.ui.View,
        btn: discord.ui.Button,
    ) -> None:
        await self.handle_list(interaction)

    async def on_preview_current(
        self,
        interaction: discord.Interaction,
        view: discord.ui.View,
        btn: discord.ui.Button,
    ) -> None:
        await self.handle_preview(interaction, target="current")

    async def on_preview_post(
        self,
        interaction: discord.Interaction,
        view: discord.ui.View,
        btn: discord.ui.Button,
    ) -> None:
        if not hasattr(view, "call_context"):
            Logger.error(
                "view passed to on_preview_post does not have a 'call_context'"
            )

        if "post_id" not in view.call_context:
            Logger.error(
                "view.call_context does not contain 'post_id,' but is required for on_preview_post"
            )

        await self.handle_preview(interaction, target=f"{view.call_context["post_id"]}")

    async def on_remove_post(
        self,
        interaction: discord.Interaction,
        view: discord.ui.View,
        btn: discord.ui.Button,
    ) -> None:
        if not hasattr(view, "call_context"):
            Logger.error(
                "view passed to 'on_remove_post' does not have a 'call_context'"
            )

        if "post_id" not in view.call_context:
            Logger.error(
                "view.call_context does not contain 'post_id,' but is required for 'on_remove_post'"
            )

        await self.handle_remove(interaction, post_id=f"{view.call_context["post_id"]}")

    async def on_reset_reactions(
        self,
        interaction: discord.Interaction,
        view: discord.ui.View,
        btn: discord.ui.Button,
    ) -> None:
        await self.handle_set_reaction(interaction, msg="clear")

    ####################################################################################
    ################################### HANDLERS #######################################
    ####################################################################################
    async def handle_print(
        self,
        interaction: discord.Interaction,
        channel_id: int | None = None,
        post_id: None | int | ObjectId = None,
    ) -> None:
        # determining which message object to use
        if not post_id:
            message_obj = await get_message_object(interaction.guild.id)
        else:
            schedule = await get_schedule_by_server_id(interaction.guild.id)

            if post_id not in schedule.keys():
                raise ValueError(f"Could not find a post with post ID: {post_id}")

            message_obj = schedule[post_id]

        # adding attachments
        attachments = []

        try:
            if message_obj["attachments"]["message_id"] != "":
                msg = await interaction.channel.fetch_message(
                    int(message_obj["attachments"]["message_id"])
                )

                for f in msg.attachments:
                    file = await f.to_file()
                    attachments.append(file)
        except Exception as e:
            Logger.error(f"Could not add attachments to print: {e}")

        # sending the message
        await send_message(
            interaction=interaction,
            content=message_obj["message"],
            bot=self.bot,
            channel_id=channel_id,
            attachments=attachments,
        )

        msg = [msg async for msg in interaction.channel.history(limit=1)][0]

        try:
            await add_emojis(msg, interaction.guild.emojis, message_obj["reactions"])
        except Exception as e:
            Logger.error(f"Could not add emojis to print: {e}")

    def build_post_subject(
        self, guild: discord.Guild, subject_type: str, subject_id: str
    ) -> dict:
        """Validates a post's destination and returns the `schedules` fields that
        store it: `subject_type` ("channel" or "user") and `subject_id`."""
        subject_type = subject_type.strip().lower()

        if subject_type not in SUBJECT_TYPE_CHOICES:
            raise ValueError(
                f"The type must be one of: {', '.join(SUBJECT_TYPE_CHOICES)}."
            )

        validate_discord_id(subject_id, subject_type)

        if subject_type == SUBJECT_TYPE_CHANNEL:
            channel = guild.get_channel_or_thread(int(subject_id))

            # categories and forum channels aren't Messageable
            if not isinstance(channel, discord.abc.Messageable):
                raise ValueError(
                    f"There's no channel with ID {subject_id} in this server to post in."
                )

            return {"subject_type": subject_type, "subject_id": channel.id}

        member = guild.get_member(int(subject_id))

        if not member:
            raise ValueError(f"There's no member with ID {subject_id} in this server.")

        if member.bot:
            raise ValueError("Scheduled messages can't be sent to bots.")

        return {"subject_type": subject_type, "subject_id": member.id}

    async def handle_add(
        self,
        interaction: discord.Interaction,
        subject_type: str,
        subject_id: str,
        day: int,
        month: int,
        year: int,
        hour: int,
        minute: int,
    ) -> None:
        date_format = "%d/%m/%YT%H:%M:%S%z"
        date = f"{0 if day < 10 else ""}{day}/{0 if month < 10 else ""}{month}/{"0"*(4-len(f"{year}")) if year < 1000 else ""}{year}"
        time = f"{0 if hour < 10 else ""}{hour}:{0 if minute < 10 else ""}{minute}"

        # argument validation
        subject = self.build_post_subject(interaction.guild, subject_type, subject_id)
        await validate_date({"date": date, "time": time})

        # formatting the data
        date_obj = datetime.strptime(date + "T" + time + ":00+00:00", date_format)
        date_obj = convert_to_utc(date_obj, "Canada/Eastern")

        # validating the user's desired time
        await validate_time(date_obj)

        # getting stored message
        msg_obj = await get_message_object(interaction.guild.id)

        # no message was set
        if msg_obj["message"] == "":
            raise ValueError("No message was set! This command was ignored.")

        post_id = ObjectId()

        schedule_data = {
            "server_id": interaction.guild.id,
            **subject,
            "source_channel_id": interaction.channel_id,
            "message": msg_obj["message"],
            "reactions": msg_obj["reactions"],
            "attachments": msg_obj["attachments"],
            "time": date_obj,
        }

        try:
            # schedule the current message
            await update_schedule(post_id, schedule_data)
        except Exception as e:
            Logger.exception(e)
            await send_error(interaction, "Could not add the message to the schedule.")
            return

        try:
            # reset the current message
            await update_message_object(
                interaction.guild.id,
                create_empty_draft(),
            )
        except Exception as e:
            Logger.exception(e)
            await send_error(
                interaction, "Schedule updated, but the message was not reset."
            )
            return

        # informing the user
        add_view = TernaryActionView(
            primary_label="Preview",
            primary_cb=self.on_preview_post,
            secondary_label="List",
            secondary_cb=self.on_list,
            danger_label="Remove",
            danger_cb=self.on_remove_post,
        )
        await send_success(
            interaction,
            f"Message added to post schedule!\n\n**Post ID**: {post_id}\n"
            f"**To**: {format_post_subject(schedule_data)}",
            view=add_view,
        )
        add_view.msg_ref = await interaction.original_response()
        add_view.call_context = {"post_id": f"{post_id}"}

    async def handle_remove(
        self, interaction: discord.Interaction, post_id: str
    ) -> None:
        if not is_valid_id(post_id):
            raise ValueError(f"Invalid post ID: {post_id}.")

        post = await get_post_by_id(parse_id(post_id))

        # no scheduled post corresponds with the provided one
        if not post:
            raise ValueError(
                f"There is no scheduled post with the corresponding post ID: {post_id}"
            )

        # deleting the msg
        try:
            await delete_post_by_id(parse_id(post_id))
        except Exception as e:
            Logger.exception(e)
            await send_error(
                interaction,
                f"Could not delete the post with ID: {post_id}. The command will be ignored.",
            )
            return

        remove_view = SingleActionView(label="List Posts", action_cb=self.on_list)
        await send_success(
            interaction,
            f"Post with ID {post_id} was removed from the post schedule!",
            view=remove_view,
        )
        remove_view.msg_ref = await interaction.original_response()

    async def handle_set(self, interaction: discord.Interaction) -> None:
        # prompting for subsequent input
        msg = await wait_for_msg(interaction, self.bot, title="Set")

        # saving message
        msg_obj = await get_message_object(interaction.guild.id)
        msg_obj["message"] = msg.content
        msg_obj["attachments"] = {
            "message_id": msg.id,
            "channel_id": msg.channel.id,
        }

        await update_message_object(interaction.guild.id, msg_obj)

        # no text was provided
        if msg.content == "":
            await send_success(
                interaction,
                "The message was cleared!",
            )
            return

        set_view = SingleActionView(
            label="Preview Message", action_cb=self.on_preview_current
        )
        await send_success(interaction, "The message has been set!", view=set_view)
        set_view.msg_ref = await interaction.original_response()

    async def handle_set_reaction(
        self, interaction: discord.Interaction, msg: str
    ) -> None:
        if msg.lower().strip() == "clear":
            msg = ""

        emojis = re.findall("<[a-zA-Z0-9:_]+>|:[a-zA-Z0-9_]+:", msg)

        msg_obj = await get_message_object(interaction.guild.id)

        msg_obj["reactions"] = emojis

        await update_message_object(interaction.guild.id, msg_obj)

        set_reactions_view = DualActionView(
            primary_label="Preview Message",
            primary_cb=self.on_preview_current,
            secondary_label="Reset Reactions",
            secondary_cb=self.on_reset_reactions,
            secondary_style=discord.ButtonStyle.danger,
        )
        await send_success(
            interaction,
            (
                "Reactions cleared!"
                if len(msg) == 0
                else f"Reaction(s) {msg} added to message!"
            ),
            view=set_reactions_view,
        )
        set_reactions_view.msg_ref = await interaction.original_response()

    async def handle_reset(self, interaction: discord.Interaction) -> None:
        try:
            await update_message_object(
                interaction.guild.id,
                create_empty_draft(),
            )
        except Exception as e:
            Logger.exception(e)
            await send_error(
                f"Could not reset the message. The command will be ignored."
            )
            return

        await send_success(
            interaction,
            "The message has been reset!",
        )

    async def handle_clear(self, interaction: discord.Interaction) -> None:
        try:
            await delete_server_posts(interaction.guild.id)
        except Exception as e:
            Logger.exception(e)
            await send_error(
                interaction,
                f"Could not delete all scheduled posts for this server. This command will be ignored.",
            )
            return

        await send_success(
            interaction,
            "The post schedule was cleared!",
        )

    async def handle_preview(
        self, interaction: discord.Interaction, target: str
    ) -> None:
        target = target.lower().strip()

        if target != "current" and not is_valid_id(target):
            raise ValueError("Target must be 'current' or a post ID")

        # determining which message to print
        if target.lower() == "current":
            await self.handle_print(interaction)
        else:
            await self.handle_print(interaction, post_id=parse_id(target))

    async def handle_list(self, interaction: discord.Interaction) -> None:
        schedule = await get_schedule_by_server_id(interaction.guild.id)

        # no scheduled posts
        if not schedule or len(schedule) == 0:
            await send_embedded_message(
                interaction,
                colour=Colour.YELLOW,
                title="Warning",
                desc=f"You don't have any scheduled posts!",
            )
            return

        # returning a list of the schedule
        msg = ""
        msg_list = []

        sorted_items = sort_schedules_by_date(schedule)

        for index, post_id in enumerate(sorted_items):
            msg += (
                f"**#{index + 1}**\n"
                f"> **Post ID**: {post_id}\n"
                f"> **To**: {format_post_subject(schedule[post_id])}\n"
                f"> **Post Time**: {format_date_time(convert_to_timezone(replace_tz(schedule[post_id]['time'], "UTC")))}\n"
                f"> **Preview**: {schedule[post_id]['message'] if len(schedule[post_id]['message']) < 50 else schedule[post_id]['message'][0:47] + '...'}\n\n"
            )

            if len(msg) > 1500:
                msg_list.append(msg)
                msg = ""

        msg_list.append(msg)

        for message in msg_list:
            await send_embedded_message(
                interaction, colour=Colour.GREEN, title="Posts", desc=message
            )

    async def handle_help(self, interaction: discord.Interaction) -> None:
        msgs = [
            {"name": f"[{i + 1}] {key}", "value": MS_HELP_MSGS[key]}
            for i, key in enumerate(key for key in MS_HELP_MSGS if key != "description")
        ]

        await send_embedded_message(
            interaction,
            colour=Colour.PURPLE,
            title="Message Scheduler Commands",
            desc=MS_HELP_MSGS["description"],
            fields=msgs,
        )


# automatically ran when using load_extensions
async def setup(bot: Bot) -> None:
    # registers cog
    if is_development():
        await bot.add_cog(
            MessageScheduler(bot),
            guild=discord.Object(id=int(os.environ["TEST_DISCORD_SERVER"])),
        )
    else:
        await bot.add_cog(MessageScheduler(bot))
