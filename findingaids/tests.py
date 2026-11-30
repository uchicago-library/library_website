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
            'href="?view=title&amp;browse=all&amp;page=1" data-ga-label="Previous"',
            html,
        )
        self.assertIn('href="?view=title&amp;browse=A"', html)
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
        self.assertIn('href=".?topic=Maps&amp;view=topics"', html)
        self.assertNotIn("can't be shown right now", html)
