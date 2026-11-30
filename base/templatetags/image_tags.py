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
