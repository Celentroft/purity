import io
import os
import re
import copy
import json
import random
import logging
import discord
from typing import Dict, Any
from datetime import datetime
from logging.handlers import RotatingFileHandler
from core.embedBuilder import embedBuilder
from PIL import Image, ImageDraw, ImageFont, ImageFilter

# ---------------------------------------------------------------------------
# Stockage JSON : lecture mise en cache (par mtime) + écriture atomique
# ---------------------------------------------------------------------------
_jsonCache: Dict[str, tuple] = {}
_GUILD_CONFIG_RE = re.compile(r"configs[\\/](\d+)\.json$")


def _read_cached(filePath: str) -> Any:
    mtime = os.path.getmtime(filePath)
    cached = _jsonCache.get(filePath)
    if cached is None or cached[0] != mtime:
        with open(filePath, 'r', encoding='utf-8') as f:
            cached = (mtime, json.load(f))
        _jsonCache[filePath] = cached
    return copy.deepcopy(cached[1])


def save_json(filePath: str, data: Any) -> None:
    """Écrit le fichier de façon atomique (pas de JSON corrompu en cas de crash ou d'events simultanés)."""
    directory = os.path.dirname(filePath) or "."
    os.makedirs(directory, exist_ok=True)
    tmpPath = f"{filePath}.tmp"
    with open(tmpPath, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=4, ensure_ascii=False)
    os.replace(tmpPath, filePath)
    _jsonCache.pop(filePath, None)


def _merge_defaults(target: Dict[str, Any], defaults: Dict[str, Any]) -> bool:
    changed = False
    for key, value in defaults.items():
        if key not in target:
            target[key] = copy.deepcopy(value)
            changed = True
        elif isinstance(value, dict) and isinstance(target[key], dict) and value:
            changed = _merge_defaults(target[key], value) or changed
    return changed


def ensure_guild_config(guildId: int) -> Dict[str, Any]:
    """Crée la config du serveur si elle manque et ajoute les clés ajoutées depuis (migrations)."""
    from models.configuration import configuration
    filePath = f"./configs/{guildId}.json"
    if not os.path.exists(filePath):
        data = copy.deepcopy(configuration)
        save_json(filePath, data)
        return data
    data = _read_cached(filePath)
    if _merge_defaults(data, configuration):
        save_json(filePath, data)
    return data


def guild_config(guildId: int) -> Dict[str, Any]:
    return load_json_file(f"./configs/{guildId}.json")


def load_json() -> Dict[str, Any]:
    return _read_cached("config.json")

def embed_color() -> int:
    config: Dict[str, Any] = load_json()
    return int(config['color'], 16)

def footer() -> str:
    # L'heure est affichée par Discord via le timestamp de l'embed (heure locale de chaque membre)
    return "Purity"

def load_json_file(filePath: str) -> Dict[str, Any]:
    match = _GUILD_CONFIG_RE.search(filePath)
    if match and not os.path.exists(filePath):
        return ensure_guild_config(int(match.group(1)))
    return _read_cached(filePath)

async def unauthorized(interaction: discord.Interaction) -> None:
    embed: embedBuilder = embedBuilder(
        title="`❌`・Commande non autorisée",
        description="*Vous n'avez pas la permission d'utiliser cette commande.*",
        color=embed_color(),
        footer=footer()
    )
    return await interaction.response.send_message(embed=embed, ephemeral=True)

async def check_perms(interaction: discord.Interaction, number: int) -> bool:
    config: Dict[str, Any] = load_json()
    if interaction.guild is None:
        await unauthorized(interaction)
        return False
    guildConfig: Dict[str, Any] = guild_config(interaction.guild.id)
    interactionUser: int = interaction.user.id
    isOwner: bool = interactionUser in guildConfig['ownerlist']
    isWhitelist: bool = interactionUser in guildConfig['whitelist']
    if number == 1:
        if interactionUser not in config['buyer'] and not isOwner and not isWhitelist:
            await unauthorized(interaction)
            return False
        else:
            return True
    elif number == 2:
        if interactionUser not in config['buyer'] and not isOwner:
            await unauthorized(interaction)
            return False
        else:
            return True
    elif number == 3:
        if interactionUser not in config['buyer']:
            await unauthorized(interaction)
            return False
        else:
            return True

_LOG_TYPES = {1: "COMMAND", 2: "EVENT", 3: "VIEWS", 4: "ERROR"}


def get_logger() -> logging.Logger:
    logger = logging.getLogger("purity")
    if not logger.handlers:
        os.makedirs("./logs", exist_ok=True)
        handler = RotatingFileHandler("./logs/logs.log", maxBytes=2_000_000, backupCount=3, encoding="utf-8")
        handler.setFormatter(logging.Formatter("[%(asctime)s] [%(levelname)s] %(message)s", "%Y-%m-%d %H:%M:%S"))
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
    return logger


async def logs(content: str, logsTypes: int, interaction: discord.Interaction = None) -> None:
    who = f"[{interaction.user.name}] [{interaction.user.id}] " if interaction else ""
    level = logging.ERROR if logsTypes == 4 else logging.INFO
    get_logger().log(level, f"[{_LOG_TYPES.get(logsTypes, 'LOG')}] {who}- {content}")

def time_now(choice: bool = None) -> str:
    if choice == None:
        now: str = datetime.now().strftime("%H:%M:%S")
        return now
    else:
        if choice == True:
            nowHour = datetime.now().strftime("%H:%M:%S")
            nowYear = datetime.now().strftime("%d:%m:%Y")
            return f"{nowYear} à {nowHour}"

async def check_if_logs(guild: discord.Guild, logsType: str) -> (discord.abc.GuildChannel | None):
    guildJSON: Dict[str, Any] = guild_config(guild.id)
    logsConfig: Any = guildJSON['logs'][logsType]
    if logsConfig['alive'] == True:
        if logsConfig['channel'] != None:
            logsChannel: discord.abc.GuildChannel | None = discord.utils.get(guild.channels, id=logsConfig['channel'])
            if logsChannel != None:
                return logsChannel
            else:
                return None
        else:
            return None
    else:
        return None
        
def format_date(choice: str, toFormat: datetime) -> (str | None):
    if choice == "hour":
        return toFormat.strftime("%H:%M:%S")
    elif choice == "year":
        return toFormat.strftime("%d/%m/%Y")
    elif choice == "all":
        a: str = toFormat.strftime("%H:%M:%S")
        b: str = toFormat.strftime("%d/%m/%Y")
        return f"{b} à {a}"
    

async def err_embed(interaction: discord.Interaction, title: str, description: str, followup: bool = None, ephemeral: bool = None) -> None:
    embed: embedBuilder = embedBuilder(
        title=f"`❌`・{title}",
        description=f"*{description}*",
        color=embed_color(),
        footer=footer()
    )
    ephemeral = True if ephemeral == None else ephemeral
    if followup == None:
        return await interaction.response.send_message(embed=embed, ephemeral=ephemeral)
    elif followup == True:
        return await interaction.followup.send(embed=embed, ephemeral=ephemeral)
    elif followup == False:
        return await interaction.response.send_message(embed=embed, ephemeral=ephemeral)
    


async def check_id_perms(member: discord.Member | discord.User, guild: discord.Guild, number: int) -> bool:
    config: Dict[str, Any] = load_json()
    guildConfig: Dict[str, Any] = guild_config(guild.id)
    memberId: int = member.id
    isOwner: bool = memberId in guildConfig['ownerlist']
    isWhitelist: bool = memberId in guildConfig['whitelist']
    if number == 1:
        if memberId not in config['buyer'] and not isOwner and not isWhitelist:
            return False
        else:
            return True
    elif number == 2:
        if memberId not in config['buyer'] and not isOwner:
            return False
        else:
            return True
    elif number == 3:
        if memberId not in config['buyer']:
            return False
        else:
            return True
        

def lang(element: str) -> str:
    config = load_json()
    langfile = _read_cached(f"./lang/{config['lang']}")
    return langfile.get(element, element)


def gen_captcha(code):
    img = Image.new('RGB', (600, 200), color=(255, 255, 255))  
    d = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("arial.ttf", 50)  
    except IOError:
        font = ImageFont.load_default()  
    x_start = 20
    for char in code:
        angle = random.randint(-30, 30)
        char_font_size = random.randint(40, 70)
        font = ImageFont.truetype("arial.ttf", char_font_size)
        char_img = Image.new('RGBA', (80, 80), color=(255, 255, 255, 0)) 
        char_draw = ImageDraw.Draw(char_img)
        char_draw.text((10, 10), char, font=font, fill=(0, 0, 0))
        char_img = char_img.rotate(angle, expand=1)
        img.paste(char_img, (x_start, random.randint(30, 70)), char_img)  
        x_start += char_font_size + random.randint(5, 15)
    for _ in range(5):
        start_point = (random.randint(0, 600), random.randint(0, 200))
        end_point = (random.randint(0, 600), random.randint(0, 200))
        d.line([start_point, end_point], fill=(0, 0, 0), width=2)
    img = img.filter(ImageFilter.GaussianBlur(1))
    buf = io.BytesIO()
    img.save(buf, format='PNG')
    buf.seek(0)
    return buf