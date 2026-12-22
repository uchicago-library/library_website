"""
Page themes (design system: Components › Page Themes): a web exhibit's or a
conference's display font and accent colour, as custom properties for the
style attribute of <body>.
"""

import re


def contrast_on_white(hex_color):
    """
    The WCAG contrast ratio of a #rrggbb colour against white, or 0 when it
    isn't one.
    """
    try:
        rgb = [int(hex_color.lstrip("#")[i : i + 2], 16) / 255 for i in (0, 2, 4)]
    except (AttributeError, ValueError):
        return 0
    linear = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    luminance = 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]
    return 1.05 / (luminance + 0.05)


def page_theme_style(font_family="", accent=""):
    """
    The custom properties of a page theme: the display font, the accent
    colour, and the accent as the heading colour only when it reaches 4.5:1
    on white. Empty when the page sets neither.
    """
    properties = []
    # Only the characters a font-family list needs: no ";" or "(" that
    # would let an editor add other declarations, or url() requests.
    font = re.sub(r"[^\w\s,'\"-]", "", font_family or "").strip()
    if font:
        properties.append(f"--theme-display-font: {font}")
    if accent and re.fullmatch(r"#[0-9a-fA-F]{6}", accent):
        properties.append(f"--theme-accent: {accent}")
        if contrast_on_white(accent) >= 4.5:
            properties.append(f"--theme-heading-color: {accent}")
    return "; ".join(properties)
