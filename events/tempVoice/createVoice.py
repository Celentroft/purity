import json
import discord
from discord.ext import commands
from functions.functions import *
from core.embedBuilder import embedBuilder
from core.persistent import TempVoiceButton

class createVoice(commands.Cog):
    def __init__(self, bot: commands.Cog) -> None:
        self.bot: commands.Bot = bot

    @commands.Cog.listener()
    async def on_voice_state_update(self, member: discord.Member, before: discord.VoiceState, after: discord.VoiceState):
        if after.channel != None:
            guildJSON = load_json_file(f'./configs/{member.guild.id}.json')
            for element in guildJSON['configuration']['tempvoices']['configs']:
                if after.channel.id == int(element):
                    category = discord.utils.get(member.guild.categories, id=guildJSON['configuration']['tempvoices']['configs'][element]['category'])
                    if category:
                        try:
                            toMoveChannel = await category.create_voice_channel(name=f"{member.name}")
                        except Exception as e: return print(e)
                        try:
                            embed = embedBuilder(
                                title="`⚙️`・Salon vocal temporaire",
                                description=f"*Te voici dans ton salon vocal temporaire, tu peux le gerer via cet embed.*",
                                color=embed_color(),
                                footer=footer()
                            )
                            view = TempVoiceButton.panel(member.id)

                            await toMoveChannel.send(embed=embed, view=view, content=member.mention)
                            await member.move_to(toMoveChannel)
                            activeList = guildJSON['configuration']['tempvoices']['active']
                            activeList.append(toMoveChannel.id)
                            save_json(f'./configs/{member.guild.id}.json', guildJSON)
                            
                        except Exception as e: return print(e)

async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(createVoice(bot))