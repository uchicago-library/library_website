from django.conf import settings


def favicon(request):
    """
    The favicon's address: the maroon one by default, the black one in
    development (FAVICON_URL in the dev settings), so local tabs stand apart.
    """
    return {"favicon_url": settings.FAVICON_URL}
