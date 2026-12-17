"""
Create or update a draft standard page that shows every sidebar widget,
every widget below the content and one of each body block, for checking
templates as they move to the design system (#1109).

The page is only ever saved as a draft, hidden from menus and search
engines, so running this against a production database publishes nothing.
Open it from the Wagtail admin with "View draft" (preview). Running the
command again updates the same page with a new draft revision.

The page belongs to the staff member given by --owner: they are its page
maintainer, editor and content specialist, and stand in for the featured
library expert and the staff listing. Outside development (DEBUG off) the
option is required, so the page never lands in someone else's name in the
Page Owners report. In development it defaults to the first staff page.

Widgets and blocks that need an image, a collection page or a reusable
content snippet use the first one in the database, and are left out when
there is none.

    ./manage.py make_template_test_page [--owner CNETID] [--parent PAGE_ID]
"""

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from wagtail.images import get_image_model
from wagtail.models import Page, Site

from lib_collections.models import CollectionPage
from public.models import (
    StandardPage,
    StandardPageIconLinkItem,
    StandardPageSidebarReusableContent,
)
from reusable_content.models import ReusableContent
from staff.models import StaffPage
from units.models import UnitPage
from units.utils import get_default_unit

SLUG = "template-test-page"
FULL_WIDTH_SLUG = "template-test-page-full-width"
LIBRARY = "https://www.lib.uchicago.edu/"
TEXT = (
    "<p>A paragraph with <a href='https://www.lib.uchicago.edu/'>a link</a>, "
    "<b>bold</b> and <i>italic</i> text, long enough to wrap onto a second "
    "line in a narrow column.</p>"
)


def default_unit():
    """The site's default unit, or the first live unit where it is missing."""
    try:
        return get_default_unit()
    except IndexError:
        return first_live(UnitPage)


def first_live(model):
    return model.objects.live().first()


def image_blocks(image):
    """Blocks that need an image, or none when the database has no images."""
    if not image:
        return []
    solo = {
        "image": image.id,
        "citation": "<p>Citation</p>",
        "caption": "<p>Caption for a solo image.</p>",
        "alt_text": "Solo image",
    }
    blocks = [{"type": "heading", "value": {"text": "Images", "level": "h2"}}]
    for alignment in ["fullwidth", "pull-left", "pull-right"]:
        blocks += [
            {
                "type": "image",
                "value": {
                    "image": image.id,
                    "title": f"Image block ({alignment})",
                    "citation": "Citation",
                    "caption": "Caption for an image block.",
                    "alt_text": f"Image block, {alignment}",
                    "alignment": alignment,
                    "source": LIBRARY,
                    "lightbox": False,
                },
            },
            {"type": "paragraph", "value": {"paragraph": TEXT}},
            {"type": "clear", "value": {}},
        ]
    blocks += [
        {"type": "solo_image", "value": solo},
        {"type": "duo_image", "value": {"image_one": solo, "image_two": solo}},
        {
            "type": "link_cards",
            "value": {
                "cards": [
                    {
                        "title": "Card with an image",
                        "description": "A sentence about what's there.",
                        "image": image.id,
                        "link_external": LIBRARY,
                    },
                    {
                        "title": "Card with an icon",
                        "icon": "book-open",
                        "link_external": LIBRARY,
                    },
                    {"title": "Card with neither", "link_external": LIBRARY},
                ]
            },
        },
    ]
    return blocks


def body(image, staff, snippet):
    blocks = [
        {"type": "table_of_contents", "value": {"title": "", "levels": "3"}},
        {"type": "paragraph", "value": {"paragraph": TEXT}},
        {"type": "heading", "value": {"text": "Heading 2", "level": "h2"}},
        {"type": "heading", "value": {"text": "Heading 3", "level": "h3"}},
        {"type": "heading", "value": {"text": "Heading 4", "level": "h4"}},
        {"type": "heading", "value": {"text": "Heading 5", "level": "h5"}},
        {
            "type": "columns_block",
            "value": [
                {
                    "type": "new_column",
                    "value": [
                        {"type": "text", "value": f"<p>Column {n}.</p>{TEXT}"},
                        {
                            "type": "buttons",
                            "value": {
                                "buttons": [
                                    {"text": f"Column {n}", "link_external": LIBRARY}
                                ],
                            },
                        },
                    ],
                }
                for n in range(1, 4)
            ],
        },
        {
            "type": "blockquote",
            "value": {"quote": "<p>A quote.</p>", "attribution": "Its author"},
        },
        {"type": "heading", "value": {"text": "Links", "level": "h2"}},
    ]
    for highlight, count in [(True, 3), (False, 1)]:
        blocks.append(
            {
                "type": "button_group",
                "value": {
                    "main_action": "last" if highlight else "",
                    "buttons": [
                        {"text": f"Button {n + 1}", "link_external": LIBRARY}
                        for n in range(count)
                    ],
                },
            }
        )
    blocks += [
        {
            "type": "link_cards",
            "value": {
                "cards": [
                    {
                        "title": "Card with a stored fa- icon name",
                        "icon": "fa-book",
                        "link_external": LIBRARY,
                    }
                ]
            },
        },
        {
            "type": "video_with_title",
            "value": {
                "url": "https://www.youtube.com/watch?v=jNQXAC9IVRw",
                "title": "Video with a title",
            },
        },
    ]
    blocks += image_blocks(image)
    blocks += [
        {"type": "heading", "value": {"text": "Layout and data", "level": "h2"}},
        {
            "type": "table",
            "value": {
                "data": [["Day", "Opens", "Closes"], ["Monday", "8am", "10pm"]],
                "first_row_is_table_header": True,
                "first_col_is_header": False,
                "table_caption": "Table block",
            },
        },
        {
            "type": "agenda_item",
            "value": {
                "start_time": "09:00",
                "end_time": "10:00",
                "session_title": "Agenda item",
                "event": [
                    {
                        "title": "Opening session",
                        "presenters": "A presenter",
                        "room_number": "Room 122",
                        "description": "<p>What the session covers.</p>",
                    }
                ],
            },
        },
        {"type": "code", "value": {"language": "html", "code": "<p>Code</p>"}},
        {
            "type": "mermaid",
            "value": {
                "source": "graph LR\n  A[Request] --> B[Pickup]",
                "description": "A request goes to pickup.",
                "title": "Mermaid diagram",
            },
        },
        {
            "type": "page_listing",
            "value": {"heading": "Page listing", "root_page": None, "depth": "1"},
        },
        {"type": "markdown", "value": "A **Markdown** block with a [link](/)."},
        {"type": "html", "value": "<p>A raw HTML block.</p>"},
        {"type": "anchor_target", "value": {"anchor_id_name": "anchor-target"}},
        {
            "type": "staff_listing",
            "value": {
                "staff_listing": [staff.id],
                "show_photos": True,
                "show_contact_info": True,
                "show_subject_specialties": True,
            },
        },
    ]
    if snippet:
        blocks.append({"type": "reusable_content", "value": {"content": snippet.id}})
    return blocks


def landing_blocks(image):
    """
    One section block in each layout and theme (#1123). Without an image,
    only the plain layouts, which need none.
    """
    buttons = {
        "main_action": "first",
        "buttons": [
            {"text": "Main action", "link_external": LIBRARY},
            {"text": "Second action", "link_external": LIBRARY},
        ],
    }
    variants = [("plain", "light"), ("plain", "dark")]
    if image:
        variants += [
            ("image", "light"),
            ("split-start", "light"),
            ("split-end", "dark"),
        ]
    blocks = [{"type": "heading", "value": {"text": "Sections", "level": "h2"}}]
    for layout, theme in variants:
        blocks.append(
            {
                "type": "section",
                "value": {
                    "layout": layout,
                    "theme": theme,
                    "image": image.id if image and layout != "plain" else None,
                    "image_alt": "",
                    "heading": f"Section: {layout}, {theme}",
                    "text": "<p>A sentence or two that says why to act, with "
                    "<a href='https://www.lib.uchicago.edu/'>a link</a>.</p>",
                    "buttons": buttons,
                },
            }
        )
    cards = [
        {
            "title": f"Card {n}",
            "description": "A sentence about what's there.",
            "image": image.id if image and n == 1 else None,
            "icon": "" if image and n == 1 else "book-open",
            "link_external": LIBRARY,
        }
        for n in range(1, 4)
    ]
    blocks.append({"type": "link_cards", "value": {"cards": cards}})
    blocks.append(
        {
            "type": "columns_block",
            "value": [
                {
                    "type": "new_column",
                    "value": [
                        {"type": "text", "value": f"<h3>Column {n}</h3>{TEXT}"},
                        {
                            "type": "buttons",
                            "value": {
                                "buttons": [{"text": "Act", "link_external": LIBRARY}]
                            },
                        },
                    ],
                }
                for n in range(1, 4)
            ],
        }
    )
    return blocks


class Command(BaseCommand):
    help = (
        "Create or update a draft standard page with every widget and block, "
        "for checking templates. Never publishes."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--parent",
            type=int,
            help="Id of the parent page. Defaults to the default site's root page.",
        )
        parser.add_argument(
            "--owner",
            help=(
                "CNetID of the staff member the page belongs to. Required "
                "outside development; defaults there to the first staff page."
            ),
        )

    def handle(self, *args, **options):
        staff = self.get_owner(options["owner"])
        parent = self.get_parent(options["parent"])
        image = get_image_model().objects.first()
        snippet = ReusableContent.objects.first()

        page = StandardPage.objects.child_of(parent).filter(
            slug=SLUG
        ).first() or StandardPage(slug=SLUG, live=False)
        created = page.pk is None
        if page.live:
            raise CommandError(
                f"{page.url_path} is published. Unpublish it first: this "
                "command only saves drafts."
            )

        self.fill(page, image, staff, snippet)
        self.save_draft(parent, page, created)

        # A second page with no sidebar, where sections span the viewport.
        wide = StandardPage.objects.child_of(parent).filter(
            slug=FULL_WIDTH_SLUG
        ).first() or StandardPage(slug=FULL_WIDTH_SLUG, live=False)
        if wide.live:
            raise CommandError(f"{wide.url_path} is published. Unpublish it first.")
        wide_created = wide.pk is None
        wide.title = "Template test page (full width)"
        wide.show_in_menus = False
        wide.exclude_from_search_engines = True
        wide.search_description = "The landing page blocks on a page with no sidebar."
        wide.unit = default_unit()
        wide.page_maintainer = wide.editor = wide.content_specialist = staff
        wide.body = [{"type": "paragraph", "value": {"paragraph": TEXT}}] + (
            landing_blocks(image)
        )
        self.save_draft(parent, wide, wide_created)
        self.stdout.write(f"Owner: {staff.title} ({staff.cnetid}).")
        for name, found in [
            ("image", image),
            ("reusable content", snippet),
        ]:
            if not found:
                self.stdout.write(
                    f"No {name} in the database: its blocks are left out."
                )

    def save_draft(self, parent, page, created):
        if created:
            parent.add_child(instance=page)
        page.save_revision(log_action=True)
        self.stdout.write(
            f"{'Created' if created else 'Updated'} draft page {page.id}: "
            f"preview it at /admin/pages/{page.id}/view_draft/"
        )

    def get_owner(self, cnetid):
        if cnetid:
            owner = StaffPage.objects.live().filter(cnetid=cnetid).first()
            if not owner:
                raise CommandError(f"No live staff page with the CNetID {cnetid}.")
            return owner
        if not settings.DEBUG:
            raise CommandError(
                "Pass --owner CNETID: outside development the page must belong "
                "to whoever runs this, not to the first staff member found."
            )
        owner = first_live(StaffPage)
        if not owner:
            raise CommandError("No live staff page to own the page. Pass --owner.")
        return owner

    def get_parent(self, parent_id):
        if parent_id:
            try:
                return Page.objects.get(id=parent_id)
            except Page.DoesNotExist:
                raise CommandError(f"No page with id {parent_id}.")
        site = Site.objects.filter(is_default_site=True).first()
        if not site:
            raise CommandError("No default site. Pass --parent.")
        return site.root_page

    def fill(self, page, image, staff, snippet):
        page.title = "Template test page"
        page.show_in_menus = False
        page.exclude_from_search_engines = True
        page.search_description = "Every widget and block, for checking templates."
        page.unit = default_unit()
        page.page_maintainer = page.editor = page.content_specialist = staff

        page.body = body(image, staff, snippet) + landing_blocks(image)

        # Banner. The carousel is no longer shown (#1114): clear old items.
        if image:
            page.banner_image = image
            page.banner_title = "Banner title"
        page.carousel_items = []

        # Left section navigation
        page.show_sidebar = True

        # Search widget (standard_page.html, not the base)
        page.enable_search_widget = True

        # Right sidebar
        page.quicklinks_title = "Quick links"
        page.quicklinks = "<ul><li><a href='/'>A quick link</a></li></ul>"
        page.view_more_link = LIBRARY
        page.view_more_link_label = "View more"
        page.change_to_callout = True
        page.display_hours_in_right_sidebar = True
        page.widget_title = "Icon links"
        page.icon_link_items = [
            StandardPageIconLinkItem(icon=icon, link_label=label, link_external=LIBRARY)
            for icon, label in [
                ("fa-book", "Books"),
                ("fa-print", "Printing"),
                ("fa-exclamation-triangle", "An old Font Awesome name"),
            ]
        ]
        page.more_icons_link = LIBRARY
        page.more_icons_link_label = "More icon links"
        page.enable_find_spaces = True
        page.book_a_room_link = "https://rooms.lib.uchicago.edu/"
        page.events_feed_url = "https://events.uchicago.edu/"
        collection = first_live(CollectionPage)
        page.featured_pages = (
            [{"type": "page", "value": collection.id}] if collection else []
        )
        page.twitter_page = "https://twitter.com/UChicagoLibrary"
        page.facebook_page = "https://www.facebook.com/UChicagoLibrary"
        page.instagram_page = "https://www.instagram.com/uchicagolibrary/"
        page.youtube_page = "https://www.youtube.com/user/UChicagoLibrary"
        page.blog_page = LIBRARY + "about/news/"
        page.hashtag = "#UChicagoLibrary"
        page.hashtag_page = "https://twitter.com/hashtag/UChicagoLibrary"
        page.reusable_content = (
            [StandardPageSidebarReusableContent(content=snippet)] if snippet else []
        )

        # Below the content
        page.rich_text_heading = "Rich text widget"
        page.rich_text = TEXT
        page.rich_text_link_text = "View all"
        page.rich_text_external_link = LIBRARY
        page.news_feed_source = "library_kiosk"
        page.expert_link = (
            "/about/directory/?view=staff&subject=All+Subject+Specialists"
        )
        page.featured_library_expert_fallback = [
            {
                "type": "person",
                "value": {
                    "library_expert": staff.id,
                    "libguides": [
                        {
                            "link_text": "A research guide",
                            "link_external": "https://guides.lib.uchicago.edu/",
                            "link_page": None,
                        }
                    ],
                },
            }
        ]
