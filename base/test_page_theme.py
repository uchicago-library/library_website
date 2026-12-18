"""base/page_theme.py: page themes (Components › Page Themes)."""

from django.test import SimpleTestCase

from base.page_theme import page_theme_style


class PageThemeStyleTestCase(SimpleTestCase):
    def test_an_accent_dark_enough_also_colours_headings(self):
        style = page_theme_style(accent="#3796b6")
        self.assertIn("--theme-accent: #3796b6", style)
        # #3796b6 is 3.6:1 on white: decorative only.
        self.assertNotIn("--theme-heading-color", style)
        self.assertIn(
            "--theme-heading-color: #651b1b", page_theme_style(accent="#651b1b")
        )

    def test_only_a_six_digit_hex_colour_is_used(self):
        for value in ["red", "#fff", "#651b1b; color: red", ""]:
            with self.subTest(value=value):
                self.assertEqual(page_theme_style(accent=value), "")

    def test_the_font_cannot_add_declarations_or_fetch_urls(self):
        style = page_theme_style(font_family="serif; color: red; background: url(x)")
        self.assertEqual(style, "--theme-display-font: serif color red background urlx")
