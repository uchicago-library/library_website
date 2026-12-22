import zlib

from django import template

register = template.Library()


@register.inclusion_tag("lib_news/author.html")
def get_author(author, text, maintainer):
    return {"author": author, "text": text, "maintainer": maintainer}


# Brand colours for category badges, as tints: .badge-tint-* in the design
# system (components/_badge.scss; review round 22). Maroon and brick are
# left out there. NewsFeed.js keeps the same list, in the same order.
BADGE_COLORS = ("lake", "ivy", "violet", "terracotta", "goldenrod")


@register.filter
def badge_color(category):
    """
    Pick a badge colour for a news category. The colour carries no meaning;
    it only adds variety. It comes from the name, so a category has the same
    colour on every card and every page.
    """
    return BADGE_COLORS[zlib.crc32(str(category).encode()) % len(BADGE_COLORS)]
