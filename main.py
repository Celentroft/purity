# Developed by Celentroft
# Github: https://github.com/Celentroft
# Telegram: https://t.me/scarlxrd_1337

import discord
from core._colors import Colors
from discord.ext import commands
from functions.functions import load_json, get_logger
from core.persistent import PERSISTENT_ITEMS
from loaders.commandsLoader import commandsLoader
from loaders.eventsLoader import eventsLoader


class MyBot(commands.Bot):
    def __init__(self) -> None:
        self.C = Colors()
        self.eventsCount = 0
        super().__init__(
            command_prefix="dontneedaprefix",
            intents=discord.Intents.all(),
            help_command=None
        )

    async def setup_hook(self) -> None:
        # Exécuté une seule fois au lancement (contrairement à on_ready, rappelé à chaque reconnexion)
        print(f"{self.C.YELLOW}[UPDATING] {self.C.WHITE}Loading commands & events...")
        await commandsLoader(self).load_commands()
        self.eventsCount = await eventsLoader(self).load_events()
        self.add_dynamic_items(*PERSISTENT_ITEMS)
        synced = await self.tree.sync()
        print(f"{self.C.GREEN}[SUCCESS] {self.C.WHITE}{len(synced)} slash commands synced, {self.eventsCount} events loaded")


get_logger()
config = load_json()
client = MyBot()
client.run(config['token'])
