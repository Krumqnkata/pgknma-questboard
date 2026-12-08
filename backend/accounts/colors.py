"""
Цветовете на гилдиите.

Администраторът избира един цвят за гилдия. От него тук се смятат четирите
оттенъка, които сайтът ползва: текст и светъл фон за светлия вид, текст и тъмен
фон за тъмния. Цветовете по подразбиране са нарисувани на ръка в
frontend/src/styles/tokens.css, затова към сайта се пращат само променените.
"""
import colorsys
import re

HEX = re.compile(r"^#[0-9a-fA-F]{6}$")

# Същите като --helpers, --artists... в tokens.css
DEFAULT_COLORS = {
    "helpers": "#1f5fd6",
    "artists": "#b3246f",
    "techies": "#9a4f00",
    "athletes": "#c23a2c",
    "organizers": "#5a3fd0",
}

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


def custom_colors(guilds):
    """Оттенъците само на гилдиите, чийто цвят е сменен от администратора."""
    return {guild.code: shades(guild.color) for guild in guilds
            if HEX.match(guild.color or "") and guild.color.lower() != DEFAULT_COLORS.get(guild.code)}
