from django.core.paginator import Paginator
from django.template.loader import render_to_string
from django.test import TestCase


class TestFindingAidsTemplate(TestCase):
    """findingaids/finding_aids_page.html on the design system's base."""

    def render(self, **context):
        return render_to_string(
            "findingaids/finding_aids_page.html",
            {
                "self": {"title": "Finding Aids"},
                "e_url": "https://e.example/?eadid=",
                "page_url": "/fa/",
                **context,
            },
        )

    def test_title_browse_pages_with_the_partial(self):
        page_obj = Paginator(
            [(f"ead{n}", f"Papers {n}") for n in range(250)], 100
        ).get_page(2)
        html = self.render(
            view="title", browse="all", page_obj=page_obj, browselinks=["A", "B"]
        )
        self.assertIn("design_system/css/main.css", html)
        self.assertIn(
            'href="?page=1" data-ga-label="Previous"',
            html,
        )
        self.assertIn('href="/fa/?browse=A"', html)
        self.assertNotIn('target="_blank"', html)

    def test_search_results_and_no_match(self):
        html = self.render(
            searchq="maps",
            searchresults=[{"eadid": "ead1", "title": "Map Papers", "abstract": ""}],
            searchresultcount=1,
        )
        self.assertIn("1 finding aid match “maps”", html)
        html = self.render(searchq="zzz", searchresults=[])
        self.assertIn("No finding aids match", html)

    def test_marklogic_down(self):
        self.assertIn("can't be shown right now", self.render(view="digitized"))

    def test_unknown_topic_says_so_above_the_topic_list(self):
        html = self.render(view="topics", topic="Nope", topiclist=[("Maps", 3)])
        self.assertIn("There’s no topic called “Nope”", html)
        self.assertIn('href="/fa/topics/?topic=Maps"', html)
        self.assertNotIn("can't be shown right now", html)


class TestFindingAidsPaths(TestCase):
    """Each view is a path; an old ?view= link redirects there."""

    def setUp(self):
        from findingaids.models import FindingAidsPage

        # Routing needs no saved page.
        self.page = FindingAidsPage(title="Finding Aids")

    def route(self, path):
        return self.page.resolve_subpage(path)

    def test_views_are_paths(self):
        self.assertEqual(self.route("/")[0].__name__, "title_view")
        self.assertEqual(self.route("/topics/")[0].__name__, "topics_view")
        self.assertEqual(self.route("/online/")[0].__name__, "online_view")

    def test_old_view_links_redirect_keeping_parameters(self):
        from django.test import RequestFactory

        request = RequestFactory().get("/fa/", {"view": "topics", "topic": "Maps"})
        response = self.page.title_view(request)
        self.assertEqual(response.status_code, 301)
        self.assertEqual(response["Location"], "/fa/topics/?topic=Maps")
        request = RequestFactory().get("/fa/", {"view": "digitized"})
        self.assertEqual(self.page.title_view(request)["Location"], "/fa/online/")
