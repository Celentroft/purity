import discord
from discord.ext import commands
from discord import app_commands
from functions.functions import *
from core.embedBuilder import embedBuilder

# Catégories affichées dans /help (clé = dossier dans commands/)
CATEGORIES = {
    "antiraid":      ("Antiraid",      "🛡️", "Protection du serveur contre les raids"),
    "moderation":    ("Modération",    "🔨", "Sanctions, warns et nettoyage"),
    "gestion":       ("Gestion",       "🛠️", "Salons, rôles et membres"),
    "configuration": ("Configuration", "⚙️", "Tickets, captcha, rôles, messages d'arrivée…"),
    "logs":          ("Logs",          "📂", "Journalisation automatique"),
    "voice":         ("Vocal",         "🔊", "Gestion des salons vocaux"),
    "giveaway":      ("Giveaway",      "🎉", "Concours et tirages"),
    "informations":  ("Informations",  "📊", "Infos et statistiques"),
    "invites":       ("Invitations",   "📨", "Suivi des invitations"),
    "utils":         ("Utilitaire",    "✨", "Outils pratiques"),
    "backup":        ("Backup",        "🧱", "Sauvegarde et restauration du serveur"),
    "client":        ("Client",        "🤖", "Gestion du bot (owners)"),
    "help":          ("Aide",          "🪄", "Ce menu"),
}


def command_category(command: app_commands.Command) -> str:
    parts = command.callback.__module__.split(".")
    return parts[1] if len(parts) > 2 and parts[0] == "commands" else "utils"


def command_usage(command: app_commands.Command) -> str:
    args = [f"[{p.display_name}]" if p.required else f"({p.display_name})" for p in command.parameters]
    return " ".join([f"/{command.qualified_name}", *args])


def group_commands(bot: commands.Bot) -> dict:
    grouped = {}
    for command in bot.tree.walk_commands():
        if isinstance(command, app_commands.Command):
            grouped.setdefault(command_category(command), []).append(command)
    for key in grouped:
        grouped[key].sort(key=lambda c: c.qualified_name)
    return dict(sorted(grouped.items(), key=lambda kv: list(CATEGORIES).index(kv[0]) if kv[0] in CATEGORIES else 99))


def home_embed(bot: commands.Bot, grouped: dict) -> embedBuilder:
    total = sum(len(v) for v in grouped.values())
    lines = []
    for key, cmds in grouped.items():
        label, emoji, desc = CATEGORIES.get(key, (key.capitalize(), "📁", ""))
        lines.append(f"{emoji} **{label}** · `{len(cmds)}`\n-# {desc}")
    embed = embedBuilder(
        title="`🪄`・Centre d'aide",
        description=(
            f"Salut ! Je suis {bot.user.mention}, un bot de **sécurité** et de **gestion** de serveur.\n"
            f"Choisis une catégorie dans le menu ci-dessous.\n\n"
            f"> `{total}` commandes · `{len(bot.guilds)}` serveurs · `{round(bot.latency * 1000)} ms`\n"
            f"> `[ ]` obligatoire · `( )` optionnel"
        ),
        color=embed_color(),
        footer=footer(),
        thumbnailUrl=bot.user.display_avatar.url
    )
    half = (len(lines) + 1) // 2
    embed.add_field(name="\u200b", value="\n".join(lines[:half]) or "\u200b", inline=True)
    embed.add_field(name="\u200b", value="\n".join(lines[half:]) or "\u200b", inline=True)
    return embed


def category_embed(bot: commands.Bot, key: str, cmds: list) -> embedBuilder:
    label, emoji, desc = CATEGORIES.get(key, (key.capitalize(), "📁", ""))
    body = "\n\n".join(
        f"**`/{c.qualified_name}`** — {c.description}\n-# {command_usage(c)}" for c in cmds
    )
    return embedBuilder(
        title=f"`{emoji}`・{label}",
        description=f"*{desc}*\n\n{body}"[:4000],
        color=embed_color(),
        footer=f"{footer()} • {len(cmds)} commande(s)",
        thumbnailUrl=bot.user.display_avatar.url
    )


class HelpView(discord.ui.View):
    def __init__(self, bot: commands.Bot, userId: int):
        super().__init__(timeout=300)
        self.bot = bot
        self.userId = userId
        self.grouped = group_commands(bot)
        options = [discord.SelectOption(label="Accueil", value="home", emoji="🏠")]
        for key, cmds in self.grouped.items():
            label, emoji, desc = CATEGORIES.get(key, (key.capitalize(), "📁", ""))
            options.append(discord.SelectOption(label=label, value=key, emoji=emoji, description=f"{len(cmds)} commande(s) · {desc}"[:100]))
        self.menu.options = options[:25]

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.userId:
            await unauthorized(interaction)
            return False
        return True

    @discord.ui.select(placeholder="📚 Choisis une catégorie", min_values=1, max_values=1)
    async def menu(self, interaction: discord.Interaction, select: discord.ui.Select):
        key = select.values[0]
        embed = home_embed(self.bot, self.grouped) if key == "home" else category_embed(self.bot, key, self.grouped[key])
        await interaction.response.edit_message(embed=embed, view=self)


class helpCommand(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="help", description="Afficher le centre d'aide")
    async def helpcommand(self, interaction: discord.Interaction):
        view = HelpView(self.bot, interaction.user.id)
        return await interaction.response.send_message(embed=home_embed(self.bot, view.grouped), view=view, ephemeral=True)


async def setup(bot):
    await bot.add_cog(helpCommand(bot))
