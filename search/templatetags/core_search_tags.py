import html
import re

from django import template
from django.template.defaultfilters import stringfilter

from lib_news.models import LibNewsIndexPage

register = template.Library()


@register.simple_tag(name="pagetype", takes_context=True)
def pagetype(context, page):
    """
    Returns the top-level section/category for display in search results.
    For LibGuides content, returns 'Research Guide' or 'Database'.
    For Wagtail pages, uses page hierarchy to determine the category,
    with special handling for news pages.
    """
    try:
        label = None

        # Check if this is LibGuides content (has searchable_content attribute)
        if hasattr(page, "searchable_content"):
            if page.searchable_content == "guides":
                label = "Research Guide"
            elif page.searchable_content == "assets":
                label = "Database"
        else:
            # Wagtail page logic
            # Special case: LibNewsIndexPage and its descendants should always show "News"
            try:
                lib_news_index = LibNewsIndexPage.objects.first()
                if lib_news_index and (
                    page.id == lib_news_index.id
                    or page.is_descendant_of(lib_news_index)
                ):
                    label = "News"
            except:  # noqa: E722
                pass

            # Get ancestors excluding root (id=1) and Home page (depth <= 2)
            if not label:
                ancestors = page.get_ancestors(inclusive=False).filter(depth__gt=2)
                if ancestors.exists():
                    # Get the first child of Home (the top-level section)
                    top_level = ancestors.first()
                    label = top_level.title

        # Plain text, which the template escapes and styles (review round 10).
        return label or ""
    except:  # noqa: E722
        return ""


@register.simple_tag(name="pagepath")
def pagepath(page):
    return " > ".join(
        list(page.get_ancestors(True).exclude(id=1).values_list("title", flat=True))
    )


def plain_text(value):
    """Markup stripped, entities decoded, spaces collapsed."""
    value = re.sub(r"<br/>", " ", value)
    value = re.sub(r"</li>", " ", value)
    value = re.sub(r"</p>", " ", value)
    value = re.sub(r"<[^>]*>", "", value)
    # Decode entities left by the stripped markup (&#x27;, &amp;): the
    # template escapes the text again, so they would show as typed.
    value = html.unescape(value)
    return re.sub(r"\s+", " ", value).strip()


def words_from(words, start, count=50):
    """count words from start, with an ellipsis where text was cut."""
    start = max(0, min(start, len(words) - count))
    value = " ".join(words[start : start + count])
    if start > 0:
        value = "…" + value
    if start + count < len(words):
        value += "..."
    return value


@register.filter
@stringfilter
def snippet(value):
    return words_from(plain_text(value).split(" "), 0)


# Where a page result's excerpt can come from, in order of preference
# (review round 17): the short abstract and intro editors write for listings,
# then the meta description, which few pages have and some have badly, then
# the page's text.
EXCERPT_FIELDS = [
    "short_abstract",
    "intro",
    "search_description",
    "full_description",
    "body",
]


@register.simple_tag
def result_excerpt(page, query):
    """
    A page result's excerpt: the passage round the first search word in the
    first of EXCERPT_FIELDS that has one, else the start of the first field
    with text. Plain text; the template escapes it.
    """
    specific = page.specific
    terms = [t.lower() for t in re.findall(r"\w+", query or "") if len(t) > 2]
    texts = []
    for name in EXCERPT_FIELDS:
        value = getattr(specific, name, None)
        text = plain_text(str(value)) if value else ""
        if text:
            texts.append(text)
    for text in texts:
        words = text.split(" ")
        for i, word in enumerate(words):
            if any(term in word.lower() for term in terms):
                # Start a few words before the match, for context.
                return words_from(words, i - 10)
    return words_from(texts[0].split(" "), 0) if texts else ""
