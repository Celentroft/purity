import discord
from discord.ext import commands
from functions.functions import *


class GuildRemove(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_guild_remove(self, guild: discord.Guild) -> None:
        # On garde la configuration : si le bot est expulsé pendant un raid,
        # il retrouve tous ses réglages (antiraid, logs...) une fois réinvité.
        await logs(f"Serveur quitté : {guild.name} ({guild.id}), configuration conservée", 2)


async def setup(bot):
    await bot.add_cog(GuildRemove(bot))
