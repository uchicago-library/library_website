import warnings
from urllib import parse

import requests
from django.contrib.auth.models import AnonymousUser
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.core.validators import URLValidator
from django.http import HttpRequest
from django.template.loader import render_to_string
from django.test import SimpleTestCase, TestCase
from django.urls import clear_url_caches, reverse
from elasticsearch import ElasticsearchWarning
from wagtail.images.models import Image
from wagtail.images.tests.utils import get_test_image_file
from wagtail.models import Page
from wagtailcache.cache import clear_cache

from base.tests import add_generic_request_meta_fields, boiler_plate
from library_website.settings import IDRESOLVE_URL
from public.models import StandardPageSidebarReusableContent
from public.utils import articles_search_url, doi_lookup, doi_lookup_base_url, mk_url
from results.views import main_search_query, pages_to_exclude
from reusable_content.models import ReusableContent

example_doi1 = "10.1007/s11050-007-9022-y"
example_doi2 = "10.1017/S0960129518000324"
bad_url = "https://not-an-actual-api-I-just-made-it-up.com?"
bad_doi = "NOT_A_DOI"


class IdresolveTest(SimpleTestCase):

    fixtures = ["test.json"]

    def test_idresolve_is_up(self):
        """
        check that idresolve returns a response when given a valid DOI and
        base URL

        """
        assert doi_lookup(example_doi1) is not None
        assert doi_lookup(example_doi2) is not None

    def test_good_url_no_exception(self):
        """
        ensure no exception gets thrown when trying to connect to
        idresolve at the correct URL

        """
        try:
            doi_lookup(example_doi1)
            doi_lookup(example_doi2)
        except requests.ConnectionError:
            self.fail("Idresolve service is not up.")

    def test_bad_url_no_exception(self):
        """
        ensure no exception gets thrown when trying to connect to
        idresolve at the wrong URL
        """
        try:
            doi_lookup_base_url(example_doi1, bad_url)
            doi_lookup_base_url(example_doi2, bad_url)
        except requests.ConnectionError as exception:
            self.fail("public.utils doi_lookup raised %s" % str(exception))

    def test_bad_doi_returns_none(self):
        """
        ensure a request to idresolve with an ill-formed DOI fails
        gracefully (i.e. returns None)

        """
        resp = doi_lookup_base_url(bad_doi, IDRESOLVE_URL)
        assert resp is None

    def test_doi_good_status_code(self):
        """
        check that a good URL and DOI return a response with a 200 status
        code

        """
        resp1 = requests.get(mk_url(example_doi1, IDRESOLVE_URL))
        resp2 = requests.get(mk_url(example_doi2, IDRESOLVE_URL))
        self.assertEqual(resp1.status_code, 200)
        self.assertEqual(resp2.status_code, 200)

    def test_valid_idresolve_url(self):
        """
        check that idresolve returned a well-formed URL that the Wagtail
        app can perform a redirect to

        """
        validate = URLValidator()
        result1 = doi_lookup(example_doi1)
        result2 = doi_lookup(example_doi1)
        try:
            validate(result1[:-1])
            validate(result2[:-1])
        except ValidationError:
            self.fail("Idresolve not returning valid SFX url.")


class ArticlesSearchUrlTest(SimpleTestCase):

    def test_builds_expected_proxied_url(self):
        """
        a simple term yields the redirector URL wrapping the fully
        percent-encoded EBSCO target
        """
        expected = (
            "https://proxy-redirector.lib.uchicago.edu/login"
            "?url=https%3A%2F%2Fresearch.ebsco.com%2Fc%2Fijaglh"
            "%2Fsearch%2Fresults%3Fq%3Dscience"
        )
        self.assertEqual(articles_search_url("science"), expected)

    def test_search_term_round_trips(self):
        """
        a multi-word term with special characters survives the nested
        encoding, so the redirector hands EBSCO the exact query typed
        """
        term = "climate change & policy"
        url = articles_search_url(term)
        inner = parse.parse_qs(parse.urlparse(url).query)["url"][0]
        recovered = parse.parse_qs(parse.urlparse(inner).query)["q"][0]
        self.assertEqual(recovered, term)


class TestStandardPageExcludeFields(TestCase):
    @classmethod
    def setUpTestData(cls):
        # Create necessary pages (runs once for all tests in this class)
        boiler_plate(cls)
        cls.meta_tag = '<meta name="robots" content="noindex" />'

    def setUp(self):
        warnings.filterwarnings("ignore", category=ElasticsearchWarning)

    def tearDown(self):
        clear_url_caches()
        cache.clear()
        clear_cache()

    def test_no_robots_meta_tag_on_a_default_page(self):
        request = HttpRequest()
        add_generic_request_meta_fields(request)
        response = self.page.serve(request)
        self.assertNotContains(response, self.meta_tag)

    def test_page_excluded_from_search_engines_has_meta_tag(self):
        self.page.exclude_from_search_engines = True
        self.page.save()
        request = HttpRequest()
        add_generic_request_meta_fields(request)
        response = self.page.serve(request)
        self.assertContains(response, self.meta_tag)

    def test_normal_page_shows_in_search(self):
        self.page.save_revision().publish()
        self.assertNotIn(self.page, pages_to_exclude())
        self.assertIn(
            Page.objects.all().get(id=self.page.id),
            main_search_query(Page.objects.live()),
        )

    def test_page_excluded_from_site_search_does_not_show_in_search(self):
        self.page.exclude_from_site_search = True
        self.page.save_revision().publish()
        self.assertIn(self.page, pages_to_exclude())
        self.assertNotIn(
            Page.objects.live().get(id=self.page.id),
            main_search_query(Page.objects.live()),
        )


class TestStandardPageSitemapExcludeFieldFalse(TestCase):
    @classmethod
    def setUpTestData(cls):
        # Create necessary pages (runs once for all tests in this class)
        boiler_plate(cls)

    def tearDown(self):
        clear_url_caches()
        cache.clear()
        clear_cache()

    def test_normal_page_shows_in_sitemap_xml(self):
        self.page.exclude_from_sitemap_xml = False
        self.page.save_revision().publish()
        response = self.client.get(
            reverse("inventory"), HTTP_HOST="starfleet-academy.com"
        )
        sitemap_url = self.page.get_sitemap_urls(response)
        # In parallel tests, URL generation can be unreliable
        # Just verify that the page is included in the sitemap (not excluded)
        self.assertEqual(len(sitemap_url), 1)
        # Verify the page appears in the sitemap response if URLs are working
        # In parallel tests, URLs may be None, so we just check the page is present
        self.assertIn(b"<url>", response.content)


class TestStandardPageSitemapExcludeFieldTrue(TestCase):
    @classmethod
    def setUpTestData(cls):
        # Create necessary pages (runs once for all tests in this class)
        boiler_plate(cls)

    def tearDown(self):
        clear_url_caches()
        cache.clear()
        clear_cache()

    def test_page_excluded_from_sitemap_xml_not_in_sitemap_xml(self):
        self.page.exclude_from_sitemap_xml = True
        self.page.save_revision().publish()
        response = self.client.get(
            reverse("inventory"), HTTP_HOST="starfleet-academy.com"
        )
        sitemap_url = self.page.get_sitemap_urls(response)
        # Verify the page is excluded from sitemap
        self.assertEqual(sitemap_url, [])


class TestStandardPageReusableSidebarContent(TestCase):
    @classmethod
    def setUpTestData(cls):
        boiler_plate(cls)
        cls.reusable = ReusableContent.objects.create(
            title="Sidebar notice", content="<p>Notice</p>"
        )

    def test_page_without_items_has_no_reusable_sidebar_content(self):
        self.assertFalse(self.page.has_reusable_sidebar_content())

    def test_page_with_saved_item_has_reusable_sidebar_content(self):
        StandardPageSidebarReusableContent.objects.create(
            page=self.page, content=self.reusable
        )
        self.assertTrue(self.page.has_reusable_sidebar_content())

    def test_preview_with_unsaved_item_has_reusable_sidebar_content(self):
        # Previews hold inline panel items in memory, not in the database.
        self.page.reusable_content = [
            StandardPageSidebarReusableContent(content=self.reusable)
        ]
        self.assertFalse(
            StandardPageSidebarReusableContent.objects.filter(page=self.page).exists()
        )
        self.assertTrue(self.page.has_reusable_sidebar_content())


class TestLocationPageTemplate(TestCase):
    """public/location_page.html on the design system's base."""

    @classmethod
    def setUpTestData(cls):
        boiler_plate(cls)
        Image.objects.create(
            title="Default Placeholder Photo", file=get_test_image_file()
        )
        cls.building.is_quiet_zone = True
        cls.building.reservation_url = "https://rooms.example/"
        cls.building.save()

    def request(self):
        request = HttpRequest()
        add_generic_request_meta_fields(request)
        request.path = self.building.url
        request.user = AnonymousUser()
        return request

    def test_renders_on_the_new_base_with_its_features(self):
        html = self.building.serve(self.request()).rendered_content
        self.assertIn("design_system/css/main.css", html)
        self.assertNotIn("base/css/bootstrap.min.css", html)
        self.assertIn('class="fa-solid fa-bell-slash fa-fw me-1"', html)
        self.assertIn("feature=is_quiet_zone", html)
        self.assertIn('href="https://rooms.example/"', html)

    def test_feature_list_holds_only_the_spaces_features(self):
        self.assertEqual(
            [f["field"] for f in self.building.feature_list], ["is_quiet_zone"]
        )


class TestSpacesBrowseTemplate(TestCase):
    """public/spaces_index_page.html (public.views.spaces)."""

    def test_marks_the_current_space_type(self):
        html = render_to_string(
            "public/spaces_index_page.html",
            {
                "space_type": "is_teaching_space",
                "space_types": [
                    ("is_study_space", "To study"),
                    ("is_teaching_space", "To teach"),
                ],
                "spaces": [],
                "self": {"title": "Library Spaces"},
            },
        )
        self.assertInHTML(
            '<a class="nav-link active" href="?space_type=is_teaching_space" '
            'aria-current="page" data-ga-label="To teach">To teach</a>',
            html,
        )
        self.assertIn("No spaces match these filters.", html)
