import discord
from discord.ext import commands
from functions.functions import *
from core.embedBuilder import embedBuilder


class guildAdd(commands.Cog):
    def __init__(self, bot):
        self.bot: commands.Bot = bot

    async def notify_buyers(self, embed: discord.Embed) -> None:
        for buyerId in load_json()['buyer']:
            try:
                user = self.bot.get_user(buyerId) or await self.bot.fetch_user(buyerId)
                await user.send(embed=embed)
            except Exception as e:
                await logs(f"DM impossible au buyer {buyerId} : {e}", 2)

    @commands.Cog.listener()
    async def on_guild_join(self, guild: discord.Guild):
        config = load_json()
        if config['guildjoin'] == False:
            await self.notify_buyers(embedBuilder(
                title="`➕`・Ajout de serveur refusé",
                description=f"*Un membre a essayé de m'ajouter au serveur **{guild.name}** (`{guild.id}`). L'antijoin étant activé, je l'ai quitté.*",
                color=embed_color(),
                footer=footer()
            ))
            return await guild.leave()

        ensure_guild_config(guild.id)
        await self.notify_buyers(embedBuilder(
            title="`➕`・Ajout de serveur",
            description=f"*J'ai été ajouté au serveur **{guild.name}** (`{guild.id}`) — {guild.member_count} membres.*",
            color=embed_color(),
            footer=footer()
        ))


async def setup(bot):
    await bot.add_cog(guildAdd(bot))
