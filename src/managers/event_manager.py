from discord.ext import tasks
from helpers.message_scheduler.mongo_utils import *
from helpers.message_scheduler.post import *
from helpers.time import *


class EventManager:
    def __init__(self, bot):
        self.bot = bot

    @tasks.loop(seconds=5)
    async def manage_schedule_loop(self):
        try:
            await sleep_until(get_next_post_check(datetime.now(UTC)))

            epoch = datetime.fromtimestamp(0, UTC)

            posts = get_posts_in_date_range(epoch, datetime.now(UTC))

            # posting the posts if there are any
            for post in posts:
                try:
                    await send_post(post, self.bot)
                    await delete_post_by_id(post["_id"])
                except Exception as e:
                    Logger.error(f"Failed while sending post: {e}")
        except Exception as e:
            Logger.exception(e)

    @manage_schedule_loop.before_loop
    async def before_loop(self):
        await self.bot.wait_until_ready()
        Logger.info("Scheduling loop started")
