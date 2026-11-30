import json
import re

from bs4 import BeautifulSoup
from django.http import HttpResponse, HttpResponseBadRequest, JsonResponse
from django.shortcuts import render
from wagtail.models import Site

from ask_a_librarian.utils import (
    get_chat_status,
    get_chat_status_and_css,
    get_chat_status_css,
    get_unit_chat_link,
)
from base.utils import (
    get_building_hours_and_lid,
    get_hours_and_location,
    get_json_hours_by_id,
)
from library_website.settings import PUBLIC_HOMEPAGE
from public.models import StandardPage
from units.utils import get_default_unit


def get_libcalid(request):
    """
    Helper method for parsing libcal id from a request.

    Args:
        request, object

    Returns:
        string representing a libcal id or None
    """
    try:
        return request.GET["libcalid"]
    except KeyError:
        pass
    return None


def json_hours(request):
    """
    View for rendering hours as json.
    """
    current_site = Site.find_for_request(request)
    libcalid = get_libcalid(request)
    if request.method == "GET":
        if request.GET.get("fallback"):
            return JsonResponse(
                {
                    "llid": get_default_unit().location.libcal_library_id,
                }
            )
        elif libcalid != "undefined":
            all_building_hours = json.dumps(get_building_hours_and_lid(current_site))
            return JsonResponse(
                {
                    "all_building_hours": all_building_hours,
                    "current_hours": get_json_hours_by_id(
                        int(libcalid), all_building_hours
                    ),
                    "llid": libcalid,
                    "llid_fallback": get_default_unit().location.libcal_library_id,
                }
            )
        return JsonResponse({})


def chat_status(request):
    """
    View for retreiving the chat status for
    Ask a Librarian pages. Returns json.
    """
    if request.method == "GET":
        ask_name = request.GET["name"]
        status = get_chat_status_and_css(ask_name)
        return JsonResponse(
            {
                "chat_status": status[0],
                "chat_css": status[1],
            }
        )


# The site chrome served to other sites (#1130). Contract: the design
# system's Site Chrome page (design_system/content/implementation/
# site-chrome.md). Version 1, the default, is frozen: the Bootstrap 3 chrome
# that existing consumers load. Version 2 (?v=2) is the design system's.

CALLBACK_RE = re.compile(r"^[A-Za-z_$][\w$.]*$")

# Origins allowed to fetch the chrome with CORS: the Library's sites.
CORS_ORIGIN_RE = re.compile(r"^https://([a-z0-9-]+\.)*lib\.uchicago\.edu$")

EXTERNAL_INCLUDES = {
    "1": {
        "css": "base/includes/css.html",
        "js": "base/includes/js.html",
        "header": "base/includes/header.html",
        "footer": "base/includes/footer.html",
    },
    "2": {
        "css": "base/includes/bs5/external_css.html",
        "js": "base/includes/bs5/external_js.html",
        "header": "base/includes/bs5/header.html",
        "footer": "base/includes/bs5/footer.html",
    },
}


def valid_callback(callback):
    """
    Whether a JSONP callback is a plain function name (dots allowed), so a
    request can't make this domain serve script of its choosing.
    """
    return bool(callback and CALLBACK_RE.match(callback))


def chrome_response(request, html, callback):
    """
    The chrome as JSONP when there's a callback, or as HTML, which Library
    sites may fetch with CORS. A callback that isn't a plain function name
    gets a 400.
    """
    if callback is not None:
        if not valid_callback(callback):
            return HttpResponseBadRequest(
                "callback must be a function name.", content_type="text/plain"
            )
        return HttpResponse(
            "{}({});".format(callback, json.dumps(html)),
            "application/javascript",
        )
    response = HttpResponse(html)
    origin = request.headers.get("Origin", "")
    if CORS_ORIGIN_RE.match(origin):
        response["Access-Control-Allow-Origin"] = origin
    response["Vary"] = "Origin"
    return response


def external_include(request):
    """
    CSS, headers and footers for external sites like guides.lib or sfx.lib,
    with links made absolute. ?include= picks css, js, header or footer;
    ?v=2 gives the design system's chrome (version 1, the default, is
    frozen); ?callback= gives JSONP. A missing or unknown include, version
    or callback is a 400.
    """
    callback = request.GET.get("callback", None)
    include = request.GET.get("include", None)
    version = request.GET.get("v", "1")
    templates = EXTERNAL_INCLUDES.get(version)
    if not templates or include not in templates:
        return HttpResponseBadRequest(
            "include must be css, js, header or footer; v must be 1 or 2.",
            content_type="text/plain",
        )
    if callback is not None and not valid_callback(callback):
        return HttpResponseBadRequest(
            "callback must be a function name.", content_type="text/plain"
        )

    # Variables to use in context
    home_page = StandardPage.objects.live().get(id=PUBLIC_HOMEPAGE)
    location_and_hours = get_hours_and_location(home_page)
    llid = home_page.get_granular_libcal_lid(home_page.unit)
    location = str(location_and_hours["page_location"])
    unit = location_and_hours["page_unit"]

    context = {
        "address": location_and_hours["address"],
        "chat_url": get_unit_chat_link(unit, request),
        "chat_status": get_chat_status("uofc-ask"),
        "chat_status_css": get_chat_status_css("uofc-ask"),
        "hours_page_url": home_page.get_hours_page(request),
        "libcalid": llid,
        "page_unit": str(location_and_hours["page_unit"]),
        "page_location": location,
        "site_url": request.scheme + "://" + request.get_host(),
    }
    if version == "2":
        # The header's "Ask a ... Librarian" uses the page's friendly name.
        context["self"] = home_page
    response = render(request, templates[include], context)

    def absolute_url(href):
        """
        Helper function to make links absolute.
        """
        protocol = "{}://".format(request.scheme)
        if href.startswith("http://") or href.startswith("https://"):
            protocol = ""
        domain = request.get_host()
        if not href.startswith("/"):
            domain = ""
        return "{}{}{}".format(protocol, domain, href)

    def absolute_url_v2(href):
        """
        Version 2: make paths absolute, and leave full URLs, anchors,
        mailto: and tel: links alone (version 1 turned "#" into "https://#").
        """
        if href.startswith("/") and not href.startswith("//"):
            return "{}://{}{}".format(request.scheme, request.get_host(), href)
        return href

    soup = BeautifulSoup(response.content, "html.parser")
    if version == "1":
        for a in soup.find_all("a"):
            a["href"] = absolute_url(a["href"])
        for img in soup.find_all("img"):
            img["src"] = absolute_url(img["src"])
        for link in soup.find_all("link"):
            link["href"] = absolute_url(link["href"])
        for sc in soup.find_all("script"):
            sc["src"] = absolute_url(sc["src"])
    else:
        for tag, attr in (("a", "href"), ("img", "src"), ("link", "href")):
            for el in soup.find_all(tag, attrs={attr: True}):
                el[attr] = absolute_url_v2(el[attr])
        for el in soup.find_all("script", src=True):
            el["src"] = absolute_url_v2(el["src"])
    html = str(soup)
    if callback is None:
        # As before for version 1: the rendered response, now with CORS.
        response.content = html
        origin = request.headers.get("Origin", "")
        if CORS_ORIGIN_RE.match(origin):
            response["Access-Control-Allow-Origin"] = origin
        response["Vary"] = "Origin"
        return response
    return chrome_response(request, html, callback)
