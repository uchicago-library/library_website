import re
import urllib
from xml.etree import ElementTree

from django.core.paginator import Paginator
from django.http import HttpResponsePermanentRedirect
from django.utils.http import urlencode
from wagtail.contrib.routable_page.models import RoutablePageMixin, path
from wagtail.models import Page
from wagtailcache.cache import WagtailCacheMixin

from base.models import PublicBasePage
from library_website.settings import (
    E_FINDING_AIDS,
    MARKLOGIC_FINDINGAIDS_DB,
    MARKLOGIC_HOST,
)

# The views after the title browse, each its own path, as the collex
# browse's (review round 9). Path segment: the view's name in the template.
VIEW_PATHS = {"topics": "topics", "online": "digitized"}


class FindingAidsPage(WagtailCacheMixin, RoutablePageMixin, PublicBasePage):

    # turn off Wagtail caching on this page
    cache_control = "no-cache"

    content_panels = Page.content_panels + PublicBasePage.content_panels

    subpage_types = []

    @path("")
    def title_view(self, request):
        """
        The title browse, and the search. An old ?view= link moves to its
        view's path, keeping its other parameters.
        """
        old_view = request.GET.get("view")
        if old_view:
            params = request.GET.copy()
            del params["view"]
            segment = {v: k for k, v in VIEW_PATHS.items()}.get(old_view)
            url = request.path + (segment + "/" if segment else "")
            query = urlencode(list(params.lists()), doseq=True)
            return HttpResponsePermanentRedirect(url + ("?" + query if query else ""))
        return self.render(request, view="title")

    @path("topics/")
    def topics_view(self, request):
        return self.render(request, view="topics")

    @path("online/")
    def online_view(self, request):
        return self.render(request, view="digitized")

    def get_context(self, request, view="title", *args, **kwargs):
        def marklogic_url(route):
            return "https://%s.%s%s" % (
                MARKLOGIC_FINDINGAIDS_DB,
                MARKLOGIC_HOST,
                route,
            )

        def get_marklogic_xml(route):
            try:
                r = urllib.request.urlopen(marklogic_url(route))
                xml_string = r.read().decode("utf-8")
                return xml_string
            except urllib.error.URLError:
                return ""

        def get_browses():
            browses = []

            route = (
                "/admin/gimme.xqy" "?collection=institution%2FUniversity%20of%20Chicago"
            )

            xml_string = get_marklogic_xml(route)

            try:
                e = ElementTree.fromstring(xml_string)
                for div in e.find("body").findall("div"):
                    span = div.findall("span")
                    if span[0].text and span[1].text:
                        browses.append([span[0].text, span[1].text])
                    else:
                        pass
            except ElementTree.ParseError:
                pass

            return browses

        def get_browse_list(browses, browse):
            return sorted(
                list(filter(lambda b: b[1][0] == browse, browses)), key=lambda b: b[1]
            )

        # e.g. "A", "B", "C"...
        def get_browse_links(browses):
            return sorted(list(set(map(lambda b: b[1][0], browses))))

        def get_digitized_content():

            digitized = []

            route = "/admin/gimmeDigitalEADIDs.xqy"

            xml_string = get_marklogic_xml(route)

            try:
                e = ElementTree.fromstring(xml_string)
                for div in e.find("body").findall("div"):
                    span = div.findall("span")
                    digitized.append(
                        [
                            span[0].find("eadid").text.strip(),
                            span[1].text,
                            span[2].find("abstract").text.strip(),
                        ]
                    )
            except ElementTree.ParseError:
                pass

            return digitized

        def get_search_results(searchq):
            searchresults = []

            # If the search query came in starting and ending with
            # double quotes, remove them and process the search as an
            # exact phrase query.
            exactphrase = False
            r = re.match(r'/^"(.*)"$/', searchq)
            if r:
                searchq = r.group(1)
                exactphrase = True

            if exactphrase:
                route = "/request.xqy?" + urllib.parse.urlencode(
                    {
                        "action": "search",
                        "collection": "project/SCRC",
                        "q": '"' + searchq + '"',
                    }
                )
            else:
                route = "/request.xqy?" + urllib.parse.urlencode(
                    {"action": "search", "collection": "project/SCRC", "q": searchq}
                )

            xml_string = get_marklogic_xml(route)

            try:
                e = ElementTree.fromstring(xml_string)
                for div in e.find("div[@class='search-results']").findall(
                    "div[@class='search-result']"
                ):
                    searchresults.append(
                        {
                            "eadid": div.find("div[@class='eadid']").text.strip(),
                            "title": div.find("div[@class='project']").text,
                            "abstract": div.find("div[@class='abstract']").text,
                        }
                    )
            except (AttributeError, ElementTree.ParseError):
                pass

            return searchresults

        def get_topics():
            topics = {}

            route = "/ead/topics.xqy"

            xml_string = "<body>" + get_marklogic_xml(route) + "</body>"

            try:
                e = ElementTree.fromstring(xml_string)
                for div in e.findall("div"):
                    subject = div.find("subject").text

                    if subject is None:
                        continue

                    if subject not in topics:
                        topics[subject] = []

                    topic_data = {}
                    for f in ["eadid", "title"]:
                        try:
                            topic_data[f] = div.find(f).text.strip()
                        except AttributeError:
                            topic_data[f] = ""

                    try:
                        topic_data["abstract"] = (
                            div.find("abstract").find("abstract").text
                        )
                    except AttributeError:
                        topic_data["abstract"] = ""

                    topics[subject].append(
                        [
                            topic_data["eadid"],
                            topic_data["title"],
                            topic_data["abstract"],
                        ]
                    )
            except ElementTree.ParseError:
                pass

            return topics

        def get_topic_list(topics):
            topic_list = []
            for t in topics.keys():
                topic_list.append([t, len(topics[t])])
            return sorted(topic_list, key=lambda t: t[0])

        context = super(FindingAidsPage, self).get_context(request)

        browse = request.GET.get("browse", "all")
        digitized = request.GET.get("digitized", None)
        searchq = request.GET.get("searchq", None)
        topic = request.GET.get("topic", None)
        topics = request.GET.get("topics", None)
        if topics and not topics == "all":
            topics = None

        # search
        searchresults = []
        searchresultcount = 0
        if searchq:
            searchresults = get_search_results(searchq)
            searchresultcount = len(searchresults)

        all_browses = get_browses()

        paginator = Paginator(all_browses, 100)
        page_number = request.GET.get("page")
        page_obj = paginator.get_page(page_number)
        num_pages = paginator.num_pages

        if browse != "all":
            browses = get_browse_list(all_browses, browse)
            browselinks = get_browse_links(all_browses)
        else:
            browses = None
            browselinks = get_browse_links(all_browses)

        all_topics = get_topics()

        digitizedlist = []
        topiclist = []
        thistopiclist = []

        if view == "digitized":
            digitizedlist = get_digitized_content()
        elif view == "topics":
            topiclist = get_topic_list(all_topics)
            if topic:
                try:
                    thistopiclist = list(sorted(all_topics[topic], key=lambda t: t[1]))
                except KeyError:
                    thistopiclist = []

        context["page_obj"] = page_obj
        context["num_pages"] = num_pages
        context["browse"] = browse
        context["browselinks"] = browselinks
        context["browses"] = browses
        context["digitized"] = digitized
        context["digitizedlist"] = digitizedlist
        context["searchq"] = searchq
        context["searchresultcount"] = searchresultcount
        context["searchresults"] = searchresults
        context["topiclist"] = topiclist
        context["thistopiclist"] = thistopiclist
        context["topics"] = topics
        context["topic"] = topic
        context["view"] = view
        context["e_url"] = E_FINDING_AIDS
        context["wide_layout"] = True
        context["page_url"] = self.url

        return context
