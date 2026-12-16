import discord
from discord.ext import commands
from core._colors import Colors
from core.embedBuilder import BRAND
from functions.functions import ensure_guild_config, logs


class ready(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot: commands.Bot = bot
        self.C: Colors = Colors()

    @commands.Cog.listener()
    async def on_ready(self) -> None:
        BRAND["icon"] = self.bot.user.display_avatar.url
        # Rattrape les serveurs rejoints pendant que le bot était éteint
        # et ajoute aux anciennes configs les clés apparues depuis.
        for guild in self.bot.guilds:
            ensure_guild_config(guild.id)
        print(f"{self.C.BLUE}[LOGGED] {self.C.WHITE}Logged as {self.bot.user.name} | {self.bot.user.id} | {len(self.bot.guilds)} serveurs")
        await logs(f"Connecté en tant que {self.bot.user} sur {len(self.bot.guilds)} serveurs", 2)


async def setup(bot):
    await bot.add_cog(ready(bot))
