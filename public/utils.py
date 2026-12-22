from urllib import parse

import requests
from wagtail.search import index

from library_website.settings import (
    ARTICLES_SEARCH_URL,
    IDRESOLVE_URL,
    PROXY_REDIRECTOR_URL,
)

# Boolean LocationPage fields shown as a space's "features": the field,
# its label, and its Font Awesome 6 icon classes (#1119).
FEATURES_LIST = [
    ("is_quiet_zone", "Quiet Zone", "fa-solid fa-bell-slash"),
    (
        "is_collaboration_zone",
        "Collaboration Zone / Group study",
        "fa-solid fa-people-group",
    ),
    ("is_phone_zone", "Cell Phone Zone", "fa-solid fa-mobile-screen"),
    ("is_meal_zone", "Meal Zone", "fa-solid fa-utensils"),
    ("is_open_space", "Open Space", "fa-solid fa-door-open"),
    ("is_snacks_allowed", "Snacks allowed", "fa-solid fa-mug-hot"),
    ("is_24_hours", "All Night Study", "fa-solid fa-clock"),
    ("has_printing", "Copy / Print / Scan", "fa-solid fa-print"),
    ("has_public_computer", "Public Computer(s)", "fa-solid fa-desktop"),
    ("has_dual_monitors", "Dual Monitor stations", "fa-solid fa-display"),
    ("has_book_scanner", "Overhead Book Scanner", "fa-solid fa-book-open"),
    ("has_screen", "Monitor/Projector", "fa-solid fa-tv"),
    ("has_single_tables", "Individual Tables", "fa-solid fa-chair"),
    ("has_large_tables", "Large Tables", "fa-solid fa-table"),
    ("has_carrels", "Carrels", "fa-solid fa-border-all"),
    ("has_standing_desk", "Standing Desks", "fa-solid fa-person"),
    ("has_soft_seating", "Comfy Seating", "fa-solid fa-couch"),
    ("has_board", "White Board", "fa-solid fa-chalkboard"),
    ("is_reservable", "Reservable", "fa-solid fa-calendar-plus"),
    ("is_no_food_allowed", "No Food", "fa-solid fa-ban"),
    ("has_lockers", "Lockers", "fa-solid fa-lock"),
    ("has_day_lockers", "Day Lockers", "fa-solid fa-lock-open"),
    ("has_all_gender_restrooms", "All-Gender Restrooms", "fa-solid fa-restroom"),
]


def get_features():
    """
    Boolean fields we use as "features" in the
    spaces browse and page display.

    Returns:
        List of tuples containing three strings: a field
        name, a display label and the Font Awesome classes
        of its icon.
    """
    return FEATURES_LIST


def has_feature(feature):
    """
    See if a given feature is in the features list

    Args:
        feature: string, field name to search for.

    Returns:
        Boolean
    """
    for item in get_features():
        if item[0] == feature:
            return True
    return False


# helper functions for /switchboard route


def mk_url(doi, bare_url):
    """
    Given DOI and URL for idresolve service, output query url for SFX
    callback is called 'redundant' because this code isn't using it

    Args:
        string URL for idresolve, DOI string

    Returns:
        full URL for the idresolve API
    """
    output = (
        f"{bare_url}"
        "?code=9344"
        "&function=idresolve"
        "&callback=redundant"
        f"&id={doi}"
    )
    return output


def doi_lookup_base_url(doi, base_url):
    """
    Query the DOI resolver service, return SFX URL if DOI is valid,
    otherwise return None

    Args:
        non-validated string DOI, url for the idresolve service

    Returns:
        JSON response from idresolve, in string form
    """
    url = mk_url(doi, base_url)
    try:
        response = requests.get(url)
    # if the idresolve service is down, doi_lookup should fail silently
    except OSError:
        return None
    if response.status_code % 400 < 100:
        return None
    elif response.status_code % 500 < 100:
        return None
    else:
        return response.text


def doi_lookup(doi):
    """
    Query the DOI resolver service, return SFX URL if DOI is valid,
    otherwise return None

    Args:
        non-validated, imperfect string DOI

    Returns:
        JSON response from idresolve, in string form
    """
    return doi_lookup_base_url(doi, IDRESOLVE_URL)


def get_clean_params(request):
    """
    Return parameters that have been passed to a POST request,
    omitting the CSRF token

    Args:
        a POST request

    Returns:
        POST parameters, in the form of a dictionary
    """
    params = request.POST
    clean_params = dict(filter(lambda x: x[0] != "csrfmiddlewaretoken", params.items()))
    return clean_params


def get_first_param(request):
    """
    Given a request, return the value of the first query string
    parameter, whatever the key happens to be called

    Args:
        a POST request

    Returns:
        string: the value of the first post parameter
    """
    params = get_clean_params(request)
    if params:
        first_key = list(params.keys())[0]
        first_value = params[first_key]
        return first_value
    else:
        return None


def switchboard_url(form_name, form_option=""):
    """
    Map the name of each search form to the base URL used for the
    relevant search

    Args:
        a string key indicating the type of form on the main page

    Returns:
        the URL to post to for the relevant search box
    """

    browse_options = ["browse_title", "browse_journal", "browse_lcc"]

    if form_name == "catalog" and form_option in browse_options:
        return "https://catalog.lib.uchicago.edu/vufind/Alphabrowse/Home"
    elif form_name == "catalog":
        return "https://catalog.lib.uchicago.edu/vufind/Search/Results"
    elif form_name == "journals":
        return "https://sfx.lib.uchicago.edu/sfx_local/journalsearch"
    elif form_name == "databases":
        return "https://www.lib.uchicago.edu/dbfinder"
    elif form_name == "website":
        return "/results/"
    elif form_name == "news":
        return "/about/news/search/"
    else:
        assert False


def articles_search_url(search_term):
    """
    Build the proxied EBSCO articles search URL for a search term.

    The proxy redirector needs the whole target URL (including its own query
    string) percent-encoded into a single "url" parameter, so build it here
    rather than appending the posted form fields to a base URL.

    Args:
        search_term: string, the user's query

    Returns:
        a redirect URL of the form
        https://proxy-redirector.lib.uchicago.edu/login?url=<encoded target>
    """
    target = f"{ARTICLES_SEARCH_URL}?{parse.urlencode({'q': search_term})}"
    return f"{PROXY_REDIRECTOR_URL}?{parse.urlencode({'url': target})}"


def mk_search_field(string):
    """
    Make a 'partial match' search field out of a string.

    Args:
        a string to go into the search index

    Returns:
        a search field
    """
    return index.AutocompleteField(string)
