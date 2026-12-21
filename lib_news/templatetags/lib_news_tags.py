import zlib

from django import template

register = template.Library()


@register.inclusion_tag("lib_news/author.html")
def get_author(author, text, maintainer):
    return {"author": author, "text": text, "maintainer": maintainer}


# Theme colours for category badges, drawn as tints: bg-*-subtle with
# text-*-emphasis and border-*-subtle (review round 22; Components › Badges).
# Maroon is left out (it is for calls to action) and so is red (it reads as
# an error). NewsFeed.js keeps the same list, in the same order.
BADGE_COLORS = ("info", "success", "warning", "secondary")


@register.filter
def badge_color(category):
    """
    Pick a badge colour for a news category. The colour carries no meaning;
    it only adds variety. It comes from the name, so a category has the same
    colour on every card and every page.
    """
    return BADGE_COLORS[zlib.crc32(str(category).encode()) % len(BADGE_COLORS)]
