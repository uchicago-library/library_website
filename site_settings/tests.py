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
        with self.assertRaises(ValidationError):
            validate_nav_url("borrow/")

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
        self.assertIn("row-cols-md-2 row-cols-lg-2", html)
        self.assertIn(
            'href="/k/" data-ga-label="KnowledgeUChicago">Knowledge@UChicago</a>', html
        )
        self.assertIn(
            'href="/departments/" data-ga-label="Departments">Departments</a>', html
        )
        self.assertEqual(html.count('id="nav-borrow-1"'), 1)
