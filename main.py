
import discord
import os

from discord.ext import commands

intents = discord.Intents.default()
intents.members = True

bot = commands.Bot(
    command_prefix="!",
    intents=intents
)

@bot.event
async def on_ready():
    print(f"Poro está online como {bot.user}")

@bot.command()
async def ping(ctx):
    await ctx.send("Poro está acordado! 🐾")

bot.run(os.environ["DISCORD_TOKEN"])
