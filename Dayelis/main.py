import discord
from discord.ext import commands, tasks
import logging 
import logging.handlers
import re
from datetime import datetime, timedelta, time
from itertools import cycle
from discord.ext.commands import MissingPermissions
from dotenv import load_dotenv
import random
import asyncio
import os
import sys
import pytz

load_dotenv()  # Load environment variables from .env file
bot_start_time = None

intents = discord.Intents.default()
intents.messages = True
intents.guilds = True
intents.reactions = True
intents.message_content = True
allowed_mentions = discord.AllowedMentions(everyone=True, users=True, roles=True)

bot = commands.Bot(command_prefix="!", intents=intents)

# Assign environment variables to bot attributes for easy access in cogs
bot.FOUNDRY_LINK = os.getenv("FOUNDRY_URL")
bot.ANNOUNCEMENT_CHANNEL_ID = int(os.getenv("ANNOUNCEMENT_CHANNEL_ID"))
bot.SCHEDULE_CHANNEL_ID = int(os.getenv("SCHEDULE_CHANNEL_ID"))
bot.PLAYER_ROLE_ID = int(os.getenv("PLAYER_ROLE_ID"))
bot.DAYS_ALIVE_CHANNEL_ID = int(os.getenv("DAYS_ALIVE_CHANNEL_ID"))

# LOGGING FOR MISSING ENVIRONMENT VARIABLES
required_env = [
    "DISCORD_TOKEN",
    "FOUNDRY_URL",
    "ANNOUNCEMENT_CHANNEL_ID",
    "SCHEDULE_CHANNEL_ID",
    "PLAYER_ROLE_ID",
    "DAYS_ALIVE_CHANNEL_ID"
]

# Loops through required_env, checks if any are missing/empty, and prints an error message if so. If all are present, it prints a success message.
missing = [x for x in required_env if not os.getenv(x)]
if missing:
    print(f"[ERROR] Missing environment variables: {', '.join(missing)}. Please check your .env file.")
    sys.exit(1) # Stops bot from starting
else: 
    print("[INFO] All required environment variables found. Starting bot...")
    
# FILE HANDLING SECTION
log_handler = logging.handlers.TimedRotatingFileHandler(
    filename="discord.log",
    when="midnight",
    backupCount=5, 
    encoding="utf-8",
)

# BOT PRESSENCE SECTION
bot_statuses = cycle([
    discord.Activity(type=discord.ActivityType.listening, name="the prayers of Exandria."),
    discord.Activity(type=discord.ActivityType.watching, name="the flowers of Verðandi bloom."),
    discord.Activity(type=discord.ActivityType.watching, name="over the realm of Exandria.")
])


# Task loop set to change the bot's status every minute
@tasks.loop(minutes=1)
async def change_bot_status():
    await bot.change_presence(activity=next(bot_statuses))

# Task to send a gif every Saturday, and a poll every Monday to check player availability for the next session. Both are set to Central Time (CT).
CT = pytz.timezone("America/Chicago")
    
@tasks.loop(time=time(hour = 10, minute = 0, tzinfo = CT))
async def today_is_the_day():
    if datetime.now(CT).weekday() == 5:  # 5 = Saturday
        channel = bot.get_channel(bot.ANNOUNCEMENT_CHANNEL_ID)
        await channel.send("https://tenor.com/view/today-yay-gif-25615367")
        
@tasks.loop(time=time(hour = 12, minute = 0, tzinfo = CT))
async def schedule():
    if datetime.now(CT).weekday() == 0:  # 0 = Monday
        target_channel = bot.get_channel(bot.SCHEDULE_CHANNEL_ID)
        if target_channel:
            message = await target_channel.send(
                f"<@&{bot.PLAYER_ROLE_ID}> Are you guys available for the next session?\n\n👍 Yes\n👎 No\n❓ Maybe"
            )
            await message.add_reaction("👍")
            await message.add_reaction("👎")
            await message.add_reaction("❓")

@tasks.loop(hours=24)
async def time_since_reset():
    target_channel = bot.get_channel(bot.DAYS_ALIVE_CHANNEL_ID)
    days_alive = (datetime.now(CT) - bot_start_time).days
    if target_channel:
        if days_alive == 0:
            message = await target_channel.send(
                f"I have arisen."
            )
        elif days_alive % 7 == 0 and days_alive != 0:
            message = await target_channel.send(
                f"What a week..."
            )
        else:
            message = await target_channel.send(
                f"I've been alive for {days_alive} days!"
            )



@today_is_the_day.before_loop
async def before_today():
    await bot.wait_until_ready()

@schedule.before_loop
async def before_schedule():
    await bot.wait_until_ready()

@time_since_reset.before_loop
async def before_time():
    await bot.wait_until_ready()

#BOT ON_READY SECTION
@bot.event
async def on_ready():
    global bot_start_time 
    bot_start_time = datetime.now(CT)
    bot.bot_start_time = datetime.now(CT)
    print(f'We have logged in as {bot.user}')
    change_bot_status.start()
    today_is_the_day.start()
    schedule.start()
    time_since_reset.start()
    
@bot.event
async def on_command_error(ctx, error):
    if isinstance(error, MissingPermissions):
        await ctx.send(f"Silly friend, I'm afraid you can't use that command {ctx.author.mention}. Terribly sorry.")
    elif isinstance(error, commands.CheckFailure):
        await ctx.send(f"You're not allowed to run this command silly. Sorry.")
    else:
        await ctx.send("Hm...uncharted waters. Strange.")
        
#LOAD COGS
async def main():
    discord.utils.setup_logging(handler=log_handler, level=logging.INFO)
    
    async with bot:
        await bot.load_extension("cogs.general_commands")
        await bot.load_extension("cogs.scraping_commands")
        
        # Loads token/url from environment variable.
        TOKEN = os.getenv("DISCORD_TOKEN")
        await bot.start(TOKEN)

asyncio.run(main())
