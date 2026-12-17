import discord
from discord.ext import commands
from functions.functions import *
from core.embedBuilder import embedBuilder


class lockUrl(commands.Cog):
    """Remet l'URL personnalisée (vanity) du serveur si quelqu'un d'autre qu'un owner la modifie."""

    def __init__(self, bot):
        self.bot: commands.Bot = bot

    @commands.Cog.listener()
    async def on_guild_update(self, before: discord.Guild, after: discord.Guild):
        lock = guild_config(after.id).get("lockurl", {})
        if not lock.get("active") or not lock.get("code"):
            return
        if after.vanity_url_code == lock["code"]:
            return

        author = None
        try:
            async for entry in after.audit_logs(limit=5, action=discord.AuditLogAction.guild_update):
                if getattr(entry.after, "vanity_url_code", None) is not None or getattr(entry.before, "vanity_url_code", None) is not None:
                    author = entry.user
                    break
        except discord.HTTPException:
            pass
        if author and (author.id == self.bot.user.id or await check_id_perms(author, after, 2)):
            return

        try:
            await after.edit(vanity_code=lock["code"], reason="Lock URL")
            restored = True
        except discord.HTTPException:
            restored = False
        if author:
            try: await after.ban(author, reason="Lock URL : modification de l'URL du serveur")
            except discord.HTTPException: pass

        channel = await check_if_logs(after, "raidlogs")
        if channel:
            embed = embedBuilder(
                title="`🔗`・Lock URL",
                description=(
                    f"*L'URL du serveur a été modifiée par {author.mention if author else 'un inconnu'}.*\n"
                    f"> **Restaurée :** `{'oui' if restored else 'non (permissions manquantes)'}` → `discord.gg/{lock['code']}`"
                ),
                color=embed_color(),
                footer=footer()
            )
            try: await channel.send(embed=embed)
            except discord.HTTPException: pass


async def setup(bot):
    await bot.add_cog(lockUrl(bot))
