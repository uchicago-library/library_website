from django.test import SimpleTestCase, TestCase


class SnippetFilterTestCase(SimpleTestCase):
    def test_entities_are_decoded_before_the_template_escapes_again(self):
        from search.templatetags.core_search_tags import snippet

        self.assertEqual(
            snippet("<p>The D&#x27;Angelo Law Library</p>"), "The D'Angelo Law Library"
        )


class ResultExcerptTestCase(SimpleTestCase):
    """The excerpt shows the passage with the search words (review round 17)."""

    def page(self, **fields):
        specific = type("Specific", (), fields)()
        return type("Page", (), {"specific": specific})()

    def test_the_field_with_the_search_words_wins(self):
        from search.templatetags.core_search_tags import result_excerpt

        page = self.page(
            short_abstract="Prints and posters.",
            search_description="A bad meta description.",
            full_description="<p>Broadsides from St Petersburg.</p>",
        )
        self.assertEqual(
            result_excerpt(page, "broadsides"), "Broadsides from St Petersburg."
        )
        # Without a match, the abstract comes before the meta description.
        self.assertEqual(result_excerpt(page, "zzz"), "Prints and posters.")
        # The meta description comes last, after the page's text (round 18).
        page = self.page(search_description="Meta.", body="<p>Body text.</p>")
        self.assertEqual(result_excerpt(page, "zzz"), "Body text.")
        self.assertEqual(
            result_excerpt(self.page(search_description="Meta."), ""), "Meta."
        )

    def test_a_long_text_is_cut_round_the_match(self):
        from search.templatetags.core_search_tags import result_excerpt

        words = " ".join(f"w{n}" for n in range(200))
        excerpt = result_excerpt(self.page(body=words + " needle " + words), "needle")
        self.assertTrue(excerpt.startswith("…w190 "))
        self.assertIn("needle", excerpt)
        self.assertTrue(excerpt.endswith("..."))


class ResultsTemplateTestCase(TestCase):
    def test_pages_keep_the_query_and_empty_results_say_so(self):
        from django.core.paginator import Paginator
        from django.template.loader import render_to_string
        from django.test import RequestFactory

        request = RequestFactory().get("/results/")
        items = [
            type(
                "R",
                (),
                {"searchable_content": "guides", "url": "/g/", "title": f"G{n}"},
            )()
            for n in range(25)
        ]
        html = render_to_string(
            "results/results.html",
            {
                "search_query": "maps & atlases",
                "search_results": Paginator(items, 10).page(1),
            },
            request,
        )
        self.assertIn("design_system/css/main.css", html)
        self.assertIn(
            'href="/results/?query=maps%20%26%20atlases&amp;kind=&amp;sort=&amp;page=2"',
            html,
        )
        html = render_to_string(
            "results/results.html", {"search_query": "zzz"}, request
        )
        self.assertIn("No pages match", html)

    def test_editors_picks_come_first_with_their_descriptions(self):
        from django.template.loader import render_to_string
        from django.test import RequestFactory

        pick = type(
            "Pick",
            (),
            {
                "page": type("P", (), {"url": "/maps/", "__str__": lambda s: "Maps"})(),
                "description": "Our map collection",
            },
        )()
        html = render_to_string(
            "results/results.html",
            {"search_query": "maps", "search_picks": [pick]},
            RequestFactory().get("/results/"),
        )
        self.assertIn('data-ga-subcategory="Search Picks"', html)
        self.assertIn('<a href="/maps/" data-ga-position="1">Maps</a>', html)
        self.assertIn("Our map collection", html)


class ResultsFiltersTestCase(TestCase):
    """The filter bar and sort (review round 10)."""

    def render(self, **context):
        from django.core.paginator import Paginator
        from django.template.loader import render_to_string
        from django.test import RequestFactory

        items = [
            type(
                "R", (), {"searchable_content": "guides", "url": "/g/", "title": "G"}
            )()
            for n in range(25)
        ]
        return render_to_string(
            "results/results.html",
            {
                "search_query": "maps",
                "search_results": Paginator(items, 10).page(1),
                **context,
            },
            RequestFactory().get("/results/"),
        )

    def test_filters_keep_the_query_and_carry_into_the_pages(self):
        html = self.render(kind="guides", sort="newest")
        self.assertIn('<input type="hidden" name="query" value="maps">', html)
        self.assertIn('<option value="guides" selected>', html)
        self.assertIn('<option value="newest" selected>', html)
        self.assertIn("kind=guides&amp;sort=newest&amp;page=2", html)
        self.assertIn("Clear filters", html)
        self.assertIn("25 results for “maps”", html)
        self.assertNotIn("Clear filters", self.render())

    def test_choices_show_their_counts(self):
        counts = {
            "all": 9,
            "pages": 2,
            "news": 1,
            "collections": 3,
            "guides": 2,
            "databases": 1,
        }
        html = self.render(kind="collections", sort="title", counts=counts)
        self.assertIn("All results (9)", html)
        self.assertIn(
            '<option value="collections" selected>Collections and exhibits (3)', html
        )
        self.assertIn('<option value="title" selected>Title (A–Z)', html)
        self.assertNotIn("(9)", self.render())

    def test_results_are_labelled_with_their_kind(self):
        self.assertIn(">Research Guide</span>", self.render())

    def test_unknown_filter_values_are_ignored(self):
        from unittest.mock import patch

        from django.test import RequestFactory

        from results import views

        request = RequestFactory().get("/results/", {"kind": "x", "sort": "y"})
        with patch.object(views, "render") as render:
            views.results(request)
        context = render.call_args[0][2]
        self.assertEqual((context["kind"], context["sort"]), ("", ""))
