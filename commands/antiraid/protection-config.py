import discord
from discord import app_commands
from discord.ext import commands
from functions.functions import *
from core.embedBuilder import embedBuilder


def state(value: bool) -> str:
    return "`🟢 activé`" if value else "`🔴 désactivé`"


class protectionConfig(commands.Cog):
    def __init__(self, bot):
        self.bot: commands.Bot = bot

    @app_commands.command(name="antispam", description="Configurer l'antispam et l'anti mass-mention")
    @app_commands.describe(module="Module à régler", actif="Activer ou désactiver", limite="Messages (flood) ou mentions (mass-mention) avant sanction", duree="Durée de l'exclusion en minutes")
    @app_commands.choices(module=[
        app_commands.Choice(name="Flood de messages", value="message"),
        app_commands.Choice(name="Mass-mention", value="mentions")
    ])
    async def antispamConfig(self, interaction: discord.Interaction, module: str, actif: bool, limite: app_commands.Range[int, 2, 50] = None, duree: app_commands.Range[int, 1, 40320] = None):
        if not await check_perms(interaction, 2): return
        guildJSON = guild_config(interaction.guild.id)
        cfg = guildJSON["antispam"][module]
        cfg["active"] = actif
        if limite is not None:
            cfg["limit"] = limite
        if duree is not None:
            cfg["duration"] = duree * 60
        save_json(f"./configs/{interaction.guild.id}.json", guildJSON)

        flood, mention = guildJSON["antispam"]["message"], guildJSON["antispam"]["mentions"]
        embed = embedBuilder(
            title="`🛡️`・Antispam",
            color=embed_color(),
            footer=footer(),
            fields={
                "`💬`・Flood": (f"{state(flood['active'])}\n-# {flood['limit']} messages / {flood['interval']}s → exclu {flood['duration'] // 60} min", True),
                "`📣`・Mass-mention": (f"{state(mention['active'])}\n-# {mention['limit']} mentions → exclu {mention['duration'] // 60} min", True),
            }
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @app_commands.command(name="lock-url", description="Verrouiller l'URL personnalisée du serveur")
    @app_commands.describe(actif="Activer ou désactiver le verrouillage")
    async def lockUrlConfig(self, interaction: discord.Interaction, actif: bool):
        if not await check_perms(interaction, 2): return
        code = interaction.guild.vanity_url_code
        if actif and not code:
            return await err_embed(interaction, "Pas d'URL personnalisée", "Ce serveur n'a pas d'URL personnalisée (niveau 3 de boost requis).")
        guildJSON = guild_config(interaction.guild.id)
        guildJSON["lockurl"] = {"active": actif, "code": code if actif else guildJSON["lockurl"].get("code")}
        save_json(f"./configs/{interaction.guild.id}.json", guildJSON)
        embed = embedBuilder(
            title="`🔗`・Lock URL",
            description=f"{state(actif)}\n-# URL protégée : `discord.gg/{code}`" if actif else state(False),
            color=embed_color(),
            footer=footer()
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)


async def setup(bot):
    await bot.add_cog(protectionConfig(bot))
