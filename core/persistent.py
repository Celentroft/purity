"""
Composants persistants : leurs custom_id portent toute l'information nécessaire,
donc les boutons et menus continuent de fonctionner après un redémarrage du bot.
Ils sont enregistrés une fois dans main.py via bot.add_dynamic_items(*PERSISTENT_ITEMS).
"""
import random
import string
import asyncio
import discord
from discord.ui import DynamicItem, Button, Select
from functions.functions import *
from core.embedBuilder import embedBuilder


# ---------------------------------------------------------------------------
# Role reaction
# ---------------------------------------------------------------------------
class RoleReactButton(DynamicItem[Button], template=r"purity:rr:(?P<role>\d+)"):
    def __init__(self, roleId: int) -> None:
        super().__init__(Button(
            style=discord.ButtonStyle.blurple,
            label="Obtenir / retirer le rôle",
            emoji="🪄",
            custom_id=f"purity:rr:{roleId}"
        ))
        self.roleId = roleId

    @classmethod
    async def from_custom_id(cls, interaction, item, match):
        return cls(int(match["role"]))

    async def callback(self, interaction: discord.Interaction) -> None:
        role = interaction.guild.get_role(self.roleId)
        if role is None:
            return await interaction.response.send_message("Ce rôle n'existe plus, préviens le staff.", ephemeral=True)
        try:
            if role in interaction.user.roles:
                await interaction.user.remove_roles(role, reason="Role reaction")
                return await interaction.response.send_message(f"Le rôle {role.mention} t'a été retiré.", ephemeral=True)
            await interaction.user.add_roles(role, reason="Role reaction")
            return await interaction.response.send_message(f"Le rôle {role.mention} t'a été ajouté.", ephemeral=True)
        except discord.HTTPException:
            return await interaction.response.send_message(
                f"Je n'ai pas pu modifier le rôle {role.mention} (il est sûrement au-dessus du mien).", ephemeral=True
            )


# ---------------------------------------------------------------------------
# Captcha
# ---------------------------------------------------------------------------
class CaptchaButton(DynamicItem[Button], template=r"purity:captcha:(?P<role>\d+)"):
    def __init__(self, roleId: int) -> None:
        super().__init__(Button(
            style=discord.ButtonStyle.blurple,
            label="Se vérifier",
            emoji="🛡️",
            custom_id=f"purity:captcha:{roleId}"
        ))
        self.roleId = roleId

    @classmethod
    async def from_custom_id(cls, interaction, item, match):
        return cls(int(match["role"]))

    async def callback(self, interaction: discord.Interaction) -> None:
        role = interaction.guild.get_role(self.roleId)
        if role is None:
            return await interaction.response.send_message("Le rôle de vérification n'existe plus, préviens le staff.", ephemeral=True)
        if role in interaction.user.roles:
            return await interaction.response.send_message("Tu es déjà vérifié ✅", ephemeral=True)

        code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
        file = discord.File(gen_captcha(code), filename='captcha.png')
        embed = embedBuilder(
            title="`🛡️`・Vérification",
            description="*Écris le code de l'image dans ce salon. Tu as **60 secondes**.*",
            color=embed_color(),
            footer=footer()
        )
        embed.set_image(url="attachment://captcha.png")
        await interaction.response.send_message(embed=embed, file=file, ephemeral=True)

        def check(m: discord.Message) -> bool:
            return m.author.id == interaction.user.id and m.channel.id == interaction.channel.id

        try:
            response = await interaction.client.wait_for('message', check=check, timeout=60)
        except asyncio.TimeoutError:
            await interaction.followup.send("Temps écoulé ⏱️", ephemeral=True)
            try: await interaction.user.kick(reason="Captcha : temps écoulé")
            except discord.HTTPException: pass
            return

        try: await response.delete()
        except discord.HTTPException: pass

        if response.content.strip().upper() != code:
            await interaction.followup.send("Code incorrect ❌", ephemeral=True)
            try: await interaction.user.kick(reason="Captcha : code incorrect")
            except discord.HTTPException: pass
            return

        try:
            await interaction.user.add_roles(role, reason="Captcha réussi")
            await interaction.followup.send(f"Bienvenue ! Le rôle {role.mention} t'a été ajouté ✅", ephemeral=True)
        except discord.HTTPException:
            await interaction.followup.send("Je n'ai pas pu t'attribuer le rôle, contacte un membre du staff.", ephemeral=True)


# ---------------------------------------------------------------------------
# Tickets
# ---------------------------------------------------------------------------
class TicketSelect(DynamicItem[Select], template=r"purity:ticket:(?P<category>\d+)"):
    def __init__(self, categoryId: int, options) -> None:
        super().__init__(Select(
            placeholder="📩 Choisis le motif de ton ticket",
            min_values=1,
            max_values=1,
            options=list(options),
            custom_id=f"purity:ticket:{categoryId}"
        ))
        self.categoryId = categoryId

    @classmethod
    def from_options_list(cls, categoryId: int, optionsList) -> "TicketSelect":
        return cls(categoryId, [
            discord.SelectOption(
                label=element['title'],
                description=element['description'],
                emoji=element['emojis'],
                value=element['title']
            ) for element in optionsList
        ])

    @classmethod
    async def from_custom_id(cls, interaction, item, match):
        return cls(int(match["category"]), item.options)

    async def callback(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer(ephemeral=True)
        category = interaction.guild.get_channel(self.categoryId)
        if not isinstance(category, discord.CategoryChannel):
            return await interaction.followup.send("La catégorie des tickets n'existe plus, préviens le staff.", ephemeral=True)

        existing = discord.utils.find(lambda c: c.topic == f"ticket:{interaction.user.id}", category.text_channels)
        if existing:
            return await interaction.followup.send(f"Tu as déjà un ticket ouvert : {existing.mention}", ephemeral=True)

        overwrites = {
            interaction.guild.default_role: discord.PermissionOverwrite(view_channel=False),
            interaction.user: discord.PermissionOverwrite(view_channel=True, send_messages=True, attach_files=True),
            interaction.guild.me: discord.PermissionOverwrite(view_channel=True, manage_channels=True),
        }
        ticketRoles = guild_config(interaction.guild.id).get("tickets", {}).get("roles", [])
        for role in interaction.guild.roles:
            if role.permissions.administrator or role.id in ticketRoles:
                overwrites[role] = discord.PermissionOverwrite(view_channel=True)

        reason = self.item.values[0]
        channel = await category.create_text_channel(
            name=f"ticket-{interaction.user.name}"[:90],
            topic=f"ticket:{interaction.user.id}",
            overwrites=overwrites
        )
        embed = embedBuilder(
            title="`✨`・Ticket ouvert",
            description=f"*Motif : **{reason}***\n\nUn membre du staff va te prendre en charge, merci de patienter.",
            color=embed_color(),
            footer=footer()
        )
        view = discord.ui.View(timeout=None)
        view.add_item(TicketCloseButton())
        await channel.send(content=interaction.user.mention, embed=embed, view=view)
        await interaction.followup.send(f"Ton ticket a été ouvert : {channel.mention}", ephemeral=True)


class TicketCloseButton(DynamicItem[Button], template=r"purity:ticket-close"):
    def __init__(self) -> None:
        super().__init__(Button(
            style=discord.ButtonStyle.red,
            label="Fermer le ticket",
            emoji="🔒",
            custom_id="purity:ticket-close"
        ))

    @classmethod
    async def from_custom_id(cls, interaction, item, match):
        return cls()

    async def callback(self, interaction: discord.Interaction) -> None:
        await interaction.response.send_message("🔒 Ticket fermé, ce salon sera supprimé dans 5 secondes.")
        await asyncio.sleep(5)
        try:
            await interaction.channel.delete(reason=f"Ticket fermé par {interaction.user}")
        except discord.HTTPException:
            pass


# ---------------------------------------------------------------------------
# Vocaux temporaires
# ---------------------------------------------------------------------------
TEMP_VOICE_ACTIONS = {
    "name": ("Renommer", "✏️", discord.ButtonStyle.gray),
    "lock": ("Verrouiller", "🔐", discord.ButtonStyle.gray),
    "unlock": ("Déverrouiller", "🔓", discord.ButtonStyle.gray),
    "hide": ("Cacher", "🙈", discord.ButtonStyle.gray),
    "unhide": ("Afficher", "👀", discord.ButtonStyle.gray),
    "delete": ("Supprimer", "🗑️", discord.ButtonStyle.red),
}


class TempVoiceButton(DynamicItem[Button], template=r"purity:tv:(?P<action>[a-z]+):(?P<owner>\d+)"):
    def __init__(self, action: str, ownerId: int) -> None:
        label, emoji, style = TEMP_VOICE_ACTIONS[action]
        super().__init__(Button(style=style, label=label, emoji=emoji, custom_id=f"purity:tv:{action}:{ownerId}"))
        self.action = action
        self.ownerId = ownerId

    @classmethod
    async def from_custom_id(cls, interaction, item, match):
        if match["action"] not in TEMP_VOICE_ACTIONS:
            raise ValueError("unknown temp voice action")
        return cls(match["action"], int(match["owner"]))

    @staticmethod
    def panel(ownerId: int) -> discord.ui.View:
        view = discord.ui.View(timeout=None)
        for action in TEMP_VOICE_ACTIONS:
            view.add_item(TempVoiceButton(action, ownerId))
        return view

    async def callback(self, interaction: discord.Interaction) -> None:
        if interaction.user.id != self.ownerId:
            return await unauthorized(interaction)
        channel = interaction.channel
        if not isinstance(channel, discord.VoiceChannel):
            return await interaction.response.send_message("Ce panel n'est plus lié à un salon vocal.", ephemeral=True)

        if self.action == "name":
            from views.tempVoc.nameModal import nameTempVoiceModal
            return await interaction.response.send_modal(nameTempVoiceModal(channel))
        if self.action == "lock":
            await channel.edit(user_limit=max(len(channel.members), 1))
            return await interaction.response.send_message("🔐 Salon verrouillé.", ephemeral=True)
        if self.action == "unlock":
            await channel.edit(user_limit=None)
            return await interaction.response.send_message("🔓 Salon déverrouillé.", ephemeral=True)
        if self.action == "hide":
            overwrites = {member: discord.PermissionOverwrite(view_channel=True) for member in channel.members}
            overwrites[interaction.guild.default_role] = discord.PermissionOverwrite(view_channel=False)
            await channel.edit(overwrites=overwrites)
            return await interaction.response.send_message("🙈 Salon caché pour les autres.", ephemeral=True)
        if self.action == "unhide":
            await channel.edit(overwrites={interaction.guild.default_role: discord.PermissionOverwrite(view_channel=True)})
            return await interaction.response.send_message("👀 Salon de nouveau visible.", ephemeral=True)
        if self.action == "delete":
            await interaction.response.send_message("🗑️ Le salon va être supprimé dans 3 secondes.", ephemeral=True)
            await asyncio.sleep(3)
            try: await channel.delete(reason="Vocal temporaire supprimé par son propriétaire")
            except discord.HTTPException: pass


PERSISTENT_ITEMS = (RoleReactButton, CaptchaButton, TicketSelect, TicketCloseButton, TempVoiceButton)
