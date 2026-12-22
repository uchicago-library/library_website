"""
Recompose five landing pages with the redesign's blocks (#1109), so the
departmental review on the test server sees them as engaging pages rather
than old content in new styling: the home page, the Center for Digital
Scholarship, Support the Library, the Special Collections Research Center
and the East Asian Collection.

Meant for the test server, which holds a copy of production. The text comes
from the live pages (December 2026), tightened; owners should rewrite it.
Pages are found by their path on the default site, links by path too
(falling back to the production address), and images are the page's own:
its banner image or an image already in its body. Sections without an image
use the plain layout. The home page features its newest collection and
exhibit in the featured widgets rather than its body
(review rounds 16 and 17), and has no rich text widget (round 26).

Each page gets a new revision, so its earlier content stays in its history
(Wagtail: History › Revisions › Review this version, or Replace current
draft). Without --publish the revisions are drafts; preview them from the
admin. Without --page, all five.

    ./manage.py make_landing_pages --dry-run
    ./manage.py make_landing_pages [--page home|cds|support|scrc|eastasia] [--publish]
"""

import json

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db.models import F
from wagtail.models import Page, Site

from base.streams import walk_blocks

PRODUCTION = "https://www.lib.uchicago.edu"

PAGES = {
    "home": "/",
    "cds": "/research/scholar/",
    "support": "/about/thelibrary/supportus/",
    "scrc": "/scrc/",
    "eastasia": "/about/directory/departments/eastasia/",
}


class Builder:
    """Finds pages and images on this database and writes block values."""

    def __init__(self, site):
        self.site = site
        self.root_path = site.root_page.url_path
        self.card_images = {}

    @staticmethod
    def link_key(link_page=None, link_external=""):
        """A link's identity: its page id, else its address without the host."""
        if link_page:
            return ("page", int(link_page))
        if link_external:
            path = link_external.split("://", 1)[-1]
            path = "/" + path.split("/", 1)[1] if "/" in path else "/"
            return ("url", path.rstrip("/") or "/")
        return None

    def learn_card_images(self, page):
        """
        The images the page's linked images and link cards had, by link,
        from its current body and every revision, newest first (review
        round 22): a card this command writes takes the image of an old one
        that linked to the same place, so the page keeps its pictures.
        """
        self.card_images = {}

        def walk(value):
            if isinstance(value, dict):
                image = value.get("image")
                key = self.link_key(
                    value.get("link_page"), value.get("link_external") or ""
                )
                if isinstance(image, int) and key and key not in self.card_images:
                    self.card_images[key] = image
                for child in value.values():
                    walk(child)
            elif isinstance(value, list):
                for child in value:
                    walk(child)

        walk(list(page.body.raw_data) if page.body else [])
        for revision in page.revisions.order_by("-created_at"):
            body = revision.content.get("body")
            if isinstance(body, str):
                try:
                    body = json.loads(body)
                except ValueError:
                    continue
            walk(body)

    def page(self, path):
        """The live page at a path on the default site, or None."""
        url_path = self.root_path + path.lstrip("/")
        return Page.objects.live().filter(url_path=url_path).first()

    def target(self, where):
        """Link fields for a path on the site or a full address."""
        found = None if where.startswith("http") else self.page(where.split("?")[0])
        if found and "?" not in where:
            return {"link_page": found.id, "link_external": "", "link_document": None}
        url = where if where.startswith("http") else PRODUCTION + where
        return {"link_page": None, "link_external": url, "link_document": None}

    def button(self, text, where):
        return dict(text=text, **self.target(where))

    def buttons(self, *pairs, main="first"):
        return {
            "main_action": main,
            "buttons": [self.button(text, where) for text, where in pairs],
        }

    def card(self, title, where, description="", icon=""):
        target = self.target(where)
        # The old card's image for the same link, by page or by path, if it
        # had one; the icon shows only without an image.
        keys = [
            self.link_key(target["link_page"], target["link_external"]),
            (
                self.link_key(link_external=PRODUCTION + where.split("?")[0])
                if where.startswith("/")
                else None
            ),
        ]
        image = next((self.card_images[k] for k in keys if k in self.card_images), None)
        return dict(
            title=title,
            description=description,
            image=image,
            icon=icon,
            **target,
        )

    @staticmethod
    def section(heading, text, buttons, image=None, layout="image", theme="dark"):
        return {
            "type": "section",
            "value": {
                "layout": layout if image else "plain",
                "theme": theme,
                "image": image,
                "image_alt": "",
                "heading": heading,
                "text": text,
                "buttons": buttons,
            },
        }

    @staticmethod
    def paragraph(html):
        return {"type": "paragraph", "value": {"paragraph": html}}

    @staticmethod
    def heading(text, level="h2"):
        return {"type": "heading", "value": {"text": text, "level": level}}

    @staticmethod
    def cards(*cards):
        return {"type": "link_cards", "value": {"cards": list(cards)}}

    @staticmethod
    def own_images(page):
        """Image ids the page already uses: banner first, then its body."""
        ids = []
        if getattr(page, "banner_image_id", None):
            ids.append(page.banner_image_id)
        for child in getattr(page, "body", None) or ():
            for _, value in walk_blocks(child.block, child.value):
                image = getattr(value, "get", lambda k: None)("image")
                image_id = getattr(image, "id", None)
                if image_id and image_id not in ids:
                    ids.append(image_id)
        return ids


# The featured library expert, restored from the page's history if a run of
# this command before review round 16 cleared it.
EXPERT_FIELDS = [
    "featured_library_expert_fallback",
    "featured_library_experts",
    "expert_link",
]


def restore_from_history(page, fields, filled):
    """
    If the field named filled is empty on the page, copy fields from the
    newest revision where it isn't. Returns whether anything was restored.
    """
    if getattr(page, filled) and str(getattr(page, filled)) not in ("", "[]"):
        return False
    for revision in page.revisions.order_by("-created_at", "-id"):
        content = revision.content or {}
        if content.get(filled) in (None, "", "[]", []):
            continue
        for field in fields:
            if field in content:
                setattr(page, field, content[field])
        return True
    return False


def home(b, page):
    """
    The Minimalist home page mockup, as composed on dev in round 10, with
    the widgets of review rounds 16 and 17: the newest collection and exhibit
    as featured sections, and the expert and a research guide side by side.
    No rich text widget (production's "Explore Research Guides"; review
    round 26): it's emptied if the page has one, and stays in the page's
    history. No reusable content in the sidebar.
    """
    from lib_collections.models import CollectionPage, ExhibitPage
    from public.models import StandardPageIconLinkItem
    from searchable_content.models import LibGuidesSearchableContent

    exhibit = (
        ExhibitPage.objects.live()
        .exclude(thumbnail=None)
        .order_by(F("exhibit_open_date").desc(nulls_last=True), "-first_published_at")
        .first()
    )
    collection = (
        CollectionPage.objects.live()
        .exclude(thumbnail=None)
        .order_by("-first_published_at")
        .first()
    )
    featured = [p for p in (collection, exhibit) if p]
    page.body = json.dumps([])
    page.collection_page = collection
    page.exhibit_page = exhibit
    removed = "rich text widget" if page.has_richtext_widget else ""
    page.rich_text_heading = ""
    page.rich_text = ""
    page.rich_text_link = None
    page.rich_text_external_link = ""
    page.rich_text_link_text = ""
    restored = []
    if restore_from_history(page, EXPERT_FIELDS, "featured_library_expert_fallback"):
        restored.append("expert")

    guide = (
        LibGuidesSearchableContent.objects.exclude(description="")
        .order_by("-datestamp")
        .first()
    )
    if guide:
        description = guide.description.strip()
        if len(description) > 200:
            description = description[:197].rsplit(" ", 1)[0] + "…"
        page.featured_subject_guides = json.dumps(
            [
                {
                    "type": "guide",
                    "value": {
                        "title": guide.title[:120],
                        "url": guide.url,
                        "description": description,
                        "image": None,
                        "start_date": None,
                        "end_date": None,
                    },
                }
            ]
        )

    page.quicklinks_title = "Quicklinks"
    page.enable_find_spaces = False
    page.widget_title = "Popular resources"
    ask = b.page("/research/help/ask-librarian/")
    page.icon_link_items = [
        StandardPageIconLinkItem(
            icon="fa-comments",
            link_label="Ask us anything",
            link_page_id=ask.id if ask else None,
            link_external="" if ask else PRODUCTION + "/research/help/ask-librarian/",
        ),
        StandardPageIconLinkItem(
            icon="fa-door-open",
            link_label="Book a room",
            link_external="https://rooms.lib.uchicago.edu/",
        ),
        StandardPageIconLinkItem(
            icon="fa-book-open",
            link_label="Research guides",
            link_external="https://guides.lib.uchicago.edu/",
        ),
    ]
    page.reusable_content = []
    return (
        f"featured: {', '.join(p.title for p in featured) or 'none found'}; "
        f"guide: {guide.title if guide else 'none found'}; "
        f"restored: {', '.join(restored) or 'nothing needed'}; "
        f"removed: {removed or 'nothing needed'}"
    )


def cds(b, page):
    images = b.own_images(page)
    s = "/research/scholar/our-services/"
    page.body = json.dumps(
        [
            b.paragraph(
                "<p>The Center for Digital Scholarship is a hub for digital "
                "methods in research and learning. We offer consultations and "
                "services for digital projects, data and sharing your research, "
                "and connect scholars and students with resources across the "
                "Library and campus.</p>"
            ),
            b.heading("What we can help with"),
            b.cards(
                b.card(
                    "Data Management & Analysis",
                    s + "data-management-analysis/",
                    "Plan, organise, analyse and share research data.",
                    "chart-column",
                ),
                b.card(
                    "Digital Projects & Exhibits",
                    s + "digital-projects-exhibitions/",
                    "Build a website, collection or exhibit for your research.",
                    "display",
                ),
                b.card(
                    "GIS & Mapping",
                    s + "gis-mapping/",
                    "Map, visualise and analyse places and spatial data.",
                    "map-location-dot",
                ),
                b.card(
                    "UChicago Knowledge Repository",
                    s + "preserve-research-knowledgeuchicago-repository/",
                    "Preserve your work and make it openly available.",
                    "box-archive",
                ),
                b.card(
                    "Publishing, Copyright & Open Access",
                    s + "research-sharing/",
                    "Publish openly and understand your rights as an author.",
                    "book-open",
                ),
                b.card(
                    "Dissertations",
                    "/research/scholar/phd/",
                    "Formatting, submission and deposit, with the Dissertation "
                    "Office.",
                    "graduation-cap",
                ),
            ),
            b.section(
                "Have a digital project in mind?",
                "<p>Tell us about it. We'll meet with you to talk through "
                "methods, tools and the support available.</p>",
                b.buttons(
                    (
                        "Request help with a project",
                        "/research/scholar/request-help-digital-scholarship-project/",
                    ),
                    ("Contact us", "/research/scholar/contact-cds/"),
                ),
                image=images[0] if images else None,
                layout="split-end",
            ),
            {
                "type": "columns_block",
                "value": [
                    column(
                        b,
                        "Visit the Center",
                        "Find us, our hours and the equipment you can use.",
                        ("Visit us", "/research/scholar/visit-cds/"),
                    ),
                    column(
                        b,
                        "Our projects",
                        "See what scholars and students have built with us.",
                        ("Browse projects", "/research/scholar/cds-projects/"),
                    ),
                    column(
                        b,
                        "About us",
                        "Who we are and how we work with departments.",
                        ("About the Center", "/research/scholar/about-us/"),
                    ),
                ],
            },
        ]
    )
    return f"{len(images)} image(s) of its own"


def column(b, heading, text, button):
    return {
        "type": "new_column",
        "value": [
            {"type": "text", "value": f"<h3>{heading}</h3><p>{text}</p>"},
            {
                "type": "buttons",
                "value": {"buttons": [b.button(*button)]},
            },
        ],
    }


def support(b, page):
    images = b.own_images(page)
    s = "/about/thelibrary/supportus/"
    give = (
        "https://givetoday.uchicago.edu/campaigns/83865/donations/new"
        "?designation=Library+Annual+Fund"
    )
    page.body = json.dumps(
        [
            b.paragraph(
                "<p>The Library is the heart of the University: an effective, "
                "inclusive and sustainable home for knowledge that responds to "
                "the changing needs of scholars, students and the world. With "
                "your support, we can:</p>"
                "<ul><li>bring our digital collections and research to your "
                "fingertips through UChicagoNode and digitization;</li>"
                "<li>enrich teaching and learning with programs, spaces and "
                "support for students in every discipline;</li>"
                "<li>preserve rare and unique collections for present and future "
                "generations;</li>"
                "<li>bring the Library to the world through public programs, "
                "exhibitions and outreach, for more than 1.2 million visits a "
                "year.</li></ul>"
            ),
            b.section(
                "Make a gift today",
                "<p>Every gift to the Library Annual Fund strengthens access, "
                "expertise and preservation across the University.</p>",
                b.buttons(("Give now", give), ("Ways to give", s + "how-to-give/")),
                image=images[0] if images else None,
            ),
            b.heading("Get involved"),
            b.cards(
                b.card(
                    "Fundraising Priorities",
                    s + "fundraising-priorities/",
                    "The projects your gift can support.",
                    "bullseye",
                ),
                b.card(
                    "The Library Society",
                    s + "libsoc/",
                    "Events and programs for friends of the Library.",
                    "people-group",
                ),
                b.card(
                    "Library Council",
                    s + "library-council/",
                    "The advisory council that champions the Library.",
                    "landmark",
                ),
                b.card(
                    "Choose Your Own Library Adventure",
                    s + "choose-your-own-library-adventure/",
                    "Find the part of the Library that matters most to you.",
                    "compass",
                ),
                b.card(
                    "How to Give",
                    s + "how-to-give/",
                    "Gifts of cash, stock, estates and collections.",
                    "hand-holding-heart",
                ),
                b.card(
                    "Contact us",
                    s + "contact/",
                    "Talk with our development team.",
                    "envelope",
                ),
            ),
            {
                "type": "blockquote",
                "value": {
                    "quote": "<p>Let knowledge grow from more to more; and so be "
                    "human life enriched.</p>",
                    "attribution": "The University of Chicago's motto",
                },
            },
        ]
    )
    return f"{len(images)} image(s) of its own"


def scrc(b, page):
    images = b.own_images(page)
    page.body = json.dumps(
        [
            b.paragraph(
                "<p>The Hanna Holborn Gray Special Collections Research Center "
                "holds the Library's rare books, manuscripts and the University "
                "Archives. Our collections are open to all researchers; members "
                "of the public need an appointment.</p>"
            ),
            {
                "type": "button_group",
                "value": b.buttons(
                    ("Plan your visit", "/scrc/visiting/"),
                    ("Search finding aids", "/scrc/finding-aids/"),
                    (
                        "My SCRC account",
                        "https://forms2.lib.uchicago.edu/lib/aon/aeon.php",
                    ),
                ),
            },
            b.heading("Explore the collections"),
            b.cards(
                b.card(
                    "Rare Books",
                    "/scrc/rarebooks/",
                    "Early printing, fine bindings and rare editions.",
                    "book",
                ),
                b.card(
                    "Manuscripts",
                    "/scrc/manuscript/",
                    "Personal papers and the records of organisations.",
                    "feather-pointed",
                ),
                b.card(
                    "University Archives",
                    "/scrc/archives/",
                    "The history of the University of Chicago.",
                    "building-columns",
                ),
                b.card(
                    "Digital Resources",
                    "/scrc/digital/",
                    "Digitized collections you can use online.",
                    "laptop",
                ),
                b.card(
                    "Exhibits",
                    "/scrc/exhibits/",
                    "Current, upcoming and online exhibitions.",
                    "image",
                ),
                b.card(
                    "About the Center",
                    "/scrc/about/",
                    "Our history, staff and policies.",
                    "circle-info",
                ),
            ),
            b.section(
                "Teach with special collections",
                "<p>Bring your class to work with rare books, manuscripts and "
                "archives, in a session planned with our staff.</p>",
                b.buttons(
                    ("Request a class", "/scrc/visiting/teaching/request-instruction/"),
                    ("Contact us", "/scrc/visiting/contact/"),
                ),
                image=images[0] if images else None,
                layout="split-start",
                theme="light",
            ),
        ]
    )
    return f"{len(images)} image(s) of its own"


def eastasia(b, page):
    images = b.own_images(page)
    e = "/about/directory/departments/eastasia/"
    page.body = json.dumps(
        [
            b.paragraph(
                "<p>The East Asian Collection holds the Library's materials in "
                "Chinese, Japanese and Korean, and supports research and teaching "
                "on East Asia across the University.</p>"
            ),
            b.heading("Collections by area"),
            b.cards(
                b.card(
                    "Chinese Studies",
                    e + "chinese-studies/",
                    "Resources, guides and the subject librarian.",
                    "book-open",
                ),
                b.card(
                    "Japanese Studies",
                    e + "japanese-studies/",
                    "Resources, guides and the subject librarian.",
                    "book-open",
                ),
                b.card(
                    "Korean Studies",
                    e + "korean-studies/",
                    "Resources, guides and the subject librarian.",
                    "book-open",
                ),
            ),
            b.section(
                "Finding East Asian materials",
                "<p>Where the collection is shelved in Regenstein, and who to "
                "ask for help.</p>",
                b.buttons(
                    ("Locations of materials", e + "locations/"),
                    ("Staff directory", e + "staff-directory/"),
                ),
                image=images[0] if images else None,
                layout="split-end",
                theme="light",
            ),
        ]
    )
    return f"{len(images)} image(s) of its own"


BUILDERS = {
    "home": home,
    "cds": cds,
    "support": support,
    "scrc": scrc,
    "eastasia": eastasia,
}


class Command(BaseCommand):
    help = "Recompose five landing pages with the redesign's blocks (#1109)."

    def add_arguments(self, parser):
        parser.add_argument("--page", choices=list(PAGES), action="append")
        parser.add_argument(
            "--publish",
            action="store_true",
            help="Publish the new revisions. Without it they're drafts.",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Only say which pages would change.",
        )

    def handle(self, *args, **options):
        site = Site.objects.get(is_default_site=True)
        b = Builder(site)
        user = get_user_model().objects.filter(is_superuser=True).order_by("id").first()
        for key in options["page"] or list(PAGES):
            found = b.page(PAGES[key])
            if found is None:
                self.stdout.write(f"{key}: no live page at {PAGES[key]}; skipped.")
                continue
            page = found.specific
            if not hasattr(page, "body"):
                raise CommandError(f"{key}: {type(page).__name__} has no body.")
            if options["dry_run"]:
                self.stdout.write(
                    f"{key}: would recompose {type(page).__name__} {page.id} "
                    f"{page.title!r}."
                )
                continue
            if page.latest_revision_id is None:
                # Keep the current content in the history first.
                found.specific.save_revision(user=user, log_action=False)
                page.refresh_from_db()
            previous = page.latest_revision_id
            b.learn_card_images(page)
            note = BUILDERS[key](b, page)
            # Validate the body as the editor would, before saving.
            page.body.stream_block.clean(page.body)
            revision = page.save_revision(user=user, log_action=True)
            if options["publish"]:
                revision.publish(user=user)
            self.stdout.write(
                f"{key}: {page.title!r} ({page.id}) "
                f"{'published' if options['publish'] else 'draft'} revision "
                f"{revision.id}, previous {previous}; {note}."
            )
