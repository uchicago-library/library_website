from django.conf import settings
from django.templatetags.static import static


def favicon_href(value):
    """A favicon setting as an address: a static file's path goes through
    static(); a URL or an absolute path is used as it is."""
    if not value:
        return ""
    if value.startswith(("http://", "https://", "/")):
        return value
    return static(value)


def favicon(request):
    """
    The favicons' addresses, from the FAVICON_URL, LOOP_FAVICON_URL and
    ADMIN_FAVICON_URL settings (review round 18): production's by default, a
    server's own when its local settings set them.
    """
    return {
        "favicon_url": favicon_href(settings.FAVICON_URL),
        "loop_favicon_url": favicon_href(settings.LOOP_FAVICON_URL),
        "admin_favicon_url": favicon_href(settings.ADMIN_FAVICON_URL),
    }
