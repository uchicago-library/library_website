from unittest.mock import patch

from django.core.exceptions import ValidationError
from django.template.loader import render_to_string
from django.test import TestCase
from wagtail.blocks import StreamBlockValidationError, StructBlockValidationError
from wagtail.models import Site

from site_settings.models import (
    MainNavigation,
    NavItemsBlock,
    NavLinkBlock,
    validate_nav_url,
)


def nav_link(text, url, tracking_label=""):
    return {"text": text, "page": None, "url": url, "tracking_label": tracking_label}


def dropdown(label, short_label="", groups=None):
    return {
        "label": label,
        "short_label": short_label,
        "full_label_from": "lg",
        "groups": groups
        or [{"title": "Borrow", "links": [nav_link("Renewing", "/renew/")]}],
    }


class TestMainNavigationBlocks(TestCase):
    def test_a_link_needs_a_page_or_a_url_but_not_both(self):
        block = NavLinkBlock()
        with self.assertRaises(StructBlockValidationError):
            block.clean(block.to_python(nav_link("Nowhere", "")))
        block.clean(block.to_python(nav_link("Renew", "/renew/")))

    def test_urls_are_full_addresses_paths_or_anchors(self):
        for ok in ("https://example.edu/", "/borrow/", "#tab-3", "mailto:a@b.edu"):
            validate_nav_url(ok)
        for bad in ("borrow/", "javascript:alert(1)", "//evil.example/", r"/\evil"):
            with self.assertRaises(ValidationError):
                validate_nav_url(bad)

    def test_dropdown_labels_must_be_unique(self):
        block = NavItemsBlock()
        value = block.to_python(
            [
                {"type": "dropdown", "value": dropdown("About")},
                {"type": "dropdown", "value": dropdown("about ")},
            ]
        )
        with self.assertRaises(StreamBlockValidationError):
            block.clean(value)


class TestMainNavigationSetting(TestCase):
    def test_the_data_migration_filled_the_default_site(self):
        nav = MainNavigation.for_site(Site.objects.get(is_default_site=True))
        labels = [item.value["label"] for item in nav.items]
        self.assertEqual(labels[0], "Search")
        self.assertIn("Borrow & Request", labels)

    def test_saving_clears_the_page_cache(self):
        nav = MainNavigation.for_site(Site.objects.get(is_default_site=True))
        with patch("wagtailcache.cache.clear_cache") as clear_cache:
            nav.save()
        clear_cache.assert_called_once()

    def test_the_partial_renders_dropdowns_and_links(self):
        block = NavItemsBlock()
        items = block.to_python(
            [
                {
                    "type": "dropdown",
                    "value": dropdown(
                        "Borrow & Request",
                        "Borrow",
                        [
                            {
                                "title": "Borrow",
                                "links": [
                                    nav_link(
                                        "Knowledge@UChicago", "/k/", "KnowledgeUChicago"
                                    )
                                ],
                            },
                            {"title": "Request", "links": [nav_link("ILL", "/ill/")]},
                        ],
                    ),
                },
                {"type": "link", "value": nav_link("Departments", "/departments/")},
            ]
        )
        html = render_to_string("base/includes/bs5/main_nav.html", {"items": items})
        self.assertIn('data-ga-subcategory="Borrow &amp; Request"', html)
        self.assertIn('<span class="d-none d-md-inline d-lg-none">Borrow</span>', html)
        self.assertIn('dropdown-layout-balanced container-lg mx-auto" ', html)
        self.assertIn('style="--dropdown-columns: 2"', html)
        self.assertIn(
            'href="/k/" data-ga-label="KnowledgeUChicago">Knowledge@UChicago</a>', html
        )
        self.assertIn(
            'href="/departments/" data-ga-label="Departments">Departments</a>', html
        )
        self.assertEqual(html.count('id="nav-borrow-1"'), 1)


class TestLoopNavigation(TestCase):
    def test_the_loop_header_renders_the_loop_sites_sections(self):
        from django.contrib.auth.models import AnonymousUser
        from django.http import HttpRequest
        from wagtail.models import Page

        site = Site.objects.create(
            hostname="loopdev", port=80, root_page=Page.objects.get(depth=1)
        )
        MainNavigation.objects.create(
            site=site,
            items=[{"type": "link", "value": nav_link("Departments", "/departments/")}],
        )
        request = HttpRequest()
        request.META["HTTP_HOST"] = "loopdev"
        request.META["SERVER_PORT"] = "80"
        request.user = AnonymousUser()
        html = render_to_string(
            "base/intranet_base_bs5.html", {"self": None}, request=request
        )
        self.assertIn(
            '<a class="nav-link text-white" href="/departments/" '
            'data-ga-label="Departments">Departments</a>',
            html,
        )


class TestCSSFixes(TestCase):
    """The admin's CSS fixes (review round 4 of #1109)."""

    def render(self, page=None, path="/"):
        from django.template import Context, Template
        from django.test import RequestFactory

        request = RequestFactory().get(path)
        return Template("{% load css_fixes %}{% css_fixes %}").render(
            Context({"request": request, "page": page})
        )

    def test_fixes_apply_by_scope(self):
        from wagtail.models import Page

        from site_settings.models import CSSFix

        parent = Page.objects.get(depth=2)
        child = parent.add_child(instance=Page(title="Child", slug="css-child"))
        CSSFix.objects.create(name="All", scope=CSSFix.ALL, css="body{color:red}")
        CSSFix.objects.create(
            name="Below", scope=CSSFix.PAGE_AND_BELOW, page=parent, css="a>b{}"
        )
        CSSFix.objects.create(
            name="Only", scope=CSSFix.PAGE, page=parent, css=".only{}"
        )
        CSSFix.objects.create(name="Path", scope=CSSFix.PATH, path="/scrc/", css=".p{}")
        CSSFix.objects.create(name="Off", scope=CSSFix.ALL, enabled=False, css=".off{}")
        html = self.render(child, "/elsewhere/")
        self.assertIn("body{color:red}", html)
        self.assertIn("a>b{}", html)  # not escaped
        self.assertNotIn(".only", html)
        self.assertNotIn(".p{}", html)
        self.assertNotIn(".off", html)
        self.assertIn(".only{}", self.render(parent))
        self.assertIn(".p{}", self.render(None, "/scrc/visiting/"))

    def test_css_cant_close_the_style_element(self):
        from site_settings.models import CSSFix

        fix = CSSFix(name="Bad", scope=CSSFix.ALL, css="</style><script>x</script>")
        with self.assertRaises(ValidationError):
            fix.full_clean()
        fix.save()
        self.assertNotIn("script", self.render())

    def test_only_superusers_can_manage_fixes(self):
        from django.contrib.auth import get_user_model
        from django.contrib.auth.models import Permission

        from site_settings.models import CSSFix
        from site_settings.wagtail_hooks import SuperuserOnlyPermissionPolicy

        User = get_user_model()
        editor = User.objects.create_user("editor", password="x")
        editor.user_permissions.add(
            *Permission.objects.filter(codename__endswith="cssfix")
        )
        boss = User.objects.create_superuser("boss", password="x")
        policy = SuperuserOnlyPermissionPolicy(CSSFix)
        self.assertFalse(policy.user_has_permission(editor, "change"))
        self.assertTrue(policy.user_has_permission(boss, "change"))
