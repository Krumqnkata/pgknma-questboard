"""
Цветовете на гилдиите.

Всяка гилдия има свой цвят, който администраторът избира. От него тук се смятат
четирите оттенъка, които сайтът ползва: текст и светъл фон за светлия вид, текст
и тъмен фон за тъмния. Сайтът оцветява всяка гилдия поотделно (класът guild-<номер>),
затова две гилдии с една и съща икона пак са в различни цветове.
"""
import colorsys
import re

HEX = re.compile(r"^#[0-9a-fA-F]{6}$")

# Първоначалният цвят за всяка икона (Guild.Icon). Връща се с „Върни цвета по подразбиране“.
DEFAULT_COLORS = {
    "shield": "#1f5fd6",
    "brush": "#b3246f",
    "wrench": "#9a4f00",
    "bolt": "#c23a2c",
    "users": "#5a3fd0",
    "leaf": "#2e7d32",
    "book": "#6d4c41",
    "music": "#8e24aa",
    "flask": "#00796b",
    "globe": "#01579b",
    "camera": "#455a64",
    "puzzle": "#7a6a00",
    "heart": "#c2185b",
}

# За първите пет гилдии tokens.css има цветове, подбрани на ръка (--helpers, --helpers-bg...).
# Докато гилдията е с първоначалния цвят на иконата си, сайтът ползва тях.
TUNED = {"shield": "helpers", "brush": "artists", "wrench": "techies", "bolt": "athletes", "users": "organizers"}

MIN_CONTRAST = 4.5  # най-малкото за четим текст по WCAG


def _rgb(color):
    return tuple(int(color[i:i + 2], 16) / 255 for i in (1, 3, 5))


def _hex(rgb):
    return "#" + "".join(f"{round(channel * 255):02x}" for channel in rgb)


def _with_lightness(color, lightness, max_saturation=1.0):
    """Същият тон с друга светлина (0–1), напр. 0.94 за пастелен фон."""
    hue, _, saturation = colorsys.rgb_to_hls(*_rgb(color))
    return _hex(colorsys.hls_to_rgb(hue, lightness, min(saturation, max_saturation)))


def shades(color):
    """Четирите оттенъка на гилдията – същите имена като в tokens.css."""
    color = color.lower()
    return {
        "light": {"ink": color, "bg": _with_lightness(color, 0.94)},
        "dark": {"ink": _with_lightness(color, 0.72), "bg": _with_lightness(color, 0.17, max_saturation=0.45)},
    }


def _luminance(color):
    def linear(channel):
        return channel / 12.92 if channel <= 0.03928 else ((channel + 0.055) / 1.055) ** 2.4

    red, green, blue = (linear(channel) for channel in _rgb(color))
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def contrast(first, second):
    """Контрастът между два цвята по WCAG: от 1 (еднакви) до 21 (черно и бяло)."""
    lighter, darker = sorted((_luminance(first), _luminance(second)), reverse=True)
    return (lighter + 0.05) / (darker + 0.05)


def color_problem(color):
    """Защо цветът не става за текст, или None, ако става."""
    if not HEX.match(color or ""):
        return "Цветът се пише като #rrggbb, напр. #1f5fd6."
    light = shades(color)["light"]
    if contrast(light["ink"], light["bg"]) < MIN_CONTRAST:
        return "Цветът е твърде светъл: текстът с него няма да се чете на светлия фон. Изберете по-тъмен оттенък."
    return None


def guild_style(guild):
    """С какви цветове сайтът рисува гилдията: подбраните на ръка или сметнатите от цвета ѝ."""
    color = (guild.color or "").lower()
    tuned = TUNED.get(guild.icon)
    if tuned and color == DEFAULT_COLORS[guild.icon]:
        return {"id": guild.pk, "tuned": tuned}
    if not HEX.match(color):
        color = DEFAULT_COLORS.get(guild.icon, DEFAULT_COLORS["shield"])
    return {"id": guild.pk, **shades(color)}
