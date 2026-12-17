import os
import time
import random
import discord
from discord.ext import commands, tasks
from discord import app_commands
from functions.functions import *
from core.embedBuilder import embedBuilder

GIVEAWAYS_PATH = "./data/giveaways.json"
UNITS = {"sec": 1, "min": 60, "hour": 3600, "day": 86400, "week": 604800}


def load_giveaways() -> dict:
    if not os.path.exists(GIVEAWAYS_PATH):
        return {}
    return load_json_file(GIVEAWAYS_PATH)


async def draw_winners(bot: commands.Bot, message: discord.Message, count: int) -> list:
    reaction = discord.utils.get(message.reactions, emoji="🎉")
    if reaction is None:
        return []
    participants = [user async for user in reaction.users() if not user.bot]
    return random.sample(participants, min(count, len(participants)))


class gstart(commands.Cog):
    """Giveaways sauvegardés sur disque : ils survivent aux redémarrages du bot."""

    def __init__(self, bot):
        self.bot: commands.Bot = bot
        self.checkGiveaways.start()

    def cog_unload(self):
        self.checkGiveaways.cancel()

    @app_commands.command(name="giveaway-start", description="Lancer un giveaway")
    @app_commands.describe(gain="Ce qui est à gagner", temps="Durée", unit="Unité de la durée", gagnants="Nombre de gagnants", by="Offert par", condition="Condition de participation")
    @app_commands.choices(
        unit=[
            app_commands.Choice(name="secondes", value="sec"),
            app_commands.Choice(name="minutes", value="min"),
            app_commands.Choice(name="heures", value="hour"),
            app_commands.Choice(name="jours", value="day"),
            app_commands.Choice(name="semaines", value="week")
        ]
    )
    async def gstar(self, interaction: discord.Interaction, gain: str, temps: app_commands.Range[int, 1, 10000], unit: str, gagnants: app_commands.Range[int, 1, 50], by: discord.Member = None, condition: str = None):
        if not await check_perms(interaction, 2): return
        endAt = int(time.time()) + temps * UNITS[unit]
        if endAt - time.time() > 60 * 86400:
            return await err_embed(interaction, "Durée trop longue", "Un giveaway ne peut pas durer plus de 60 jours.")

        await interaction.response.defer()
        embed = embedBuilder(
            title=f"`🎉`・{gain}",
            description=f"*Réagis avec 🎉 pour participer !*\n\n> **Fin :** <t:{endAt}:F> (<t:{endAt}:R>)\n> **Gagnants :** `{gagnants}`",
            color=embed_color(),
            footer=footer()
        )
        if by:
            embed.add_field(name="`🥏`・Offert par", value=by.mention, inline=True)
        if condition:
            embed.add_field(name="`🪄`・Condition", value=f"*{condition}*", inline=True)
        message: discord.Message = await interaction.followup.send(embed=embed, wait=True)
        await message.add_reaction('🎉')

        giveaways = load_giveaways()
        giveaways[str(message.id)] = {
            "guild": interaction.guild.id,
            "channel": message.channel.id,
            "endAt": endAt,
            "winners": gagnants,
            "gain": gain,
            "ended": False
        }
        save_json(GIVEAWAYS_PATH, giveaways)

    @tasks.loop(seconds=15)
    async def checkGiveaways(self):
        giveaways = load_giveaways()
        now = time.time()
        changed = False
        for messageId, data in giveaways.items():
            if data["ended"] or data["endAt"] > now:
                continue
            data["ended"] = True
            changed = True
            channel = self.bot.get_channel(data["channel"])
            if channel is None:
                continue
            try:
                message = await channel.fetch_message(int(messageId))
            except discord.HTTPException:
                continue
            winners = await draw_winners(self.bot, message, data["winners"])
            if not winners:
                await message.reply("😕 Personne n'a participé au giveaway, aucun gagnant.")
                continue
            mentions = ", ".join(winner.mention for winner in winners)
            await message.reply(f"🎉 Félicitations {mentions} ! Vous remportez **{data['gain']}**.")
            embed = message.embeds[0] if message.embeds else None
            if embed:
                embed.description = f"*Giveaway terminé.*\n\n> **Gagnant(s) :** {mentions}"
                try: await message.edit(embed=embed)
                except discord.HTTPException: pass
        if changed:
            # On ne garde que les giveaways terminés depuis moins de 7 jours (pour le reroll)
            giveaways = {k: v for k, v in giveaways.items() if not v["ended"] or v["endAt"] > now - 7 * 86400}
            save_json(GIVEAWAYS_PATH, giveaways)

    @checkGiveaways.before_loop
    async def beforeCheck(self):
        await self.bot.wait_until_ready()


async def setup(bot):
    await bot.add_cog(gstart(bot))
