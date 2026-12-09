from django import template

register = template.Library()


@register.filter
def section_focus(image):
    """
    The --section-focus custom property for an image's focal point, such as
    "--section-focus: 30% 40%", for the section component's .section__image.
    """
    from base.models import focal_point

    return f"--section-focus: {focal_point(image)}"


@register.filter
def with_file(image):
    """
    The image if its file is in storage, otherwise None, so a listing can
    fall back to a placeholder rather than render Wagtail's zero-width
    "not-found" rendition: {% with photo=page.photo|with_file|default:default_image %}.
    A missing file happens on a dev copy of the database without its media.
    """
    if not image:
        return None
    try:
        return image if image.file.storage.exists(image.file.name) else None
    except (OSError, ValueError):
        return None
