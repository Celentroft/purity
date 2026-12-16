import discord
from discord import app_commands
from discord.ext import commands
from functions.functions import *
from commands.giveaway.gstart import draw_winners


class reroll(commands.Cog):
    def __init__(self, bot):
        self.bot: commands.Bot = bot

    @app_commands.command(name="giveaway-reroll", description="Refaire un tirage pour un giveaway de ce salon")
    @app_commands.describe(message="ID du message du giveaway", gagnants="Nombre de nouveaux gagnants")
    async def reroll(self, interaction: discord.Interaction, message: str, gagnants: app_commands.Range[int, 1, 50] = 1):
        if not await check_perms(interaction, 2): return
        if not message.isdigit():
            return await err_embed(interaction, "Message invalide", "L'id du message que vous avez fourni est invalide.")

        await interaction.response.defer()
        try:
            giveawayMessage = await interaction.channel.fetch_message(int(message))
        except discord.HTTPException:
            return await err_embed(interaction, "Message introuvable", "Ce message n'existe pas dans ce salon.", followup=True)

        winners = await draw_winners(self.bot, giveawayMessage, gagnants)
        if not winners:
            return await err_embed(interaction, "Aucun participant", "Personne n'a réagi avec 🎉 à ce giveaway.", followup=True, ephemeral=False)
        mentions = ", ".join(winner.mention for winner in winners)
        return await interaction.followup.send(f"🎉 Nouveau tirage : félicitations {mentions} !")


async def setup(bot):
    await bot.add_cog(reroll(bot))
