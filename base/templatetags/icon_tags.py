from django import template

register = template.Library()

# Font Awesome 4 names stored in icon fields that Font Awesome 6 renamed.
# Names ending in "-o" (outline) map to the regular style (#1119).
RENAMED = {
    "file-text": "file-lines",
    "external-link": "arrow-up-right-from-square",
    "exclamation-triangle": "triangle-exclamation",
    "info-circle": "circle-info",
    "question-circle": "circle-question",
    "map-marker": "location-dot",
    "university": "building-columns",
    "institution": "building-columns",
    "mortar-board": "graduation-cap",
    "picture": "image",
    "photo": "image",
    "files": "copy",
    "television": "tv",
    "video-camera": "video",
    "search": "magnifying-glass",
    "cog": "gear",
    "home": "house",
}


@register.filter
def fa_icon(name):
    """
    The Font Awesome 6 classes for an icon name stored by an editor, with or
    without the "fa-" prefix, in Font Awesome 4 or 6 form: "book",
    "fa-book" and "fa-file-text-o" become "fa-solid fa-book" and
    "fa-regular fa-file-lines".
    """
    name = (name or "").strip().split()[-1] if (name or "").strip() else ""
    if name.startswith("fa-"):
        name = name[3:]
    style = "fa-solid"
    if name.endswith("-o"):
        name, style = name[:-2], "fa-regular"
    name = RENAMED.get(name, name)
    return f"{style} fa-{name}" if name else ""
