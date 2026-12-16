import discord
from typing import Dict, Tuple, Optional

# Icône de marque : renseignée au démarrage avec l'avatar du bot (voir main.py)
BRAND = {"name": "Purity", "icon": None}


class embedBuilder(discord.Embed):
    """Embed maison : footer de marque + horodatage automatiques pour une interface homogène."""

    def __init__(
            self, *,
            fields: Dict[str, Tuple[str, bool]] = None,
            title: str = None,
            description: str = None,
            color: int = None,
            footer: str = None,
            footerIcon: str = None,
            author: str = None,
            authorIcon: str = None,
            imageUrl: str = None,
            thumbnailUrl: str = None,
            timestamp: Optional[bool] = True
        ) -> None:
        super().__init__(
            title=title,
            description=description,
            color=color,
            timestamp=discord.utils.utcnow() if timestamp else None
        )
        if footer:
            self.set_footer(text=footer, icon_url=footerIcon or BRAND["icon"])
        if author:
            self.set_author(name=author, icon_url=authorIcon)
        if imageUrl:
            self.set_image(url=imageUrl)
        if thumbnailUrl:
            self.set_thumbnail(url=thumbnailUrl)
        if fields:
            for name, (value, inline) in fields.items():
                self.add_field(name=name, value=value, inline=inline)
