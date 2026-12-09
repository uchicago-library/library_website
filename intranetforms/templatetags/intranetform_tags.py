from django import template

register = template.Library()


def described_by(field):
    """The ids of a field's help text and errors, for aria-describedby."""
    ids = []
    if field.help_text:
        ids.append(f"{field.auto_id}_helptext")
    if field.errors:
        ids.append(f"{field.auto_id}_errors")
    return " ".join(ids)


@register.simple_tag
def field_widget(field):
    """
    A form field's widget, described by its help text and its errors.
    Django adds aria-describedby for the help text only.
    """
    ids = described_by(field)
    return field.as_widget(attrs={"aria-describedby": ids} if ids else None)


@register.filter
def field_described_by(field):
    """The aria-describedby value for a field's fieldset."""
    return described_by(field)
