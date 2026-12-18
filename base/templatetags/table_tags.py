"""
The table block's cell filter: cells are typed as HTML (the table's "html"
renderer), so they're cleaned to the inline formatting and links the help
text offers before they're shown (review round 10).
"""

import bleach
from django import template
from django.utils.safestring import mark_safe

register = template.Library()

# What a cell may hold: inline formatting, links, line breaks and lists.
CELL_TAGS = [
    "a",
    "abbr",
    "b",
    "br",
    "code",
    "em",
    "i",
    "li",
    "ol",
    "p",
    "small",
    "strong",
    "sub",
    "sup",
    "ul",
]
CELL_ATTRIBUTES = {"a": ["href", "title"], "abbr": ["title"]}
CELL_PROTOCOLS = ["http", "https", "mailto", "tel"]


@register.filter
def table_cell(value):
    """
    A table cell's HTML with anything else removed: other tags are dropped
    (their text kept, escaped), and so are attributes beyond a link's href
    and title, and links to anything but web, email and phone addresses.
    """
    return mark_safe(
        bleach.clean(
            str(value),
            tags=CELL_TAGS,
            attributes=CELL_ATTRIBUTES,
            protocols=CELL_PROTOCOLS,
            strip=True,
        )
    )
