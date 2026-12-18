import datetime
from itertools import chain

from django.core.paginator import EmptyPage, PageNotAnInteger, Paginator
from django.shortcuts import render
from wagtail.contrib.search_promotions.models import Query, SearchPromotion
from wagtail.models import Page, Site
from wagtail.search.backends import get_search_backend

from ask_a_librarian.utils import (
    get_chat_status,
    get_chat_status_css,
    get_unit_chat_link,
)
from base.utils import get_hours_and_location
from lib_collections.models import CollectionPage, ExhibitPage
from lib_news.models import LibNewsIndexPage
from library_website.settings import PUBLIC_HOMEPAGE, RESTRICTED
from public.models import StandardPage
from searchable_content.models import (
    LibGuidesAssetsSearchableContent,
    LibGuidesSearchableContent,
)
from units.models import UnitIndexPage

# The filter's choices (review round 10): what kind of result to show.
# Collections and exhibits since review round 17. The kinds don't overlap,
# so their counts add up to all results.
KINDS = ["pages", "news", "collections", "guides", "databases"]
SORTS = ["newest", "title"]
COLLECTION_TYPES = (CollectionPage, ExhibitPage)


def result_date(result):
    """A result's date for the newest-first sort: published, else harvested."""
    return (
        getattr(result, "last_published_at", None)
        or getattr(result, "datestamp", None)
        or datetime.datetime.min.replace(tzinfo=datetime.timezone.utc)
    )


def pages_to_exclude():
    """
    Get pages to exclude from search.

    Returns:
        QuerySet
    """
    return StandardPage.objects.live().filter(exclude_from_site_search=True)


def main_search_query(search_query):
    """
    Filter the main search results and exclude pages
    we wish to hide.

    Args:
        search_results: QuerySet

    Returns:
        QuerySet
    """
    return search_query.exclude(id__in=[p.id for p in pages_to_exclude()])


def results(request):
    search_query = request.GET.get("query", None)
    page = request.GET.get("page", 1)
    kind = request.GET.get("kind", "")
    kind = kind if kind in KINDS else ""
    sort = request.GET.get("sort", "")
    sort = sort if sort in SORTS else ""

    # Search
    if search_query:
        unit_index_page = UnitIndexPage.objects.first()

        # Set variables that might not always be present (but will be on the public site)
        try:
            homepage = Site.objects.get(site_name="Public").root_page
        except Site.DoesNotExist:
            homepage = False

        try:
            restricted = StandardPage.objects.live().get(id=RESTRICTED)
        except StandardPage.DoesNotExist:
            restricted = False

        # Base search query
        search_results1 = Page.objects.live()

        # Only add filters if their basis exists
        if homepage:
            search_results1 = search_results1.descendant_of(homepage)

        if unit_index_page:
            search_results1 = search_results1.not_descendant_of(unit_index_page, True)

        if restricted:
            search_results1 = search_results1.not_descendant_of(restricted, True)

        # News is the Library News section; collections and exhibits are
        # those two page types; library pages are the rest.
        news_index = LibNewsIndexPage.objects.first()

        def of_kind(pages, kind):
            if kind == "news":
                return (
                    pages.descendant_of(news_index, True)
                    if news_index
                    else pages.none()
                )
            if kind == "collections":
                return pages.type(*COLLECTION_TYPES)
            if kind == "pages":
                if news_index:
                    pages = pages.not_descendant_of(news_index, True)
                return pages.not_type(*COLLECTION_TYPES)
            return pages

        def page_search(pages):
            return main_search_query(pages).search(search_query, operator="and")

        all_pages = search_results1
        search_results1 = page_search(of_kind(all_pages, kind)).annotate_score("score")

        search_backend = get_search_backend()

        search_results2 = search_backend.search(
            search_query, LibGuidesSearchableContent.objects.all(), operator="and"
        ).annotate_score("score")

        r = 0
        while r < len(search_results2):
            search_results2[r].score = search_results2[r].score * 1.5
            search_results2[r].searchable_content = "guides"
            r += 1

        search_results3 = search_backend.search(
            search_query,
            LibGuidesAssetsSearchableContent.objects.all(),
            operator="and",
        ).annotate_score("score")
        r = 0
        while r < len(search_results3):
            search_results3[r].searchable_content = "assets"
            r += 1

        groups = {
            "": [search_results1, search_results2, search_results3],
            "pages": [search_results1],
            "news": [search_results1],
            "collections": [search_results1],
            "guides": [search_results2],
            "databases": [search_results3],
        }[kind]
        search_results = list(chain(*groups))

        # How many results each kind has, for the filter's choices.
        counts = {
            k: page_search(of_kind(all_pages, k)).count()
            for k in ("pages", "news", "collections")
        }
        counts["guides"] = len(search_results2)
        counts["databases"] = len(search_results3)
        counts["all"] = sum(counts.values())

        try:
            if sort == "newest":
                search_results.sort(key=result_date, reverse=True)
            elif sort == "title":
                search_results.sort(key=lambda r: str(r.title).casefold())
            else:
                search_results.sort(key=lambda r: r.score, reverse=True)
        except TypeError:
            pass

        query = Query.get(search_query)

        # Record hit
        query.add_hit()

        # Get search picks
        search_picks = query.editors_picks.all()
    else:
        search_results = Page.objects.none()
        search_picks = SearchPromotion.objects.none()
        counts = {}

    # Pagination
    paginator = Paginator(search_results, 10)
    try:
        search_results = paginator.page(page)
    except PageNotAnInteger:
        search_results = paginator.page(1)
    except EmptyPage:
        search_results = paginator.page(paginator.num_pages)

    breadcrumb_css = "col-md-12 breadcrumbs hidden-xs hidden-sm"
    content_css = "container body-container col-xs-12 col-lg-11 col-lg-offset-1"
    results_title = "Search Results"

    # Page context variables for templates
    try:
        home_page = StandardPage.objects.live().get(id=PUBLIC_HOMEPAGE)
        location_and_hours = get_hours_and_location(home_page)
        location = str(location_and_hours["page_location"])
        unit = location_and_hours["page_unit"]

        return render(
            request,
            "results/results.html",
            {
                "breadcrumb_div_css": breadcrumb_css,
                "content_div_css": content_css,
                "search_query": search_query,
                "search_results": search_results,
                "search_picks": search_picks,
                "page_unit": str(unit),
                "page_location": location,
                "address": location_and_hours["address"],
                "chat_url": get_unit_chat_link(unit, request),
                "chat_status": get_chat_status("uofc-ask"),
                "chat_status_css": get_chat_status_css("uofc-ask"),
                "hours_page_url": home_page.get_hours_page(request),
                "self": {"title": results_title},
                "kind": kind,
                "sort": sort,
                "counts": counts,
            },
        )

    except (StandardPage.DoesNotExist, Site.DoesNotExist):
        return render(
            request,
            "results/results.html",
            {
                "breadcrumb_div_css": breadcrumb_css,
                "content_div_css": content_css,
                "search_query": search_query,
                "search_results": search_results,
                "search_picks": search_picks,
                "self": {"title": results_title},
                "kind": kind,
                "sort": sort,
                "counts": counts,
            },
        )
