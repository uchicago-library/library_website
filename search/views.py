from django.core.paginator import EmptyPage, PageNotAnInteger, Paginator
from django.shortcuts import redirect, render
from wagtail.contrib.search_promotions.models import Query, SearchPromotion
from wagtail.models import Page, Site

from base.wagtail_hooks import (
    get_required_groups,
    has_permission,
    redirect_users_without_permissions,
)
from group.models import GroupMeetingMinutesPage, GroupPage, GroupReportsPage
from intranetunits.models import IntranetUnitsPage, IntranetUnitsReportsPage
from library_website.settings import EBOOKS_SEARCH
from news.models import NewsPage
from staff.models import StaffPage
from units.models import UnitIndexPage, UnitPage

# Loop search's filter (review round 11): the kinds of result and their page
# types. "pages" is everything the others don't cover.
LOOP_KINDS = {
    "news": [NewsPage],
    "people": [StaffPage],
    "groups": [GroupPage, IntranetUnitsPage, UnitPage],
    "minutes": [GroupMeetingMinutesPage, GroupReportsPage, IntranetUnitsReportsPage],
}
LOOP_KINDS["pages"] = []
LOOP_SORTS = ["newest"]


def ebooks_search(request):
    """
    View for processing a form submission and forwarding
    a request to an ebooks search in the catalog.
    """
    if request.method == "GET":
        query = request.GET.get("q")
        if not query:
            query = "*"
        return redirect(EBOOKS_SEARCH + query)


def loop_search(request):
    """
    Loop search results.
    """
    loop_homepage = Site.objects.get(site_name="Loop").root_page
    if not has_permission(request.user, get_required_groups(loop_homepage)):
        return redirect_users_without_permissions(loop_homepage, request, None, None)

    search_query = request.GET.get("query", None)
    page = request.GET.get("page", 1)
    kind = request.GET.get("kind", "")
    kind = kind if kind in LOOP_KINDS else ""
    sort = request.GET.get("sort", "")
    sort = sort if sort in LOOP_SORTS else ""

    # Search
    search_results_count = 0

    if search_query:
        unit_index_page = UnitIndexPage.objects.first()
        pages = (
            Page.objects.live()
            .descendant_of(loop_homepage, True)
            .not_descendant_of(unit_index_page, True)
        )
        if kind == "pages":
            pages = pages.not_type(*[t for ts in LOOP_KINDS.values() for t in ts])
        elif kind:
            pages = pages.type(*LOOP_KINDS[kind])
        if sort == "newest":
            search_results = pages.order_by("-last_published_at").search(
                search_query, order_by_relevance=False
            )
        else:
            search_results = pages.search(search_query)
        search_results_count = search_results.count()
        query = Query.get(search_query)

        # Record hit
        query.add_hit()

        # Get search picks
        search_picks = query.editors_picks.all()
    else:
        search_results = Page.objects.none()
        search_picks = SearchPromotion.objects.none()

    # Pagination
    paginator = Paginator(search_results, 10)
    try:
        search_results = paginator.page(page)
    except PageNotAnInteger:
        search_results = paginator.page(1)
    except EmptyPage:
        search_results = paginator.page(paginator.num_pages)

    return render(
        request,
        "search/loop_search.html",
        {
            "search_query": search_query,
            "search_results": search_results,
            "search_results_count": search_results_count,
            "search_picks": search_picks,
            "kind": kind,
            "sort": sort,
        },
    )
