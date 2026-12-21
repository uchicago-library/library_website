"""
StreamField block templates on the design system (#1113, #1123): each branch
that depends on a block's value, and the hooks scripts rely on.
"""

from types import SimpleNamespace
from unittest.mock import patch

from django.core.exceptions import ValidationError
from django.test import TestCase
from wagtail.blocks.struct_block import StructBlockValidationError
from wagtail.embeds.exceptions import EmbedException
from wagtail.images.models import Image
from wagtail.images.tests.utils import get_test_image_file
from wagtail.models import Page

from base.models import (
    BlockQuoteBlock,
    ButtonGroupBlock,
    ButtonLinkBlock,
    ColumnsBlock,
    DefaultBodyFields,
    DuoImage,
    HeadingBlock,
    ImageBlock,
    LinkCardBlock,
    LinkCardsBlock,
    ParagraphBlock,
    ReusableContentBlock,
    SectionBlock,
    SoloImage,
    VideoEmbedBlock,
    page_has_sidebar,
)
from reusable_content.models import ReusableContent


def make_image(title="Reading Room"):
    return Image.objects.create(title=title, file=get_test_image_file())


class ImageBlocksTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.image = make_image()

    def render_image(self, **fields):
        block = ImageBlock()
        value = block.to_python(
            {
                "image": self.image.pk,
                "alt_text": "Readers at long tables",
                "alignment": "fullwidth",
                "lightbox": False,
                **fields,
            }
        )
        return block.render(value)

    def test_stored_alignment_maps_to_a_figure_class(self):
        # The stored values are Bootstrap 3 class names, kept as data.
        for stored, expected in [
            ("pull-left", "figure-start"),
            ("pull-right", "figure-end"),
            ("fullwidth", "d-block clear-both"),
        ]:
            with self.subTest(stored=stored):
                html = self.render_image(alignment=stored)
                self.assertIn(f'class="figure {expected}"', html)
                self.assertNotIn(stored, html)

    def test_lightbox_links_the_image_for_the_script(self):
        html = self.render_image(lightbox=True, title="The reading room")
        self.assertIn('data-ucl-lightbox="The reading room"', html)
        self.assertNotIn("data-ucl-lightbox", self.render_image(lightbox=False))

    def test_images_come_in_several_sizes(self):
        html = self.render_image()
        self.assertIn("srcset=", html)
        self.assertIn('alt="Readers at long tables"', html)

    def test_exhibit_images_fall_back_to_the_image_title_for_alt_text(self):
        solo = SoloImage()
        html = solo.render(solo.to_python({"image": self.image.pk, "alt_text": ""}))
        self.assertIn('alt="Reading Room"', html)
        self.assertIn("data-ucl-lightbox", html)

    def test_duo_image_renders_both_images(self):
        other = make_image("Stacks")
        duo = DuoImage()
        html = duo.render(
            duo.to_python(
                {
                    "image_one": {"image": self.image.pk, "alt_text": "One"},
                    "image_two": {"image": other.pk, "alt_text": "Two"},
                }
            )
        )
        self.assertIn('alt="One"', html)
        self.assertIn('alt="Two"', html)
        self.assertEqual(html.count('data-ucl-lightbox="'), 2)

    def test_exhibit_images_fall_back_to_the_images_own_title(self):
        solo = SoloImage()
        html = solo.render(solo.to_python({"image": self.image.pk, "alt_text": "x"}))
        self.assertIn('data-ucl-lightbox="Reading Room"', html)
        self.assertIn("col-md-6", html)
        titled = solo.render(
            solo.to_python(
                {"image": self.image.pk, "alt_text": "x", "title": "The hall"}
            )
        )
        self.assertIn('data-ucl-lightbox="The hall"', titled)
        self.assertIn("data-ucl-lightbox-skip>The hall</span>", titled)

    def test_a_column_can_hold_an_image_at_its_width(self):
        block = ColumnsBlock()
        html = block.render(
            block.to_python(
                [
                    {
                        "type": "new_column",
                        "value": [
                            {
                                "type": "image",
                                "value": {"image": self.image.pk, "alt_text": "Hall"},
                            }
                        ],
                    }
                ]
            )
        )
        self.assertIn('alt="Hall"', html)
        self.assertIn("figure d-block", html)
        self.assertNotIn("figure-start", html)
        self.assertNotIn("figure-end", html)


class VideoEmbedBlockTestCase(TestCase):
    def render(self, html):
        block = VideoEmbedBlock()
        value = block.to_python({"url": "https://youtu.be/x", "title": 'A "talk"'})
        with patch("base.models.embeds.get_embed") as get_embed:
            get_embed.return_value.html = html
            return block.render(value)

    def test_the_frame_gets_the_editors_title(self):
        for html in [
            '<iframe src="https://y/x" title="YouTube video player"></iframe>',
            '<iframe src="https://y/x"></iframe>',
        ]:
            with self.subTest(html=html):
                out = self.render(html)
                self.assertIn('title="A &quot;talk&quot;"', out)
                self.assertIn('class="ratio ratio-16x9', out)

    def test_nothing_renders_when_the_url_cannot_be_embedded(self):
        block = VideoEmbedBlock()
        value = block.to_python({"url": "https://example.com/", "title": "T"})
        with patch("base.models.embeds.get_embed", side_effect=EmbedException):
            self.assertEqual(block.render(value).strip(), "")


class TableBlockTestCase(TestCase):
    def render(self, **extra):
        block = DefaultBodyFields().child_blocks["table"]
        value = {
            "data": [["Day", "Opens"], ["Monday", "8am"]],
            "first_row_is_table_header": True,
            "first_col_is_header": True,
            **extra,
        }
        return block.render(block.to_python(value))

    def test_header_cells_are_scoped_and_the_caption_shows(self):
        html = self.render(table_caption="Opening hours")
        self.assertIn('<th scope="col">', html)
        self.assertIn('<th scope="row">', html)
        self.assertIn("<caption>Opening hours</caption>", html)
        self.assertIn('class="table-responsive"', html)
        self.assertNotIn("<caption>", self.render())

    def test_cells_keep_formatting_and_links_but_not_scripts(self):
        html = self.render(
            data=[
                ["Day", "Opens"],
                [
                    '<em>Mon</em> <a href="https://x.example/" onclick="go()">x</a>',
                    '<script>alert(1)</script><img src=x onerror="alert(2)">'
                    '<a href="javascript:alert(3)">y</a>',
                ],
            ]
        )
        self.assertIn('<em>Mon</em> <a href="https://x.example/">x</a>', html)
        for unsafe in ["<script", "onerror", "onclick", "<img", "javascript:"]:
            self.assertNotIn(unsafe, html)


class ReusableContentBlockTestCase(TestCase):
    def test_styling_maps_to_a_callout(self):
        for style, expected in [
            ("general-box", None),
            ("info-box", "bg-info-subtle"),
            ("alert-box", "bg-danger-subtle"),
        ]:
            snippet = ReusableContent.objects.create(
                title=style, content="<p>Note</p>", style_type=style
            )
            block = ReusableContentBlock()
            html = block.render(block.to_python({"content": snippet.pk}))
            with self.subTest(style=style):
                self.assertIn("Note", html)
                if expected:
                    self.assertIn(expected, html)
                else:
                    self.assertNotIn("-subtle", html)


class HeadingBlockTestCase(TestCase):
    def test_renders_at_the_chosen_level(self):
        block = HeadingBlock()
        for level in ["h2", "h3", "h4", "h5"]:
            with self.subTest(level=level):
                html = block.render(block.to_python({"text": "Hours", "level": level}))
                self.assertHTMLEqual(html, f"<{level}>Hours</{level}>")


class QuoteBlockTestCase(TestCase):
    def test_attribution_shows_only_when_given(self):
        block = BlockQuoteBlock()
        quote = "<p>Read widely.</p>"
        html = block.render(block.to_python({"quote": quote, "attribution": "Dean"}))
        self.assertInHTML(
            '<figcaption class="blockquote-footer">Dean</figcaption>', html
        )
        html = block.render(block.to_python({"quote": quote, "attribution": ""}))
        self.assertNotIn("figcaption", html)


class ImageAltTextTestCase(TestCase):
    def test_a_blank_alt_text_falls_back_to_the_image_title(self):
        image = make_image("Harper Library")
        block = ImageBlock()
        value = block.to_python(
            {"image": image.pk, "alt_text": "", "alignment": "fullwidth"}
        )
        self.assertIn('alt="Harper Library"', block.render(value))


class LocalMediaBlockTestCase(TestCase):
    def test_text_alternative_toggle_only_with_text(self):
        from base.models import LocalMedia, LocalMediaBlock

        block = LocalMediaBlock()
        for text, shown in [("<p>A transcript.</p>", True), ("<p> </p>", False)]:
            media = LocalMedia(id=7, title="Talk", type="video", text_alternative=text)
            media.file.name = "media/talk.mp4"
            with self.subTest(shown=shown):
                html = block.render(media)
                self.assertEqual('id="media-alt-7"' in html, shown)
                self.assertIn("<video", html)


class ButtonGroupBlockTestCase(TestCase):
    def render(self, highlight, **context):
        block = ButtonGroupBlock()
        value = block.to_python(
            {
                "main_action": "first" if highlight else "",
                "buttons": [
                    {"text": "Book a room", "link_external": "https://a.example/"},
                    {"text": "See spaces", "link_external": "https://b.example/"},
                ],
            }
        )
        return block.render(value, context)

    def test_the_last_button_can_be_the_main_action(self):
        block = ButtonGroupBlock()
        value = block.to_python(
            {
                "main_action": "last",
                "buttons": [
                    {"text": "Book a room", "link_external": "https://a.example/"},
                    {"text": "See spaces", "link_external": "https://b.example/"},
                ],
            }
        )
        html = block.render(block.clean(value))
        self.assertIn('class="btn btn-default" href="https://a.example/"', html)
        self.assertIn('class="btn btn-primary" href="https://b.example/"', html)

    def test_a_button_without_text_reads_as_its_page(self):
        page = Page.objects.filter(depth=2).first()
        block = ButtonLinkBlock()
        value = block.clean(block.to_python({"link_page": page.pk}))
        group = ButtonGroupBlock()
        html = group.render(group.to_python({"buttons": [{"link_page": page.pk}]}))
        self.assertIn(f">{page.title}</a>", html)
        with self.assertRaises(StructBlockValidationError):
            block.clean(block.to_python({"link_external": "https://a.example/"}))
        self.assertEqual(value["text"], "")

    def test_the_first_button_can_be_the_main_action(self):
        html = self.render(True)
        self.assertIn('class="btn btn-primary" href="https://a.example/"', html)
        self.assertIn('class="btn btn-default" href="https://b.example/"', html)
        self.assertNotIn("btn-primary", self.render(False))

    def test_dark_surfaces_get_the_light_variants(self):
        html = self.render(True, on_dark=True)
        self.assertIn('class="btn btn-light"', html)
        self.assertIn('class="btn btn-outline-white"', html)

    def test_a_button_needs_somewhere_to_go(self):
        block = ButtonLinkBlock()
        with self.assertRaises(StructBlockValidationError):
            block.clean(block.to_python({"text": "Go"}))
        block.clean(
            block.to_python({"text": "Go", "link_external": "https://a.example/"})
        )


class SectionBlockTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.image = make_image("Reading room")
        cls.image.focal_point_x, cls.image.focal_point_y = 160, 360
        cls.image.focal_point_width = cls.image.focal_point_height = 10
        cls.image.save()

    def value(self, **fields):
        block = SectionBlock()
        return block, block.to_python(
            {"layout": "plain", "theme": "light", "heading": "Visit", **fields}
        )

    def context(self, sidebar=False, **fields):
        block, value = self.value(**fields)
        page = SimpleNamespace(has_right_sidebar=sidebar)
        return block.get_context(value, {"page": page, "has_left_sidebar": False})

    def test_each_layout_maps_to_its_variant(self):
        image = self.image.pk
        for fields, expected in [
            ({"theme": "dark"}, "section section--dark section--bleed-below-lg"),
            (
                {"layout": "image", "image": image},
                "section section--image section--bleed-below-lg",
            ),
            (
                {"layout": "split-end", "image": image},
                "section section--light section--split section--split-end "
                "section--bleed-below-lg",
            ),
        ]:
            with self.subTest(**fields):
                classes = self.context(sidebar=True, **fields)["section_classes"]
                self.assertEqual(classes, expected)

    def test_it_bleeds_on_a_page_with_no_sidebar_else_below_lg(self):
        classes = self.context()["section_classes"].split()
        self.assertIn("section--bleed", classes)
        classes = self.context(sidebar=True)["section_classes"].split()
        self.assertNotIn("section--bleed", classes)
        self.assertIn("section--bleed-below-lg", classes)

    def test_dark_surfaces_get_the_light_buttons(self):
        self.assertTrue(self.context(theme="dark")["on_dark"])
        self.assertFalse(self.context()["on_dark"])

    def test_the_image_is_cropped_round_its_focal_point(self):
        context = self.context(layout="image", image=self.image.pk)
        # The test image is 640x480.
        self.assertEqual(context["image_style"], "--section-focus: 25% 75%")
        html = SectionBlock().render(
            self.value(layout="image", image=self.image.pk)[1],
            {"page": SimpleNamespace(has_right_sidebar=True)},
        )
        self.assertIn('alt=""', html)
        self.assertIn("--section-focus: 25% 75%", html)

    def test_an_image_layout_needs_an_image(self):
        block, value = self.value(layout="split-start")
        with self.assertRaises(StructBlockValidationError):
            block.clean(value)
        # Stored without one, it falls back to a plain band.
        self.assertEqual(self.context(layout="image")["layout"], "plain")


class ColumnsBlockTestCase(TestCase):
    def grid(self, count, sidebar):
        block = ColumnsBlock()
        value = block.to_python(
            [
                {"type": "new_column", "value": [{"type": "text", "value": "<p>A</p>"}]}
                for _ in range(count)
            ]
        )
        page = SimpleNamespace(has_right_sidebar=sidebar)
        return block.get_context(value, {"page": page})["grid_classes"]

    def test_two_across_at_most_beside_a_sidebar(self):
        self.assertEqual(self.grid(4, sidebar=True), "row-cols-md-2")
        self.assertEqual(self.grid(3, sidebar=False), "row-cols-lg-3")
        self.assertEqual(self.grid(4, sidebar=False), "row-cols-md-2 row-cols-lg-4")

    def test_columns_hold_text_and_buttons(self):
        block = ColumnsBlock()
        value = block.to_python(
            [
                {
                    "type": "new_column",
                    "value": [
                        {"type": "text", "value": "<p>Borrow</p>"},
                        {
                            "type": "buttons",
                            "value": {
                                "buttons": [
                                    {
                                        "text": "Go",
                                        "link_external": "https://a.example/",
                                    }
                                ]
                            },
                        },
                    ],
                }
            ]
            * 2
        )
        html = block.render(value, {"page": SimpleNamespace(has_right_sidebar=True)})
        self.assertEqual(html.count('<div class="col">'), 2)
        self.assertEqual(html.count('href="https://a.example/"'), 2)


class LinkCardsBlockTestCase(TestCase):
    def render(self, sidebar, **card):
        block = LinkCardsBlock()
        value = block.to_python(
            {
                "cards": [
                    {"title": "Reserves", "link_external": "https://a.example/", **card}
                ]
            }
        )
        return block.render(value, {"page": SimpleNamespace(has_right_sidebar=sidebar)})

    def test_icon_names_with_or_without_the_fa_prefix(self):
        for icon in ["book", "fa-book"]:
            with self.subTest(icon=icon):
                self.assertIn(
                    'class="fa-solid fa-book fa-2x', self.render(True, icon=icon)
                )

    def test_three_across_only_without_a_sidebar(self):
        self.assertNotIn("row-cols-lg-3", self.render(True))
        self.assertIn("row-cols-lg-3", self.render(False))

    def test_the_title_link_covers_the_card(self):
        html = self.render(True)
        self.assertIn('class="stretched-link" href="https://a.example/"', html)


class LandingBlockEdgeCasesTestCase(TestCase):
    def test_a_section_without_an_image_or_buttons_renders_a_plain_band(self):
        block = SectionBlock()
        value = block.to_python(
            {"layout": "image", "theme": "light", "heading": "Visit", "buttons": {}}
        )
        html = block.render(value, {"page": SimpleNamespace(has_right_sidebar=True)})
        self.assertIn('class="section section--light section--bleed-below-lg"', html)
        self.assertNotIn("<img", html)
        self.assertNotIn("btn", html)

    def test_has_right_sidebar_as_a_method_counts(self):
        # Some page types (exhibits, collections) define it as a method.
        page = SimpleNamespace(has_right_sidebar=lambda: False)
        self.assertFalse(page_has_sidebar({"page": page}))
        page = SimpleNamespace(has_right_sidebar=lambda: True)
        self.assertTrue(page_has_sidebar({"page": page}))

    def test_the_rendered_sidebar_decides_on_the_new_base(self):
        # public_base_bs5.html renders the sidebar first (review round 18).
        page = SimpleNamespace(has_right_sidebar=True)
        self.assertFalse(page_has_sidebar({"page": page, "right_sidebar_html": ""}))
        page = SimpleNamespace(has_right_sidebar=False)
        self.assertTrue(page_has_sidebar({"page": page, "right_sidebar_html": "x"}))

    def test_capture_renders_into_a_variable_stripped(self):
        from django.template import Context, Template

        html = Template(
            "{% load capture_tags %}{% capture as side %}\n  <b>{{ v }}</b>\n"
            "{% endcapture %}[{{ side }}]{% if side %}yes{% endif %}"
        ).render(Context({"v": 1}))
        self.assertEqual(html, "[<b>1</b>]yes")

    def test_a_link_needs_somewhere_to_go_but_several_are_allowed(self):
        block = LinkCardBlock()
        with self.assertRaises(StructBlockValidationError):
            block.clean(block.to_python({"title": "Go"}))
        block.clean(
            block.to_python(
                {
                    "title": "Go",
                    "link_external": "https://a.example/",
                    "link_page": None,
                }
            )
        )


class FontAwesomeIconTestCase(TestCase):
    def test_font_awesome_4_names_map_to_6(self):
        from base.templatetags.icon_tags import fa_icon

        for stored, expected in [
            ("book", "fa-solid fa-book"),
            ("fa-book", "fa-solid fa-book"),
            ("fa-file-text-o", "fa-regular fa-file-lines"),
            ("fa fa-exclamation-triangle", "fa-solid fa-triangle-exclamation"),
            ("", ""),
        ]:
            with self.subTest(stored=stored):
                self.assertEqual(fa_icon(stored), expected)


class HeadingAnchorTestCase(TestCase):
    def test_a_heading_takes_its_anchor_as_its_id(self):
        block = HeadingBlock()
        html = block.render(
            block.to_python({"text": "Hours", "level": "h3", "anchor": "hours"})
        )
        self.assertEqual(html.strip(), '<h3 id="hours">Hours</h3>')
        plain = block.render(block.to_python({"text": "Hours", "level": "h2"}))
        self.assertEqual(plain.strip(), "<h2>Hours</h2>")

    def test_an_anchor_must_be_a_plain_name(self):
        block = HeadingBlock()
        with self.assertRaises(StructBlockValidationError):
            block.clean(
                block.to_python({"text": "Hours", "level": "h2", "anchor": "#a b"})
            )


class BlockPickerTestCase(TestCase):
    def test_blocks_are_grouped_with_advanced_last(self):
        groups = [name for name, _ in DefaultBodyFields().grouped_child_blocks()]
        self.assertEqual(
            groups, ["Text", "Images and media", "Links", "Layout", "Data", "Advanced"]
        )


class AltTextTestCase(TestCase):
    """
    Alt text rules ported from the BMRC site (base/alt_text.py). Since review
    round 22 they stop the save again, for every image, and a block's alt
    text no longer falls back to the image library's.
    """

    @classmethod
    def setUpTestData(cls):
        cls.image = make_image()

    def image_value(self, **fields):
        return ImageBlock().to_python(
            {"image": self.image.pk, "alignment": "fullwidth", **fields}
        )

    def test_lazy_or_missing_alt_text_stops_the_save(self):
        for alt in ["", "IMG_1234.jpg", "photo", "n/a", "https://a.example/x"]:
            with self.subTest(alt=alt), self.assertRaises(ValidationError):
                ImageBlock().clean(self.image_value(alt_text=alt))

    def test_described_or_decorative_images_save(self):
        ImageBlock().clean(
            self.image_value(alt_text="Students reading in the Harper reading room")
        )
        decorative = self.image_value(decorative=True)
        ImageBlock().clean(decorative)
        self.assertIn('alt=""', ImageBlock().render(decorative))

    def test_the_image_librarys_alt_text_is_no_excuse(self):
        self.image.description = "The reading room's long oak tables"
        self.image.save()
        with self.assertRaises(ValidationError):
            ImageBlock().clean(self.image_value())

    def test_images_in_rich_text_need_a_real_description(self):
        block = ParagraphBlock()
        bad = f'<embed embedtype="image" id="{self.image.pk}" alt="DSC_0042.JPG" format="left"/>'
        with self.assertRaises(ValidationError):
            block.clean(block.to_python({"paragraph": bad}))
        # Blank alt text marks the image decorative.
        block.clean(block.to_python({"paragraph": bad.replace("DSC_0042.JPG", "")}))

    def test_the_prefill_lookup_gives_only_good_library_alt_text(self):
        from django.contrib.auth import get_user_model

        user = get_user_model().objects.create_superuser("alt", "a@b.c", "pw")
        self.client.force_login(user)
        url = f"/admin/image-alt/{self.image.pk}/"
        self.image.description = "DSC_0042.JPG"
        self.image.save()
        self.assertEqual(self.client.get(url).json(), {"alt": ""})
        self.image.description = "The reading room's long oak tables"
        self.image.save()
        self.assertEqual(
            self.client.get(url).json(), {"alt": "The reading room's long oak tables"}
        )


class ScriptFreeRawHTMLBlockTestCase(TestCase):
    def test_scripts_are_refused(self):
        from base.models import ScriptFreeRawHTMLBlock

        block = ScriptFreeRawHTMLBlock()
        for html in [
            "<script src='x.js'></script>",
            "<SCRIPT>alert(1)</SCRIPT>",
            '<img src="x" onerror="alert(1)">',
            '<a href="javascript:alert(1)">x</a>',
        ]:
            with self.subTest(html=html), self.assertRaises(ValidationError):
                block.clean(html)
        block.clean('<iframe src="https://example.org/" title="Map"></iframe>')
        block.clean("<p>The onboarding script is online.</p>")


class TableOfContentsBlockTestCase(TestCase):
    def test_renders_a_hidden_nav_for_toc_js(self):
        from base.models import TableOfContentsBlock

        block = TableOfContentsBlock()
        html = block.render(block.to_python({"levels": "3"}))
        self.assertIn('aria-label="On this page"', html)
        self.assertIn('data-ucl-toc-levels="3"', html)
        self.assertIn("hidden", html)


class Round5EditorTestCase(TestCase):
    """Editor changes from review round 5 of #1109."""

    def test_sidebar_widgets_get_their_own_tab(self):
        from public.models import StandardPage

        tabs = {tab.heading: tab for tab in StandardPage.edit_handler.children}
        self.assertIn("Sidebar", tabs)
        self.assertIn("Widgets", tabs)
        sidebar = [p.heading for p in tabs["Sidebar"].children]
        widgets = [p.heading for p in tabs["Widgets"].children]
        self.assertIn("Quicklinks", sidebar)
        self.assertIn("Search Widget", widgets)
        self.assertNotIn("Quicklinks", widgets)

    def test_news_articles_hide_listings_from_the_picker(self):
        from base.models import NewsBodyFields

        retired = NewsBodyFields.RETIRED_BLOCKS
        self.assertIn("page_listing", retired)
        self.assertIn("staff_listing", retired)
        self.assertIn("page_listing", NewsBodyFields().child_blocks)

    def test_new_pages_start_in_menus_except_staff_and_news(self):
        from lib_news.models import LibNewsPage
        from public.models import StandardPage
        from staff.models import StaffPage

        self.assertTrue(StandardPage().show_in_menus)
        self.assertFalse(StaffPage().show_in_menus)
        self.assertFalse(LibNewsPage().show_in_menus)


class ChildMenusTestCase(TestCase):
    def test_ticks_menus_on_children_live_and_in_drafts(self):
        from django.contrib.auth import get_user_model
        from django.urls import reverse

        from staff.models import StaffPage

        parent = Page.objects.get(depth=2)
        # A staff page needs no staff of its own, and has the menu fields.
        child = parent.add_child(
            instance=StaffPage(title="Child", cnetid="cmchild", show_in_menus=False)
        )
        child.save_revision()  # an unpublished draft
        user = get_user_model().objects.create_superuser("cm", password="x")
        self.client.force_login(user)
        url = reverse("child_menus", args=[parent.pk])
        self.assertEqual(self.client.get(url).status_code, 200)
        self.client.post(url, {"scope": "children"})
        child = StaffPage.objects.get(pk=child.pk)
        self.assertTrue(child.show_in_menus)
        self.assertTrue(child.show_sidebar)
        draft = child.get_latest_revision_as_object()
        self.assertTrue(draft.show_in_menus)
        self.assertTrue(draft.show_sidebar)


class PageOwnersPageFormTestCase(TestCase):
    """A new page starts with its creator's staff page as page maintainer,
    editor and content specialist."""

    def setUp(self):
        from django.contrib.auth import get_user_model

        from staff.models import StaffPage

        self.parent = Page.objects.get(depth=2)
        self.staff = self.parent.add_child(
            instance=StaffPage(title="Owner", cnetid="owner")
        )
        self.user = get_user_model().objects.create_user("owner", password="x")
        self.stranger = get_user_model().objects.create_user("nobody", password="x")

    def form(self, instance, user):
        from public.models import StandardPage

        form_class = StandardPage.get_edit_handler().get_form_class()
        return form_class(instance=instance, for_user=user, parent_page=self.parent)

    def test_new_page_defaults_to_the_creator(self):
        from public.models import StandardPage

        form = self.form(StandardPage(), self.user)
        for name in ("page_maintainer", "editor", "content_specialist"):
            self.assertEqual(form.initial.get(name), self.staff.pk, name)

    def test_creator_without_a_staff_page_gets_no_default(self):
        from public.models import StandardPage

        form = self.form(StandardPage(), self.stranger)
        self.assertIsNone(form.initial.get("page_maintainer"))

    def test_existing_page_keeps_its_owners(self):
        from public.models import StandardPage

        # Saved already (it has a pk), with no owners set.
        form = self.form(StandardPage(pk=10**6, title="Existing"), self.user)
        self.assertIsNone(form.initial.get("page_maintainer"))


class HoursPageScriptsTestCase(TestCase):
    """The hours page loads LibCal's hours widgets on the new base too."""

    def test_widgets_load_only_on_the_hours_page(self):
        from django.template.loader import render_to_string

        context = {"self": {"title": "Hours"}}
        html = render_to_string(
            "base/public_base_bs5.html", {**context, "is_hours_page": True}
        )
        self.assertIn("api3.libcal.com/js/hours_grid.js", html)
        self.assertIn('$("#s-lc-whw1373")', html)
        self.assertNotIn(
            "hours_grid.js", render_to_string("base/public_base_bs5.html", context)
        )
