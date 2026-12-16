import time
import discord
from datetime import timedelta
from collections import defaultdict, deque
from discord.ext import commands
from functions.functions import *
from core.embedBuilder import embedBuilder


class antispam(commands.Cog):
    """Antispam (flood de messages) + anti mass-mention, avec exclusion des owners/whitelist."""

    def __init__(self, bot):
        self.bot: commands.Bot = bot
        self.history = defaultdict(deque)  # (guildId, userId) -> timestamps

    async def punish(self, message: discord.Message, seconds: int, reason: str) -> None:
        try:
            await message.author.timeout(timedelta(seconds=seconds), reason=f"Antispam : {reason}")
        except discord.HTTPException:
            return
        channel = await check_if_logs(message.guild, "raidlogs")
        if channel:
            embed = embedBuilder(
                title="`🛡️`・Antispam",
                description=f"*{message.author.mention} (`{message.author.id}`) a été exclu `{seconds // 60} min`.*\n> **Raison :** {reason}\n> **Salon :** {message.channel.mention}",
                color=embed_color(),
                footer=footer()
            )
            try: await channel.send(embed=embed)
            except discord.HTTPException: pass

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.guild is None or message.author.bot or not isinstance(message.author, discord.Member):
            return
        config = guild_config(message.guild.id).get("antispam", {})
        mentionsCfg, messageCfg = config.get("mentions", {}), config.get("message", {})
        if not mentionsCfg.get("active") and not messageCfg.get("active"):
            return
        if message.author.guild_permissions.manage_messages or await check_id_perms(message.author, message.guild, 1):
            return

        if mentionsCfg.get("active"):
            mentionCount = len(set(message.mentions)) + len(message.role_mentions) + (5 if message.mention_everyone else 0)
            if mentionCount >= mentionsCfg.get("limit", 5):
                try: await message.delete()
                except discord.HTTPException: pass
                return await self.punish(message, mentionsCfg.get("duration", 600), f"mass-mention ({mentionCount} mentions)")

        if messageCfg.get("active"):
            key = (message.guild.id, message.author.id)
            now = time.monotonic()
            stamps = self.history[key]
            stamps.append(now)
            while stamps and now - stamps[0] > messageCfg.get("interval", 5):
                stamps.popleft()
            if len(stamps) >= messageCfg.get("limit", 6):
                stamps.clear()
                try:
                    await message.channel.purge(limit=20, check=lambda m: m.author.id == message.author.id, reason="Antispam")
                except discord.HTTPException:
                    pass
                await self.punish(message, messageCfg.get("duration", 300), f"flood ({messageCfg.get('limit', 6)} messages en {messageCfg.get('interval', 5)}s)")


async def setup(bot):
    await bot.add_cog(antispam(bot))
