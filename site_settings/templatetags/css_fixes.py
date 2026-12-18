"""The admin's CSS fixes, added to a page's <head> (site_settings.CSSFix)."""

from django import template
from django.utils.safestring import mark_safe

from site_settings.models import CSSFix

register = template.Library()


@register.simple_tag(takes_context=True)
def css_fixes(context):
    """
    A <style> element per enabled CSS fix that applies to this page, in name
    order. The fixes hold no "<" (CSSFix.clean); one is dropped if it does,
    so stored text can never close the element. Only superusers can write
    them (site_settings/wagtail_hooks.py).
    """
    request = context.get("request")
    page = context.get("page") or context.get("self")
    if page is not None and not hasattr(page, "path"):
        page = None
    path = getattr(request, "path", "")
    fixes = [
        fix
        for fix in CSSFix.objects.filter(enabled=True).select_related("page")
        if "<" not in fix.css and fix.applies_to(page, path)
    ]
    # Not escaped: CSS needs its ">" (child selectors), and with no "<" the
    # text can't end the <style> element.
    return mark_safe(
        "\n".join(f'<style data-css-fix="{f.pk}">{f.css}</style>' for f in fixes)
    )
