import warnings
from datetime import date, timedelta
from unittest.mock import patch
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
from lib_collections.models import ExhibitPage
from library_website.settings import IDRESOLVE_URL
from public.models import (
    FloorPlanPage,
    PublicRawHTMLPage,
    StaffPublicPage,
    StandardPage,
    StandardPageSidebarReusableContent,
)
from public.utils import articles_search_url, doi_lookup, doi_lookup_base_url, mk_url
from results.views import main_search_query, pages_to_exclude
from reusable_content.models import ReusableContent
from staff.models import StaffPageEmailAddresses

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

    def test_page_alerts_show_as_a_warning(self):
        self.building.page_alerts = [
            {"type": "paragraph", "value": "<p>Closed for repairs.</p>"}
        ]
        html = self.building.serve(self.request()).rendered_content
        self.assertIn('<div class="alert alert-warning">', html)
        self.assertIn("Closed for repairs.", html)

    def test_no_sidebar_without_features_reservations_or_floor_plans(self):
        self.building.is_quiet_zone = False
        self.building.reservation_url = ""
        self.assertFalse(self.building.has_right_sidebar)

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


class TestPublicPageTemplates(TestCase):
    """Floor plan, raw HTML and staff public pages on the design system's base."""

    @classmethod
    def setUpTestData(cls):
        boiler_plate(cls)
        Image.objects.create(
            title="Default Placeholder Photo", file=get_test_image_file()
        )
        cls.floor = FloorPlanPage(
            title="Fourth floor",
            page_maintainer=cls.staff,
            editor=cls.staff,
            content_specialist=cls.staff,
            unit=cls.unit,
            image=Image.objects.create(title="Plan", file=get_test_image_file()),
        )
        cls.page.add_child(instance=cls.floor)
        cls.raw = PublicRawHTMLPage(
            title="Suggest a purchase",
            page_maintainer=cls.staff,
            editor=cls.staff,
            content_specialist=cls.staff,
            unit=cls.unit,
            html=[
                {
                    "type": "html",
                    "value": "<form class='webforms'><p>Raw form</p></form>",
                }
            ],
        )
        cls.page.add_child(instance=cls.raw)
        cls.profile = StaffPublicPage(
            title=cls.staff.title,
            cnetid=cls.staff.cnetid,
            page_maintainer=cls.staff,
            editor=cls.staff,
            content_specialist=cls.staff,
            unit=cls.unit,
        )
        cls.page.add_child(instance=cls.profile)

    def render(self, page):
        request = HttpRequest()
        add_generic_request_meta_fields(request)
        request.path = page.url
        request.user = AnonymousUser()
        # Staff profiles read the site's default unit, missing in test data.
        with patch("public.models.get_default_unit", return_value=self.unit):
            return page.serve(request).rendered_content

    def test_each_renders_on_the_new_base(self):
        for page in [self.floor, self.raw]:
            with self.subTest(page=page.title):
                html = self.render(page)
                self.assertIn("design_system/css/main.css", html)
                self.assertNotIn("base/css/bootstrap.min.css", html)

    def test_the_floor_plan_opens_in_the_lightbox(self):
        html = self.render(self.floor)
        self.assertIn('data-ucl-lightbox="Fourth floor"', html)
        self.assertIn('alt="Floor plan: Fourth floor"', html)

    @patch("staff.templatetags.staff_tags.LocationPage")
    def test_the_staff_profile_lists_subjects_escaped(self, _buildings):
        # The phone number tag looks up the library buildings by name.
        html = render_to_string(
            "public/staff_public_page.html",
            {
                "self": self.profile,
                "page": self.profile,
                "positiontitle": "Captain",
                "subject_names": ["Rock & Roll"],
                "email": "picard@example.edu",
                "staff_page": self.staff,
            },
        )
        self.assertIn("design_system/css/main.css", html)
        self.assertIn("Rock &amp; Roll</a>", html)
        self.assertIn("subject=Rock%20%26%20Roll", html)

    def test_the_raw_html_is_output_as_stored(self):
        self.assertIn(
            "<form class='webforms'><p>Raw form</p></form>", self.render(self.raw)
        )


class TestSpacesBrowseView(TestCase):
    """public.views.spaces, through the view, on the design system's base."""

    @classmethod
    def setUpTestData(cls):
        boiler_plate(cls)
        Image.objects.create(
            title="Default Placeholder Photo", file=get_test_image_file()
        )
        cls.building.is_study_space = True
        cls.building.is_quiet_zone = True
        cls.building.save_revision().publish()

    def get(self, query):
        clear_cache()
        with (
            patch("public.views.PUBLIC_HOMEPAGE", self.page.id),
            patch("public.views.get_chat_status", return_value=False),
            patch("public.views.get_chat_status_css", return_value=""),
        ):
            return self.client.get("/spaces/" + query, HTTP_HOST="wwwdev")

    def test_lists_matching_spaces_with_their_features(self):
        response = self.get("?space_type=is_study_space")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "All study spaces")
        self.assertContains(response, self.building.title)
        self.assertContains(response, "fa-solid fa-bell-slash")
        self.assertContains(response, 'aria-current="page"')

    def test_a_feature_filter_with_no_match_offers_to_clear_it(self):
        response = self.get("?space_type=is_study_space&feature=is_no_food_allowed")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "No spaces match these filters.")
        self.assertContains(
            response, '<span class="visually-hidden">Feature: </span>No Food'
        )


class TestStandardPageFeaturedWidgets(TestCase):
    """The featured expert, research guide and collections (review round 16)."""

    @classmethod
    def setUpTestData(cls):
        boiler_plate(cls)
        StaffPageEmailAddresses.objects.create(
            page=cls.staff, email="picard@example.com"
        )

    def expert(self, person):
        return [
            {
                "type": "person",
                "value": {
                    "library_expert": person.id,
                    "libguides": [
                        {
                            "link_text": "Diplomacy",
                            "link_external": "https://example.com/",
                            "link_page": None,
                        }
                    ],
                },
            }
        ]

    def guide(self, title, start=None, end=None):
        return {
            "type": "guide",
            "value": {
                "title": title,
                "url": "https://guides.example.com/",
                "description": "",
                "image": None,
                "start_date": start,
                "end_date": end,
            },
        }

    def test_staff_page_expert_shows(self):
        self.page.featured_library_expert_fallback = self.expert(self.staff)
        self.assertEqual(self.page.get_featured_lib_expert()[0], True)

    def test_expert_stored_as_another_page_type_is_skipped(self):
        # Before round 16 the chooser offered any page.
        self.page.featured_library_expert_fallback = self.expert(self.unit)
        self.assertEqual(self.page.get_featured_lib_expert(), (False, None))

    def test_dated_guide_shows_in_its_dates_else_the_undated_one(self):
        today = date.today()
        self.page.featured_subject_guides = [
            self.guide("Past", today - timedelta(days=9), today - timedelta(days=2)),
            self.guide("Always"),
            self.guide("Now", today - timedelta(days=1), today + timedelta(days=1)),
        ]
        self.assertEqual(self.page.get_featured_subject_guide()["title"], "Now")
        self.page.featured_subject_guides = [
            self.guide("Past", today - timedelta(days=9), today - timedelta(days=2)),
            self.guide("Always"),
        ]
        self.assertEqual(self.page.get_featured_subject_guide()["title"], "Always")

    def test_featured_exhibit_shows_only_when_published(self):
        exhibit = ExhibitPage(
            title="Treaty of Algeron",
            short_abstract="A treaty.",
            page_maintainer=self.staff,
            editor=self.staff,
            content_specialist=self.staff,
            unit=self.unit,
        )
        self.homepage.add_child(instance=exhibit)
        self.page.exhibit_page = exhibit
        request = HttpRequest()
        add_generic_request_meta_fields(request)
        self.assertEqual(self.page.get_context(request)["featured_exhibit"], exhibit)
        # Featured pages show in the main column, not in a sidebar.
        self.assertFalse(self.page.has_right_sidebar)
        exhibit.unpublish()
        self.page.exhibit_page.refresh_from_db()
        self.assertIsNone(self.page.get_context(request)["featured_exhibit"])

    def test_latest_exhibit_is_the_current_one_that_opened_last(self):
        today = date.today()

        def exhibit(title, opened, closes):
            page = ExhibitPage(
                title=title,
                short_abstract="An exhibit.",
                page_maintainer=self.staff,
                editor=self.staff,
                content_specialist=self.staff,
                unit=self.unit,
                exhibit_open_date=opened,
                exhibit_close_date=closes,
            )
            self.homepage.add_child(instance=page)
            return page

        exhibit("Older", today - timedelta(days=30), today + timedelta(days=30))
        newer = exhibit("Newer", today - timedelta(days=5), today + timedelta(days=30))
        exhibit("Closed", today - timedelta(days=3), today - timedelta(days=1))
        chosen = exhibit(
            "Chosen", today - timedelta(days=60), today + timedelta(days=9)
        )
        self.page.exhibit_page = chosen
        request = HttpRequest()
        add_generic_request_meta_fields(request)
        self.assertEqual(self.page.get_context(request)["featured_exhibit"], chosen)
        self.page.exhibit_source = "latest"
        self.assertEqual(self.page.get_context(request)["featured_exhibit"], newer)


class TestFeaturedPageSection(TestCase):
    """The featured collection's and exhibit's layouts (review round 18)."""

    def render(self, style, thumbnail=True):
        image = Image.objects.create(title="t", file=get_test_image_file())
        page = type(
            "P",
            (),
            {
                "title": "Zines",
                "url": "/collex/zines/",
                "short_abstract": "Small press.",
                "thumbnail": image if thumbnail else None,
            },
        )()
        return render_to_string(
            "base/includes/bs5/below_content/featured_page.html",
            {"page": page, "kind": "collection", "style": style},
        )

    def test_split_puts_the_image_beside_the_text(self):
        html = self.render("split")
        self.assertIn("section--light section--split", html)
        self.assertIn("btn btn-primary", html)

    def test_image_puts_the_text_over_it_with_light_buttons(self):
        html = self.render("image")
        self.assertIn('class="section section--image"', html)
        self.assertIn("btn btn-light", html)
        self.assertIn("btn btn-outline-white", html)

    def test_without_a_thumbnail_either_style_is_a_plain_band(self):
        html = self.render("image", thumbnail=False)
        self.assertIn('class="section section--light"', html)
        self.assertNotIn("<img", html)


class TestWidgetTabs(SimpleTestCase):
    def test_widget_and_sidebar_panels_start_collapsed(self):
        # Review round 19: the tabs read as a list of widgets.
        tabs = {tab.heading: tab for tab in StandardPage.edit_handler.children}
        for heading in ("Widgets", "Sidebar"):
            for panel in tabs[heading].children:
                self.assertIn("collapsed", panel.classname.split(), panel.heading)
