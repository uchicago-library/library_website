"""Tests for mylib_dashboard.models."""

from unittest.mock import MagicMock, patch

from django.test import RequestFactory, TestCase, override_settings

from mylib_dashboard.models import MyLibDashboardPage


class TestMyLibDashboardPage(TestCase):
    """Tests for the MyLibDashboardPage model."""

    def test_field_defaults(self):
        page = MyLibDashboardPage()
        self.assertIn("Auto-renewal", page.auto_renewal_notice)
        self.assertEqual(page.max_items_per_card, 0)
        self.assertIn("catalog.lib.uchicago.edu", page.catalog_account_url)
        self.assertIn("lib.uchicago.edu", page.accounts_faq_url)

    def test_subpage_types_empty(self):
        self.assertEqual(MyLibDashboardPage.subpage_types, [])

    @override_settings(
        ILLIAD_WEB_BASE_URL="https://illiad.example.com",
        LIBCAL_WEB_URL="https://libcal.example.com",
    )
    def test_get_context_adds_urls(self):
        page = MyLibDashboardPage()
        request = MagicMock()

        # Provide a minimal mock for super().get_context() chain
        with _patch_super_context(page, request):
            result = page.get_context(request)

        self.assertEqual(result["illiad_web_url"], "https://illiad.example.com")
        self.assertEqual(result["libcal_web_url"], "https://libcal.example.com")

    @override_settings(ILLIAD_WEB_BASE_URL="", LIBCAL_WEB_URL="")
    def test_get_context_handles_missing_settings(self):
        page = MyLibDashboardPage()
        request = MagicMock()

        with _patch_super_context(page, request):
            result = page.get_context(request)

        self.assertEqual(result["illiad_web_url"], "")
        self.assertEqual(result["libcal_web_url"], "")

    def test_verbose_name(self):
        self.assertEqual(MyLibDashboardPage._meta.verbose_name, "MyLib Dashboard Page")
        self.assertEqual(
            MyLibDashboardPage._meta.verbose_name_plural, "MyLib Dashboard Pages"
        )

    @override_settings(MYLIB_DEV_USERNAME=None)
    def test_get_template_returns_dashboard_when_authenticated(self):
        page = MyLibDashboardPage()
        request = RequestFactory().get("/my-library/")
        request.META["uid"] = "testuser"
        self.assertEqual(
            page.get_template(request),
            "mylib_dashboard/my_lib_dashboard_page.html",
        )

    @override_settings(MYLIB_DEV_USERNAME=None)
    def test_get_template_returns_login_when_unauthenticated(self):
        page = MyLibDashboardPage()
        request = RequestFactory().get("/my-library/")
        self.assertEqual(
            page.get_template(request),
            "mylib_dashboard/my_lib_dashboard_login.html",
        )


class _patch_super_context:
    """Context manager that patches the parent class get_context to return a plain dict."""

    def __init__(self, page, request):
        self.page = page
        self.request = request
        self._patcher = None

    def __enter__(self):
        # Patch the parent class's get_context to avoid Wagtail page tree lookups
        self._patcher = patch(
            "mylib_dashboard.models.PublicBasePage.get_context",
            return_value={},
        )
        self._patcher.start()
        return {}

    def __exit__(self, *args):
        self._patcher.stop()


class TestMyLibTemplates(TestCase):
    """The dashboard and sign-in templates on the design system's base."""

    def test_dashboard_lets_the_app_draw_main_and_aside(self):
        from django.template.loader import render_to_string

        page = MyLibDashboardPage(title="MyLib Dashboard")
        html = render_to_string(
            "mylib_dashboard/my_lib_dashboard_page.html",
            {"self": page, "page": page, "is_authenticated": True},
            RequestFactory().get("/mylib/"),
        )
        self.assertIn("design_system/css/main.css", html)
        self.assertIn('<div class="container-lg py-4">', html)
        self.assertIn("<h1>MyLib Dashboard</h1>", html)
        self.assertIn('id="mylib-dashboard"', html)
        self.assertIn('data-is-authenticated="true"', html)
        # The React app renders <main> and <aside>; the base's must not wrap it.
        self.assertNotIn("<main", html)

    def test_sign_in_page_offers_the_cnetid_login(self):
        from django.template.loader import render_to_string

        page = MyLibDashboardPage(title="MyLib Dashboard")
        html = render_to_string(
            "mylib_dashboard/my_lib_dashboard_login.html",
            {"self": page, "page": page, "shibboleth_login_url": "/sso?target=x"},
            RequestFactory().get("/mylib/"),
        )
        self.assertIn('href="/sso?target=x" class="btn btn-primary btn-lg"', html)
        self.assertNotIn('id="mylib-dashboard"', html)
