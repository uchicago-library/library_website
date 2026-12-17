import logging
import os
import re
import urllib
import uuid
from datetime import datetime
from functools import cached_property

import pandas as pd
from django import forms
from django.apps import apps
from django.conf.global_settings import LANGUAGES
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator, RegexValidator
from django.db import models
from django.forms.utils import ErrorList
from django.utils import translation
from django.utils.html import escape, strip_tags
from django.utils.safestring import mark_safe
from localflavor.us.models import USStateField
from localflavor.us.us_states import STATE_CHOICES
from pygments import highlight
from pygments.formatters import get_formatter_by_name
from pygments.lexers import get_lexer_by_name
from unidecode import unidecode
from wagtail.admin.panels import (
    FieldPanel,
    HelpPanel,
    MultiFieldPanel,
    ObjectList,
    PageChooserPanel,
    Panel,
    TabbedInterface,
)
from wagtail.admin.staticfiles import versioned_static
from wagtail.api import APIField
from wagtail.blocks import (
    BooleanBlock,
    CharBlock,
    ChoiceBlock,
    ChooserBlock,
    FieldBlock,
    ListBlock,
    PageChooserBlock,
    RawHTMLBlock,
    RichTextBlock,
    StreamBlock,
    StructBlock,
    TextBlock,
    TimeBlock,
    URLBlock,
)
from wagtail.blocks.stream_block import StreamBlockAdapter
from wagtail.blocks.struct_block import StructBlockAdapter, StructBlockValidationError
from wagtail.contrib.table_block.blocks import TableBlock
from wagtail.documents.blocks import DocumentChooserBlock
from wagtail.embeds import embeds
from wagtail.embeds.exceptions import EmbedException
from wagtail.fields import RichTextField, StreamField
from wagtail.images.blocks import ImageChooserBlock
from wagtail.models import Page, Site
from wagtail.search import index
from wagtail.snippets.blocks import SnippetChooserBlock
from wagtail.telepath import register as register_telepath
from wagtailmarkdown.blocks import MarkdownBlock
from wagtailmedia.blocks import AbstractMediaChooserBlock
from wagtailmedia.models import ALLOWED_EXTENSIONS_THUMBNAIL, AbstractMedia
from wagtailmedia.settings import wagtailmedia_settings

from alerts.utils import get_alert
from ask_a_librarian.utils import get_unit_chat_link
from base.page_forms import PageOwnersPageForm
from base.utils import get_hours_and_location
from library_website.settings import (
    BASE_DIR,
    CGI_MAIL_SERVICE,
    HOURS_PAGE,
    ITEM_SERVLET,
    LIBCAL_IID,
    MEDIA_URL,
    PHONE_ERROR_MSG,
    PHONE_FORMAT,
    POSTAL_CODE_ERROR_MSG,
    POSTAL_CODE_FORMAT,
    ROOT_UNIT,
    SPRINGSHARE_PRIVACY_POLICY,
)
from units.utils import get_default_unit

# Helper functions and constants
BUTTON_CHOICES = (
    ("btn-primary", "Primary"),
    ("btn-default", "Secondary"),
    ("btn-reserve", "Reservation"),
)

NEWS_CHOICES = (
    ("", "--------"),
    ("library_kiosk", "Library"),
    ("law_kiosk", "Law"),
    ("sciences_kiosk", "Sciences"),
    ("scrc_kiosk", "SCRC"),
    ("cds_kiosk", "CDS"),
)

# Friendly names that need "an" instead of "a"
UNFRIENDLY_ARTICLES = set(["SSA"])

ENGLISH = "en"
LANG_DROP = sorted([lang for lang in LANGUAGES if len(lang[0]) < 3], key=lambda a: a[1])


def base36encode(number, alphabet="0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"):
    """Converts an integer to a base36 string."""
    if not isinstance(number, int):
        raise TypeError("number must be an integer")

    base36 = ""
    sign = ""

    if number < 0:
        sign = "-"
        number = -number

    if 0 <= number < len(alphabet):
        return sign + alphabet[number]

    while number != 0:
        number, i = divmod(number, len(alphabet))
        base36 = alphabet[i] + base36

    return sign + base36


def base36decode(number):
    return int(number, 36)


# e.g. path "00010002" returns "000100020004", when "000100020003" is the highest path number that currently exists.


def get_available_path_under(path):
    child_pages = filter(
        lambda p: p.path.startswith(path) and len(p.path) == len(path) + 4,
        apps.get_model("wagtailcore.Page").objects.all(),
    )
    child_paths = sorted(map(lambda c: c.path, child_pages))
    if child_paths:
        # strip off leading zeros from base 36 number: returns something like "Z"
        p = child_paths.pop()[-4:].lstrip("0")
        # turn it into an integer and add one to it.
        p = base36decode(p) + 1
        # turn it back to base 36 and pad the string with zeros so it's four characters long.
        p = base36encode(p).zfill(4)
        return "%s%s" % (path, p)
    else:
        return "%s0001" % path


def make_slug(s):
    s = unidecode(s)
    s = s.lower()
    s = " ".join(s.split())  # replace multiple spaces with a single space.
    s = s.strip()
    s = s.replace(".", "")
    s = s.replace(",", "")
    s = s.replace("'", "")
    s = s.replace("(", "")
    s = s.replace(")", "")
    s = s.replace("&", "and")
    s = s.replace(" ", "-")
    s = s.replace("---", "-")
    return s


def get_breadcrumbs(page):
    breadcrumbs = list(
        map(lambda p: {"title": p.title, "url": p.url}, page.get_ancestors(True))
    )
    # hack to remove the default root page.
    breadcrumbs.pop(0)
    return breadcrumbs


def recursively_add_children(page, current_site):
    """
    Recursively add child pages to a data structure
    that is a list of dictionaries. Used to create
    a sitemap like index on pages.

    Args:
        page: object.

        current_site: site object
    """
    return {
        "title": page.title,
        "url": page.relative_url(current_site),
        "children": list(
            map(
                lambda p: recursively_add_children(p, current_site),
                page.get_children().live(),
            )
        ),
    }


def get_index_html(currentlevel):
    """
    Generate html for a sitemap like index listing
    of child pages.

    Args:
        currentlevel: list of dictionaries containing
        page information.

    Returns:
        html, string
    """
    if not currentlevel:
        return ""
    else:
        return (
            "<ul class='index-list'>"
            + "".join(
                list(
                    map(
                        lambda n: "<li><a href='"
                        + n["url"]
                        + "'>"
                        + n["title"]
                        + "</a>"
                        + get_index_html(n["children"])
                        + "</li>",
                        currentlevel,
                    )
                )
            )
            + "</ul>"
        )


# The deepest a Page Listing block is ever allowed to go. This keeps the
# single descendant query bounded no matter how large the section is.
PAGE_LISTING_MAX_DEPTH = 3


def build_page_listing(root, levels, request=None):
    """
    Build a nested listing of the pages under a section.

    Descendants are fetched with a single query and assembled into a tree
    in Python. Pages that are left out of the listing take their own
    descendants with them, so hiding a page hides the branch below it.

    Args:
        root: Page object, the section to list pages from.

        levels: integer, how many levels of child pages to include.
        Clamped to PAGE_LISTING_MAX_DEPTH.

        request: HttpRequest object or None, used to build page urls.

    Returns:
        A list of dictionaries with title, url, and children keys,
        in page explorer order.
    """
    try:
        levels = int(levels)
    except (TypeError, ValueError):
        levels = 1
    levels = max(1, min(levels, PAGE_LISTING_MAX_DEPTH))

    descendants = (
        root.get_descendants().live().in_menu().filter(depth__lte=root.depth + levels)
    )

    listing = []
    nodes = {}
    # Descendants come back in path order, so a page is always seen after
    # its parent and can be attached to it as we go.
    for page in descendants:
        url = page.get_url(request=request)
        if not url:
            continue
        node = {"title": page.title, "url": url, "children": []}
        parent_path = page.path[: -Page.steplen]
        if parent_path == root.path:
            listing.append(node)
        elif parent_path in nodes:
            nodes[parent_path]["children"].append(node)
        else:
            continue
        nodes[page.path] = node

    return listing


def is_public_page(page):
    """
    Determine whether a page belongs to the public site.

    Public content types extend PublicBasePage. Loop, our staff intranet,
    extends BasePage directly.

    Args:
        page: Page object.

    Returns:
        boolean
    """
    specific_class = page.specific_class
    return specific_class is not None and issubclass(specific_class, PublicBasePage)


def get_loop_page_listing_roots(page):
    """
    Find the Loop sections that a page's Page Listing blocks point at.

    Loop page titles shouldn't show up on the public site, so public
    pages are not allowed to list a section of the intranet.

    Args:
        page: Page object.

    Returns:
        A dictionary keyed by streamfield name, where each value is a
        list of the Loop pages chosen in that field. Empty when the page
        has no Page Listing blocks rooted on Loop.
    """
    roots = {}
    for field in page._meta.fields:
        if not isinstance(field, StreamField):
            continue
        value = getattr(page, field.name, None)
        if not value:
            continue
        loop_roots = [
            block.value["root_page"]
            for block in value
            if block.block_type == "page_listing"
            and block.value.get("root_page")
            and not is_public_page(block.value["root_page"])
        ]
        if loop_roots:
            roots[field.name] = loop_roots

    return roots


# Abstract classes
class Address(models.Model):
    """
    Reusable address fields.
    """

    address_1 = models.CharField(max_length=255, blank=True)
    address_2 = models.CharField(max_length=255, blank=True)
    city = models.CharField(max_length=255, blank=True)
    state = USStateField(choices=STATE_CHOICES, default="IL")
    country = models.CharField(max_length=255, blank=True)
    postal_code_regex = RegexValidator(
        regex=POSTAL_CODE_FORMAT, message=POSTAL_CODE_ERROR_MSG
    )
    postal_code = models.CharField(
        validators=[postal_code_regex], max_length=5, blank=True
    )

    content_panels = [
        MultiFieldPanel(
            [
                FieldPanel("address_1"),
                FieldPanel("address_2"),
                FieldPanel("city"),
                FieldPanel("state"),
                FieldPanel("postal_code"),
            ],
            heading="Address",
        ),
    ]

    class Meta:
        abstract = True


class Email(models.Model):
    """
    Reusable email address.
    """

    email_label = models.CharField(max_length=254, blank=True)
    email = models.EmailField(max_length=254, blank=True)

    panels = [
        MultiFieldPanel(
            [
                FieldPanel("email_label"),
                FieldPanel("email"),
            ],
            heading="Email",
        ),
    ]

    class Meta:
        abstract = True


class PhoneNumber(models.Model):
    """
    Abstract phone number type.
    """

    phone_label = models.CharField(max_length=254, blank=True)
    phone_regex = RegexValidator(regex=PHONE_FORMAT, message=PHONE_ERROR_MSG)
    phone_number = models.CharField(validators=[phone_regex], max_length=12, blank=True)

    panels = [
        MultiFieldPanel(
            [
                FieldPanel("phone_label"),
                FieldPanel("phone_number"),
            ],
            heading="Phone Number",
        ),
    ]

    class Meta:
        abstract = True


class FaxNumber(models.Model):
    """
    Abstract phone number type.
    """

    phone_regex = RegexValidator(regex=PHONE_FORMAT, message=PHONE_ERROR_MSG)
    fax_number = models.CharField(validators=[phone_regex], max_length=12, blank=True)

    panels = [
        FieldPanel("fax_number"),
    ]

    class Meta:
        abstract = True


class LinkFields(models.Model):
    """
    Reusable abstract class for general links.
    """

    link_external = models.URLField("External link", blank=True)
    link_page = models.ForeignKey(
        "wagtailcore.Page",
        null=True,
        blank=True,
        related_name="+",
        on_delete=models.SET_NULL,
    )
    link_document = models.ForeignKey(
        "wagtaildocs.Document",
        null=True,
        blank=True,
        related_name="+",
        on_delete=models.SET_NULL,
    )

    @property
    def link(self):
        if self.link_page:
            return self.link_page.url
        elif self.link_document:
            return self.link_document.file.url
        else:
            return self.link_external

    panels = [
        FieldPanel("link_external"),
        PageChooserPanel("link_page"),
        FieldPanel("link_document"),
    ]

    class Meta:
        abstract = True


class CarouselItem(LinkFields):
    """
    Reusable abstract model for a carousel item.
    """

    image = models.ForeignKey(
        "wagtailimages.Image",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        help_text="Suggested proportions: 1200px wide by 400px high ",
        related_name="+",
    )
    image_title = models.CharField(max_length=55, blank=True)
    image_subtitle = models.CharField(max_length=55, blank=True)

    panels = [  # WARNIG: do not rename content_panels! Won't work with InlinePanel
        FieldPanel("image"),
        FieldPanel("image_title"),
        FieldPanel("image_subtitle"),
        MultiFieldPanel(
            [
                FieldPanel("link_external"),
                PageChooserPanel("link_page"),
            ],
            heading="Link",
        ),
    ]

    class Meta:
        abstract = True


class IconLinkItem(LinkFields):
    """
    Reusable abstract model for a linked icon item.
    """

    icon = models.CharField(
        max_length=55, blank=True, help_text="Add a Font Awesome icon name here"
    )
    link_label = models.CharField(max_length=55, blank=True)

    panels = [
        FieldPanel("icon"),
        FieldPanel("link_label"),
        MultiFieldPanel(
            [
                FieldPanel("link_external"),
                PageChooserPanel("link_page"),
            ],
            heading="Link",
        ),
    ]

    class Meta:
        abstract = True


class ContactPerson(StructBlock):
    """
    Reusable model for a contact. Will be used to
    populate contact fields. Used on public news
    related pages.
    """

    contact_person = PageChooserBlock(
        required=False,
        page_type="staff.StaffPage",
        help_text="Select a StaffPage (not a StaffPublicPage)",
    )


class ContactPersonBlock(StreamBlock):
    """
    Base fields for a sidebar contact.
    """

    contact = ContactPerson(
        icon="view", required=False, template="public/blocks/contact.html"
    )


class RelatedExhibit(StructBlock):
    """
    Reusable model for a related exhibit widget.
    Used on public news pages.
    """

    exhibit = PageChooserBlock(
        required=False,
        page_type="lib_collections.ExhibitPage",
        help_text="Select an ExhibitPage",
    )


class RelatedExhibitBlock(StreamBlock):
    """
    Related exhibit StreamBlock for sidebar widget.
    """

    exhibit = RelatedExhibit(
        icon="view", required=False, template="public/blocks/related_exhibit.html"
    )


class LinkedText(LinkFields):
    """
    Generic link with text.
    """

    link_text = models.CharField(max_length=255, blank=True)

    panels = [
        FieldPanel("link_text"),
    ] + LinkFields.panels

    class Meta:
        abstract = True


class ContactFields(Email, PhoneNumber, FaxNumber, LinkedText):
    """
    Reusable general contact fields.
    """

    content_panels = (
        Email.panels + PhoneNumber.panels + FaxNumber.panels + LinkedText.panels
    )

    class Meta:
        abstract = True


class SocialMediaFields(models.Model):
    """
    Social media links and buttons.
    """

    twitter_page = models.URLField(blank=True)
    facebook_page = models.URLField(blank=True)
    hashtag = models.CharField(max_length=45, blank=True)
    hashtag_page = models.URLField(
        blank=True, help_text="Link to twitter page using a hashtag"
    )
    instagram_page = models.URLField(blank=True)
    youtube_page = models.URLField(blank=True)
    blog_page = models.URLField(blank=True)
    tumblr_page = models.URLField(blank=True)
    snapchat_page = models.URLField(blank=True)

    @property
    def has_social_media(self):
        if self.twitter_page:
            return True
        elif self.facebook_page:
            return True
        elif self.hashtag and self.hashtag_page:
            return True
        elif (
            self.instagram_page
            or self.youtube_page
            or self.blog_page
            or self.tumblr_page
            or self.snapchat_page
        ):
            return True
        else:
            return False

    panels = [
        MultiFieldPanel(
            [
                FieldPanel("twitter_page"),
                FieldPanel("facebook_page"),
                FieldPanel("hashtag"),
                FieldPanel("hashtag_page"),
                FieldPanel("instagram_page"),
                FieldPanel("youtube_page"),
                FieldPanel("blog_page"),
                FieldPanel("tumblr_page"),
                FieldPanel("snapchat_page"),
            ],
            heading="Social media",
        ),
    ]

    class Meta:
        abstract = True


class LinkedTextOrLogo(LinkedText):
    """
    Generic linked text or image/logo.
    """

    logo = models.ForeignKey(
        "wagtailimages.Image",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )

    @property
    def content(self):
        if self.logo:
            return self.logo
        elif self.link_text:
            return self.link_text
        else:
            return ""

    panels = [
        FieldPanel("logo"),
    ] + LinkedText.panels

    class Meta:
        abstract = True


class AbstractButton(LinkFields):
    """
    Link with special styling and shorter
    user editable text.
    """

    button_text = models.CharField(max_length=20, blank=False)

    panels = [
        FieldPanel("button_text"),
    ] + LinkFields.panels

    class Meta:
        abstract = True


class Button(AbstractButton):
    """
    A simple button.
    """

    button_type = forms.ChoiceField(choices=BUTTON_CHOICES, initial="btn-primary")

    panels = [
        FieldPanel("button_type"),
    ] + AbstractButton.panels

    class Meta:
        abstract = True


class AbstractReport(LinkFields):
    """
    Abstract base type for meeting minutes and reports.
    """

    date = models.DateField(blank=False)
    summary = models.TextField(null=False, blank=False)

    panels = [
        FieldPanel("date"),
        FieldPanel("summary"),
    ] + LinkFields.panels

    class Meta:
        abstract = True
        ordering = ["-date"]


class Report(AbstractReport):
    """
    Model for group and unit reports
    """

    panels = AbstractReport.panels

    class Meta:
        abstract = True


# The menu settings, on the Promote tab: editors often asked what "For site
# menus" and "Left sidebar menus" do (review round 4 of #1109). The help
# texts are set on the panels, so the fields need no migration.
SHOW_IN_MENUS_PANEL = FieldPanel(
    "show_in_menus",
    heading="Show in menus",
    help_text=(
        "Lists this page in its section's left sidebar menu, and in Page "
        "listing blocks and icon link lists built from its parent. Untick it "
        "to leave the page out of those lists: it still works, and can still "
        "be linked to and found by search."
    ),
)
LEFT_SIDEBAR_FIELD_PANELS = [
    FieldPanel(
        "start_sidebar_from_here",
        heading="Start a sidebar menu here",
        help_text=(
            "When visiting this page or its children, the left side menu will "
            "be scoped to them. Children must have “Show in menus” "
            "enabled to be listed."
        ),
    ),
    FieldPanel("show_sidebar", heading="Show the sidebar menu on this page"),
]


class ChildMenusLinkPanel(Panel):
    """
    In the Menus panel of a page with child pages: a link to tick the menu
    settings on all of them at once (base/child_menus.py, review round 5).
    """

    class BoundPanel(Panel.BoundPanel):
        template_name = "base/admin/child_menus_panel.html"

        def is_shown(self):
            page = self.instance
            return bool(page and page.pk and page.get_children_count())

        def get_context_data(self, parent_context=None):
            from django.urls import reverse

            context = super().get_context_data(parent_context)
            context["url"] = reverse("child_menus", args=[self.instance.pk])
            return context


PAGE_SEARCH_ENGINE_PANEL = MultiFieldPanel(
    [FieldPanel("slug"), FieldPanel("seo_title"), FieldPanel("search_description")],
    heading="For search engines",
)
# On the Content tab, after the page's own fields and before Page
# Management: where the menu settings are (base/js/admin/tab_links.js).
PROMOTE_TAB_LINK_PANEL = HelpPanel(
    content=(
        "<p>To list this page in its section’s menu, or give it a left "
        'sidebar menu, see the <a href="#tab-promote">Promote tab</a>. Its '
        "web address and its text for search engines are there too.</p>"
    ),
    heading="Menus and web address",
)


class StaffPageForeignKeys(models.Model):
    """
    Separate StaffPage Foreign Keys out.
    """

    page_maintainer = models.ForeignKey(
        "staff.StaffPage",
        null=True,
        blank=False,
        on_delete=models.SET_NULL,
        related_name="%(app_label)s_%(class)s_maintainer",
    )

    editor = models.ForeignKey(
        "staff.StaffPage",
        null=True,
        blank=False,
        on_delete=models.SET_NULL,
        related_name="%(app_label)s_%(class)s_editor",
    )

    content_panels = [
        PROMOTE_TAB_LINK_PANEL,
        MultiFieldPanel(
            [
                FieldPanel("page_maintainer"),
                FieldPanel("editor"),
            ],
            heading="Page Management",
        ),
    ]

    class Meta:
        abstract = True


class AbstractBaseWithoutStaffPageForeignKeys(models.Model):
    """
    Separate StaffPage Foreign Keys out.
    """

    start_sidebar_from_here = models.BooleanField(default=False)

    show_sidebar = models.BooleanField(default=False)

    last_reviewed = models.DateField("Last Reviewed", null=True, blank=True)

    # Searchable fields
    search_fields = []

    content_panels = [
        FieldPanel("last_reviewed", None),
    ]

    left_sidebar_panels = [
        MultiFieldPanel(LEFT_SIDEBAR_FIELD_PANELS, heading="Left sidebar menu"),
    ]

    class Meta:
        abstract = True


class AbstractBase(StaffPageForeignKeys, AbstractBaseWithoutStaffPageForeignKeys):
    """
    General fields to add to all page types.
    """

    content_panels = (
        StaffPageForeignKeys.content_panels
        + AbstractBaseWithoutStaffPageForeignKeys.content_panels
    )

    class Meta:
        abstract = True


# Global streamfield definitions
class ScriptFreeRawHTMLBlock(RawHTMLBlock):
    """
    HTML added as written, without scripts (review round 4 of #1109):
    refuses <script> tags, inline event handlers (onclick= and the like)
    and javascript: links. Raw HTML pages keep the plain RawHTMLBlock.
    report_raw_html lists the pages whose stored HTML would be refused.
    """

    SCRIPT = re.compile(
        r"<\s*script\b|<[^>]+\son[a-z]+\s*=|(href|src)\s*=\s*[\"']?\s*javascript:",
        re.I,
    )

    def clean(self, value):
        value = super().clean(value)
        if self.SCRIPT.search(str(value)):
            raise ValidationError(
                "This HTML can't hold scripts: remove its <script> tags, "
                "on…= attributes and javascript: links. For an embed that "
                "needs a script, ask DLDC."
            )
        return value


class ReusableContentBlock(StructBlock):
    """
    Stream block for adding "reusable content" snippets.
    """

    content = SnippetChooserBlock("reusable_content.ReusableContent")

    class Meta:
        icon = "folder-inverse"
        template = "base/blocks/reusable_content.html"
        description = (
            "Content shared between pages: edit it once, it changes everywhere."
        )


class CheckedRichTextBlock(RichTextBlock):
    """
    Rich text whose images should have alt text that describes them, when
    they have any (base/alt_text.py). Blank alt text marks an image
    decorative. Checked after saving, as a warning (page_alt_text_warnings),
    since review round 4.
    """


class AltTextMixin:
    """
    Alt text for an image block, as on the BMRC site: the block needs alt
    text that describes the image, or to be marked decorative, or the image
    needs a description in the image library to fall back to. A marker:
    since review round 4 a problem is a warning after saving
    (page_alt_text_warnings in base/alt_text.py), not an error.
    """


# The banner's image: wide enough for a full-width banner on a large screen
# (renditions go to 1920 pixels). Narrower images get a warning on save
# (base/wagtail_hooks.py), not an error.
BANNER_MIN_WIDTH = 1600
BANNER_IMAGE_HELP = (
    f"At least {BANNER_MIN_WIDTH} pixels wide. Shown under the page's title, "
    "cropped round its focal point. Pages below this one show it too."
)


class ShortLabelStructBlock(StructBlock):
    """
    A struct block whose label, when collapsed in the editor, is short: the
    first of label_fields that has a value, cut to 40 characters, after
    label_prefix. Long labels pushed the block's icon aside. It can also fold
    rarely used fields (collapsed_fields) into a closed group. The editor
    side is base/static/base/js/admin/short_block_labels.js.
    """

    label_fields = ()
    label_prefix = ""
    # Fields the editor folds into a closed group under collapsed_label,
    # open when one of them has a value.
    collapsed_fields = ()
    collapsed_label = ""


class ShortLabelStructBlockAdapter(StructBlockAdapter):
    js_constructor = "base.blocks.ShortLabelStructBlock"

    def js_args(self, block):
        name, children, meta = super().js_args(block)
        meta.pop("labelFormat", None)
        meta["labelFields"] = list(block.label_fields)
        meta["labelPrefix"] = block.label_prefix
        meta["collapsedFields"] = list(block.collapsed_fields)
        meta["collapsedLabel"] = block.collapsed_label
        return [name, children, meta]

    @cached_property
    def media(self):
        return forms.Media(
            js=[
                versioned_static("wagtailadmin/js/telepath/blocks.js"),
                versioned_static("base/js/admin/short_block_labels.js"),
            ]
        )


register_telepath(ShortLabelStructBlockAdapter(), ShortLabelStructBlock)


class PickerStreamBlock(StreamBlock):
    """
    A stream block whose block picker shows its groups in GROUP_ORDER, not
    Wagtail's alphabetical order, and leaves out RETIRED_BLOCKS. Retired
    blocks already stored still render, and editors can still edit, move or
    delete them. The editor side is base/static/base/js/admin/body_blocks.js.
    """

    GROUP_ORDER = ()
    RETIRED_BLOCKS = ()

    def sorted_child_blocks(self):
        order = {group: i for i, group in enumerate(self.GROUP_ORDER)}
        return sorted(
            self.child_blocks.values(),
            key=lambda block: order.get(block.meta.group, len(order)),
        )


class PickerStreamBlockAdapter(StreamBlockAdapter):
    js_constructor = "base.blocks.PickerStreamBlock"

    def js_args(self, block):
        name, groups, states, meta = super().js_args(block)
        meta["retiredBlocks"] = list(block.RETIRED_BLOCKS)
        return [name, groups, states, meta]

    @cached_property
    def media(self):
        return forms.Media(
            js=[
                versioned_static("wagtailadmin/js/telepath/blocks.js"),
                versioned_static("base/js/admin/body_blocks.js"),
            ]
        )


register_telepath(PickerStreamBlockAdapter(), PickerStreamBlock)


class ImageFormatChoiceBlock(FieldBlock):
    """
    Alignment options to use with the ImageBlock.
    """

    field = forms.ChoiceField(
        choices=(
            ("fullwidth", "Full width"),
            ("pull-left", "Left, text beside"),
            ("pull-right", "Right, text beside"),
        )
    )


class ImageBlock(AltTextMixin, ShortLabelStructBlock):
    """
    An image with an optional title, caption, citation and source, full
    width or beside the text.
    """

    image = ImageChooserBlock()
    title = CharBlock(required=False)
    caption = TextBlock(required=False)
    citation = CharBlock(required=False, help_text="Who made the image.")
    alt_text = CharBlock(
        required=False,
        help_text="What the image shows, for people who can't see it. Leave "
        "blank to use the image's description from the image library.",
    )
    decorative = BooleanBlock(
        required=False,
        default=False,
        label="Decorative",
        help_text="Adds nothing the text doesn't say: screen readers skip it.",
    )
    alignment = ImageFormatChoiceBlock()
    source = URLBlock(
        required=False, help_text="Where the image comes from, if credited."
    )
    lightbox = BooleanBlock(
        default=False, required=False, help_text="Let visitors open it larger."
    )

    label_fields = ("title", "caption", "alt_text", "citation", "image")
    label_prefix = "Img: "

    class Meta:
        preview_template = "base/blocks/previews/image.html"
        preview_value = {}
        icon = "image"
        template = "base/blocks/img.html"
        description = "An image, full width or beside the text."


class ColumnImageBlock(AltTextMixin, ShortLabelStructBlock):
    """
    An image in a column of the columns block: the column's width, left
    aligned, so it has no alignment choice. Otherwise the image block.
    """

    image = ImageChooserBlock()
    title = CharBlock(required=False)
    caption = TextBlock(required=False)
    citation = CharBlock(required=False, help_text="Who made the image.")
    alt_text = CharBlock(
        required=False,
        help_text="What the image shows, for people who can't see it. Leave "
        "blank to use the image's description from the image library.",
    )
    decorative = BooleanBlock(
        required=False,
        default=False,
        label="Decorative",
        help_text="Adds nothing the text doesn't say: screen readers skip it.",
    )
    source = URLBlock(
        required=False, help_text="Where the image comes from, if credited."
    )
    lightbox = BooleanBlock(
        default=False, required=False, help_text="Let visitors open it larger."
    )

    label_fields = ("title", "caption", "alt_text", "citation", "image")
    label_prefix = "Img: "

    class Meta:
        icon = "image"
        label = "Image"
        template = "base/blocks/img.html"


class SoloImage(AltTextMixin, ShortLabelStructBlock):
    """
    Normal image for web exhibits.
    """

    image = ImageChooserBlock()
    title = CharBlock(
        required=False, help_text="Leave blank to use the image's own title."
    )
    caption = RichTextBlock(blank=True, null=True, required=False)
    citation = RichTextBlock(
        blank=True, null=True, required=False, help_text="Who made the image."
    )
    alt_text = CharBlock(
        required=False,
        help_text="What the image shows, for people who can't see it. Leave "
        "blank to use the image's description from the image library.",
    )
    decorative = BooleanBlock(
        required=False,
        default=False,
        label="Decorative",
        help_text="Adds nothing the text doesn't say: screen readers skip it.",
    )

    label_fields = ("title", "caption", "alt_text", "citation", "image")
    label_prefix = "Img: "

    class Meta:
        preview_template = "base/blocks/previews/solo_image.html"
        preview_value = {}
        icon = "image"
        label = "Image with text beside"
        template = "base/blocks/solo_img.html"
        description = (
            "An image with its caption beside it. Visitors can open it larger."
        )


class DuoImage(ShortLabelStructBlock):
    """
    Two images side by side, each with its caption below. Made for web
    exhibits.
    """

    image_one = SoloImage(label="Left image")
    image_two = SoloImage(label="Right image")

    label_fields = ("image_one", "image_two")

    class Meta:
        icon = "image"
        label = "Two images"
        template = "base/blocks/duo_img.html"
        description = "Two images side by side, each with its caption below."


class BlockQuoteBlock(StructBlock):
    """
    A quotation with its attribution (Components › Quotes). Since #1113 it
    also holds what the pull quote block did: the quote is rich text. Since
    review round 2 it can also be centered under a large quotation mark.
    """

    # Wagtail's default features: the merged pull quotes were written with
    # them, and a narrower list would drop what they hold on the next save.
    quote = RichTextBlock(help_text="The words quoted, without quotation marks.")
    attribution = CharBlock(
        required=False,
        help_text='Who said it, and where: "Hanna Holborn Gray, Searching for '
        'Utopia".',
    )
    style = ChoiceBlock(
        choices=[
            ("standard", "Beside a line"),
            ("pull", "Centered, with a large quotation mark"),
        ],
        default="standard",
        required=False,
        help_text="Centered suits a short quote that stands on its own.",
    )

    class Meta:
        icon = "openquote"
        label = "Quote"
        label_format = "Quote: {attribution}"
        template = "base/blocks/blockquote.html"
        description = "A quotation set apart from the text, with who said it."
        preview_value = {
            "quote": "<p>The reading room was full every evening, and nobody "
            "spoke above a whisper.</p>",
            "attribution": "A student, 1932",
        }


class PullQuoteBlock(StructBlock):
    """
    No longer offered: merged into BlockQuoteBlock in #1113. Kept because
    old migrations refer to it.
    """

    quote = RichTextBlock()

    class Meta:
        icon = "arrow-left"
        template = "base/blocks/blockquote.html"


class ButtonLinkBlock(ShortLabelStructBlock):
    """
    One button of a button group: its label and where it goes, which is a
    page, an external URL or a document. The label can be left blank for a
    page: the button then reads as the page's title (review round 3).
    """

    text = CharBlock(
        required=False,
        max_length=40,
        help_text='Where it goes or what it does: "Book a room", not "Click '
        "here\". Leave blank to use the page's title.",
    )
    link_page = PageChooserBlock(required=False, label="Page")
    link_external = URLBlock(required=False, label="External link")
    link_document = DocumentChooserBlock(required=False, label="Document")

    label_fields = ("text", "link_page", "link_external")
    collapsed_fields = ("link_external", "link_document")
    collapsed_label = "Or link to a URL or a document"

    def clean(self, value):
        value = super().clean(value)
        links = [value.get(n) for n in ("link_page", "link_external", "link_document")]
        # At least one. Content migrated from the old blocks can hold
        # several, and the template uses the first of page, URL, document.
        if not any(links):
            raise StructBlockValidationError(
                block_errors={
                    "link_page": ValidationError(
                        "Choose where the button goes: a page, an external "
                        "link or a document."
                    )
                }
            )
        if not value.get("text") and not value.get("link_page"):
            raise StructBlockValidationError(
                block_errors={
                    "text": ValidationError(
                        "Write the button's text: only a page link can use "
                        "its title."
                    )
                }
            )
        return value

    class Meta:
        icon = "link"
        label = "Button"


class ButtonGroupBlock(StructBlock):
    """
    One to six buttons side by side, wrapping on a narrow screen
    (Components › Buttons). Replaces the single button block (#1123). The
    first or the last can be the main action.
    """

    main_action = ChoiceBlock(
        choices=[("first", "The first button"), ("last", "The last button")],
        required=False,
        label="Main action",
        help_text="Highlights one button as the page's main action. Ideally one "
        "per page.",
    )
    buttons = ListBlock(ButtonLinkBlock(), min_num=1, max_num=6, label="Buttons")

    class Meta:
        icon = "link"
        label = "Buttons"
        label_format = "Buttons: {buttons}"
        template = "base/blocks/button_group.html"
        description = "Up to six buttons for the next likely actions."
        preview_value = {
            "main_action": "first",
            "buttons": [
                {"text": "Book a room", "link_external": "https://example.com/"},
                {"text": "See study spaces", "link_external": "https://example.com/"},
            ],
        }


# The Widgets tab splits in two (review round 5 of #1109): what shows in the
# right sidebar goes to a Sidebar tab; what shows in the main column (the
# search box, the list of child pages, forms, the bands below the body)
# stays on Widgets. A panel goes to Sidebar when it edits one of these.
# Workshops and events moved to the main column in review round 16.
SIDEBAR_WIDGET_FIELDS = {
    "quicklinks",
    "quicklinks_title",
    "view_more_link",
    "view_more_link_label",
    "change_to_callout",
    "display_hours_in_right_sidebar",
    "enable_find_spaces",
    "book_a_room_link",
    "collection_page",
    "widget_title",
    "icon_link_items",
    "more_icons_link",
    "more_icons_link_label",
    "reusable_content",
    "twitter_page",
    "facebook_page",
    "hashtag",
    "hashtag_page",
    "instagram_page",
    "youtube_page",
    "blog_page",
    "tumblr_page",
    "snapchat_page",
    "display_current_web_exhibits",
    "contacts",
}


def _panel_field_names(panel):
    """The fields and inline relations an unbound panel edits."""
    names = set()
    for child in getattr(panel, "children", None) or ():
        names |= _panel_field_names(child)
    for attr in ("field_name", "relation_name"):
        if getattr(panel, attr, None):
            names.add(getattr(panel, attr))
    return names


def widget_tabs(panels):
    """
    The Widgets and Sidebar tabs for a page's widget panels, leaving out
    either when it would be empty. Use as *widget_tabs(widget_content_panels)
    in a TabbedInterface.
    """
    sidebar = [p for p in panels if _panel_field_names(p) & SIDEBAR_WIDGET_FIELDS]
    main = [p for p in panels if p not in sidebar]
    tabs = []
    if main:
        tabs.append(ObjectList(main, heading="Widgets"))
    if sidebar:
        tabs.append(ObjectList(sidebar, heading="Sidebar"))
    return tabs


def page_has_sidebar(parent_context):
    """
    Whether the page a block renders on has a sidebar beside its body: the
    section navigation or the right sidebar. has_right_sidebar is a property
    on most page types and a method on some, so both are handled.
    """
    parent_context = parent_context or {}
    if parent_context.get("has_left_sidebar"):
        return True
    right = getattr(parent_context.get("page"), "has_right_sidebar", False)
    return bool(right() if callable(right) else right)


class OptionalButtonGroupBlock(ButtonGroupBlock):
    """A button group that may be left empty, for the section block."""

    # Empty by default: Wagtail's ListBlock otherwise starts with one empty
    # button, whose required text stops a section without buttons saving.
    buttons = ListBlock(
        ButtonLinkBlock(), min_num=0, max_num=3, default=[], label="Buttons"
    )


SECTION_LAYOUTS = [
    ("plain", "Plain background"),
    ("image", "Text over an image"),
    ("split-start", "Image beside the text, image first"),
    ("split-end", "Image beside the text, text first"),
]

SECTION_THEMES = [("light", "Light grey"), ("dark", "Dark")]


class SectionBlock(StructBlock):
    """
    A full-width band for a call to action or a landing page's parts: a
    heading, a sentence or two and up to three buttons (Components ›
    Sections, #1123). Each option maps to one of the component's variants.
    """

    layout = ChoiceBlock(
        choices=SECTION_LAYOUTS,
        default="plain",
        help_text="On a phone, an image beside the text moves above it.",
    )
    theme = ChoiceBlock(
        choices=SECTION_THEMES,
        default="light",
        help_text="The background, for the plain and image-beside layouts.",
    )
    image = ImageChooserBlock(
        required=False,
        help_text="For the image layouts. Set its focal point in the image " "library.",
    )
    image_alt = CharBlock(
        required=False,
        label="Image description",
        help_text="For an image beside the text only. Leave blank if it's "
        "decorative.",
    )
    heading = CharBlock(
        max_length=80,
        help_text="A short heading. It's one of the page's main headings "
        "(heading 2).",
    )
    text = RichTextBlock(
        required=False,
        features=["bold", "italic", "link"],
        help_text="A sentence or two: one message.",
    )
    buttons = OptionalButtonGroupBlock(required=False)

    def clean(self, value):
        value = super().clean(value)
        if value.get("layout") != "plain" and not value.get("image"):
            raise StructBlockValidationError(
                block_errors={
                    "image": ValidationError(
                        "Choose an image for this layout, or change the layout "
                        "to a plain background."
                    )
                }
            )
        return value

    def get_context(self, value, parent_context=None):
        context = super().get_context(value, parent_context=parent_context)
        parent_context = parent_context or {}
        image = value.get("image")
        layout = value.get("layout") or "plain"
        if layout != "plain" and not image:
            layout = "plain"
        theme = value.get("theme") or "light"
        split = layout in ("split-start", "split-end")
        # Full bleed where nothing sits beside the body column. Beside a
        # sidebar, full bleed below lg, where the sidebars stack or collapse
        # into a menu (review round 3).
        on_page = bool(parent_context.get("page"))
        has_sidebar = page_has_sidebar(parent_context)
        bleed = on_page and not has_sidebar
        bleed_below_lg = on_page and has_sidebar
        classes = ["section"]
        if layout == "image":
            classes.append("section--image")
        else:
            classes.append(f"section--{theme}")
        if split:
            classes.append("section--split")
            if layout == "split-end":
                classes.append("section--split-end")
        if bleed:
            classes.append("section--bleed")
        elif bleed_below_lg:
            classes.append("section--bleed-below-lg")
        # The image spans the viewport, or half of it beside the text from md;
        # beside a sidebar it spans the column from lg, the viewport below.
        if bleed_below_lg and split:
            sizes = (
                "(min-width: 1200px) 760px, (min-width: 992px) 620px, "
                "(min-width: 768px) 50vw, 100vw"
            )
        elif not bleed:
            sizes = "(min-width: 1200px) 760px, (min-width: 992px) 620px, 100vw"
        elif split:
            sizes = "(min-width: 768px) 50vw, 100vw"
        else:
            sizes = "100vw"
        context.update(
            {
                "section_classes": " ".join(classes),
                "layout": layout,
                "split": split,
                "bleed": bleed,
                "on_dark": layout == "image" or theme == "dark",
                "image_sizes": sizes,
                "image_style": f"--section-focus: {focal_point(image)}",
                "heading_id": f"section-{uuid.uuid4().hex[:8]}",
            }
        )
        return context

    class Meta:
        icon = "pick"
        label = "Section"
        label_format = "Section: {heading}"
        template = "base/blocks/section.html"
        description = "A band for a call to action: a heading, short text and buttons."
        preview_value = {
            "layout": "plain",
            "theme": "dark",
            "heading": "Support the Library",
            "text": "<p>Gifts fund collections, spaces and the people who care "
            "for them.</p>",
            "buttons": {
                "main_action": "first",
                "buttons": [
                    {"text": "Make a gift", "link_external": "https://example.com/"},
                    {
                        "text": "Other ways to give",
                        "link_external": "https://example.com/",
                    },
                ],
            },
        }


def focal_point(image):
    """
    An image's focal point as a CSS object-position, such as "30% 40%", for
    the section block; the centre when none is set.
    """
    if not image or image.focal_point_x is None or not image.width:
        return "50% 50%"
    x = round(image.focal_point_x / image.width * 100)
    y = round(image.focal_point_y / image.height * 100)
    return f"{x}% {y}%"


class ButtonBlock(StructBlock):
    """
    No longer offered: replaced by ButtonGroupBlock in #1123. Kept because
    old migrations refer to it.
    """

    button_type = ChoiceBlock(choices=BUTTON_CHOICES, default=BUTTON_CHOICES[0][0])
    button_text = CharBlock(max_length=20)
    link_external = URLBlock(required=False)
    link_page = PageChooserBlock(required=False)
    link_document = DocumentChooserBlock(required=False)

    class Meta:
        icon = "plus-inverse"


class AnchorTargetBlock(StructBlock):
    """
    Allows authors to add an ID target for Wagtail's anchor link.
    """

    anchor_id_name = CharBlock(max_length=50)

    class Meta:
        icon = "tag"
        template = "base/blocks/anchor_target.html"
        label = "Anchor link target"
        label_format = "#{anchor_id_name}"
        description = "An invisible point a link can jump to."


class ClearBlock(StructBlock):
    """
    Allows authors to add a clear between floated elements.
    """

    class Meta:
        icon = "minus"
        template = "base/blocks/clear.html"
        label = "End text wrap"
        description = "Starts what follows below an image the text wraps beside."


class HeadingBlock(ShortLabelStructBlock):
    """
    A section heading in the page body, at the level the page's outline
    needs (Typography › Headings). Replaces the h2–h5 CharBlocks (#1113).
    """

    text = CharBlock()
    level = ChoiceBlock(
        choices=[
            ("h2", "Heading 2: section"),
            ("h3", "Heading 3: sub-section"),
            ("h4", "Heading 4"),
            ("h5", "Heading 5"),
        ],
        default="h2",
        help_text="Use levels to give the page a logical structure, not to "
        "change the size.",
    )
    anchor = CharBlock(
        required=False,
        max_length=50,
        validators=[
            RegexValidator(
                r"^[A-Za-z][\w-]*$",
                "Letters, digits, hyphens and underscores, starting with a letter.",
            )
        ],
        help_text="Optional. A name links can jump to, such as hours for #hours.",
    )

    label_fields = ("text",)

    class Meta:
        icon = "title"
        label = "Heading"
        template = "base/blocks/heading.html"
        description = "A heading that starts a section of the page."


class TableOfContentsBlock(StructBlock):
    """
    An "On this page" list of links to the headings below it (Components ›
    Table of Contents, review round 4 of #1109). The design system's toc.js
    fills it as the page loads, from the h2s (and h3s) that follow it in
    the page's main column: heading blocks and rich text headings alike.
    It stays hidden until there are two headings to list.
    """

    title = CharBlock(
        required=False,
        max_length=60,
        help_text="Optional. Blank reads “On this page”.",
    )
    levels = ChoiceBlock(
        choices=[("2", "Headings 2"), ("3", "Headings 2 and 3")],
        default="2",
        label="Lists",
        help_text="Lists the headings below this block, on this page.",
    )

    class Meta:
        icon = "list-ul"
        label = "Table of contents"
        template = "base/blocks/table_of_contents.html"
        preview_template = "base/blocks/previews/table_of_contents.html"
        preview_value = {}
        description = (
            "Links to the headings below it, so readers can jump to a part "
            "of a long page."
        )


class ParagraphBlock(ShortLabelStructBlock):
    """
    Paragraph streamfield block.
    """

    paragraph = CheckedRichTextBlock()

    label_fields = ("paragraph",)

    class Meta:
        icon = "pilcrow"
        form_classname = "paragraph-block struct-block"
        template = "base/blocks/paragraph.html"


class CodeBlock(StructBlock):
    """
    Code Highlighting Block
    """

    LANGUAGE_CHOICES = (
        ("bash", "Bash/Shell"),
        ("css", "CSS"),
        ("html", "HTML"),
        ("javascript", "Javascript"),
        ("json", "JSON"),
        ("ocaml", "OCaml"),
        ("php5", "PHP"),
        ("html+php", "PHP/HTML"),
        ("python", "Python"),
        ("scss", "SCSS"),
        ("yaml", "YAML"),
    )

    language = ChoiceBlock(choices=LANGUAGE_CHOICES)
    code = TextBlock()

    class Meta:
        icon = "code"
        label = "Code"
        description = "Code shown as text, with its syntax highlighted."

    def render(self, value, context=None):
        src = value["code"].strip("\n")
        lang = value["language"]

        lexer = get_lexer_by_name(lang)
        formatter = get_formatter_by_name(
            "html",
            linenos=None,
            cssclass="codehilite",
            style="default",
            noclasses=False,
        )
        return mark_safe(highlight(src, lexer, formatter))


class MermaidBlock(StructBlock):
    """
    Mermaid diagram StreamField block. Source is rendered client-side
    with a pinned Mermaid build (see base/static/base/js/Mermaid.js).
    """

    source = TextBlock(
        label="Mermaid source",
        help_text=("The diagram in Mermaid syntax. Check it at mermaid.live."),
    )
    description = TextBlock(
        required=True,
        help_text=("What the diagram shows, for people who can't see it."),
    )
    title = CharBlock(
        required=False,
        max_length=255,
        help_text="Optional visible title for the diagram",
    )

    class Meta:
        icon = "code"
        label = "Mermaid diagram"
        template = "base/blocks/mermaid.html"


class AgendaInnerBlock(StructBlock):
    """
    Block definition for the repeatable inner
    portion of the AgendaItem streamfield.
    """

    title = CharBlock(required=False, help_text="Talk title, workshop title, etc.")
    presenters = CharBlock(
        required=False,
        help_text="Comma separated list of presenters \
            (if more than one)",
    )
    room_number = CharBlock(required=False)
    description = RichTextBlock(required=False)


class AgendaItemFields(StructBlock):
    """
    Make the AgendaInnerBlock repeatable.
    """

    start_time = TimeBlock(required=False, icon="time")
    end_time = TimeBlock(required=False, icon="time")
    session_title = CharBlock(
        required=False,
        icon="title",
        help_text="The session's title, or a talk's.",
    )
    event = ListBlock(
        AgendaInnerBlock(),
        icon="edit",
        help_text="A talk with its title, presenters, room and description.",
        label=" ",
    )

    class Meta:
        label = "Agenda item"
        label_format = "{start_time} {session_title}"
        description = "One session of a conference schedule: its time and its talks."


class LinkBlock(StructBlock):
    """
    Generic block for inserting links. This is duplicate code
    of LinkedText via LinkFields. I haven't figured out how
    to extend StructBlock and LinkedText at the same time.
    """

    link_text = CharBlock(max_length=255, required=False)
    link_external = URLBlock(required=False)
    link_page = PageChooserBlock(required=False)


class LinkQueueSpreadsheetBlock(DocumentChooserBlock):
    """
    Block for uploading spreadsheets of links to queue.
    """

    def clean(self, value):
        expected = ".xlsx"
        errors = {}
        extension = os.path.splitext(value.filename)[1]
        if extension != expected:
            errors["file_extension"] = ErrorList(
                ["Your spreadsheet file must be an .xlsx"]
            )

        if extension == expected:
            df = pd.read_excel(BASE_DIR + MEDIA_URL + str(value.file))
            if df.empty:
                errors["empty_spreadsheet"] = ErrorList(
                    ["Empty spreadsheets are not allowed"]
                )
            if not df.empty:
                df.columns = df.columns.str.lower()
                required_headers = ["start date", "end date", "link text", "url"]
                msg = 'Your spreadsheet file must have "Start Date", "End Date", "Link Text", and "URL" column headers'
                if not set(required_headers).issubset(df.columns):
                    errors["required_headers"] = ErrorList([msg])
        if errors:
            raise ValidationError(errors)

        return super().clean(value)

    class Meta:
        icon = "table"


class StaffPageChooserBlock(ChooserBlock):
    target_model = "staff.StaffPage"
    widget = forms.Select

    class Meta:
        icon = "icon"

    # Return the key value for the select field
    def value_for_form(self, value):
        if isinstance(value, self.target_model):
            return value.pk
        else:
            return value


class PageListingBlock(StructBlock):
    """
    Dynamic, nested index of the pages under a section. Lists the live,
    in-menu descendants of the chosen page, or of the page the block
    appears on when no page is chosen.
    """

    heading = CharBlock(
        required=False,
        help_text="Optional heading to display above the listing",
    )
    root_page = PageChooserBlock(
        required=False,
        help_text="Leave blank to list the pages below this one.",
    )
    depth = ChoiceBlock(
        choices=[(str(n), str(n)) for n in range(1, PAGE_LISTING_MAX_DEPTH + 1)],
        default="1",
        help_text="How many levels to show. 1 shows only the pages directly " "below.",
    )

    def get_context(self, value, parent_context=None):
        context = super().get_context(value, parent_context=parent_context)
        parent_context = parent_context or {}
        page = parent_context.get("page")
        root = value.get("root_page")
        if root:
            # Editors are stopped from choosing a Loop section on a public
            # page when they save, but content saved before that check, or
            # copied over from Loop, can still get this far. Render nothing
            # rather than leak intranet page titles.
            if not is_public_page(root) and (page is None or is_public_page(page)):
                root = None
        else:
            root = page
        context["pages"] = (
            build_page_listing(root, value.get("depth"), parent_context.get("request"))
            if root
            else []
        )
        return context

    class Meta:
        icon = "list-ul"
        label = "Page listing"
        template = "base/blocks/page_listing.html"
        label_format = "Page listing: {heading}"
        description = "A list of the pages in a section, kept up to date automatically."


class StaffListingFields(StructBlock):
    staff_listing = ListBlock(
        PageChooserBlock(),
        icon="edit",
        help_text="Be sure to select staff pages from Loop.",
        label="Staff listing",
    )
    show_photos = BooleanBlock(
        default=False, required=False, help_text="Show staff photographs."
    )
    show_contact_info = BooleanBlock(
        default=False, required=False, help_text="Show contact information."
    )
    show_subject_specialties = BooleanBlock(
        default=False, required=False, help_text="Show subject specialties."
    )

    def get_preview_value(self):
        from staff.models import StaffPage

        pages = StaffPage.objects.live().order_by("title")[:2]
        return self.to_python(
            {
                "staff_listing": [page.pk for page in pages],
                "show_photos": True,
                "show_contact_info": True,
                "show_subject_specialties": False,
            }
        )

    class Meta:
        template = "blocks/staff_listing_block.html"
        icon = "form"
        label = "Staff listing"
        description = (
            "Staff with titles, and optional photos, contacts and specialties."
        )


class LinkCardBlock(ShortLabelStructBlock):
    """
    One link card: a title that links to a page, an external URL or a
    document, with an image or an icon and an optional sentence. The title
    can be left blank for a page: the card then shows the page's title
    (review round 3).
    """

    title = CharBlock(
        required=False,
        max_length=60,
        help_text="Where the card goes, in a few words. Leave blank to use the "
        "page's title.",
    )
    description = TextBlock(
        required=False,
        max_length=160,
        help_text="Optional: a sentence about what the visitor will find.",
    )
    image = ImageChooserBlock(
        required=False,
        help_text="Optional. Shown instead of the icon. Cropped to 3:2 round its "
        "focal point. Decorative.",
    )
    icon = CharBlock(
        required=False,
        max_length=40,
        help_text=mark_safe(
            "Shown only when there's no image. A free icon's name, such as "
            '"book-open", from <a href="https://fontawesome.com/search?ic=free" '
            'target="_blank" rel="noopener">Font Awesome</a>.'
        ),
    )
    link_page = PageChooserBlock(required=False, label="Page")
    link_external = URLBlock(required=False, label="External link")
    link_document = DocumentChooserBlock(required=False, label="Document")

    label_fields = ("title", "link_page", "link_external")
    collapsed_fields = ("link_external", "link_document")
    collapsed_label = "Or link to a URL or a document"

    def clean(self, value):
        value = super().clean(value)
        links = [value.get(n) for n in ("link_page", "link_external", "link_document")]
        # At least one. Content migrated from the old blocks can hold
        # several, and the template uses the first of page, URL, document.
        if not any(links):
            raise StructBlockValidationError(
                block_errors={
                    "link_page": ValidationError(
                        "Choose where the card goes: a page, an external "
                        "link or a document."
                    )
                }
            )
        if not value.get("title") and not value.get("link_page"):
            raise StructBlockValidationError(
                block_errors={
                    "title": ValidationError(
                        "Write the card's title: only a page link can use its " "title."
                    )
                }
            )
        return value

    class Meta:
        icon = "link"
        label = "Card"


class LinkCardsBlock(StructBlock):
    """
    A set of one to six link cards (Components › Cards), two or three
    across. Replaces the linked image block (#1123), whose runs of
    consecutive blocks a data migration grouped into these.
    """

    cards = ListBlock(LinkCardBlock(), min_num=1, max_num=6, label="Cards")

    def get_context(self, value, parent_context=None):
        context = super().get_context(value, parent_context=parent_context)
        sidebar = page_has_sidebar(parent_context)
        context["grid_classes"] = (
            "row-cols-sm-2" if sidebar else "row-cols-sm-2 row-cols-lg-3"
        )
        context["image_sizes"] = (
            "(min-width: 576px) 50vw, 100vw"
            if sidebar
            else "(min-width: 992px) 33vw, (min-width: 576px) 50vw, 100vw"
        )
        return context

    class Meta:
        icon = "link"
        label = "Link cards"
        label_format = "Cards: {cards}"
        template = "base/blocks/link_cards.html"
        description = (
            "One to six cards, each linking to a page, with an image or an " "icon."
        )
        preview_value = {
            "cards": [
                {
                    "title": "Course reserves",
                    "description": "Readings your instructors set aside.",
                    "icon": "book-open",
                    "link_external": "https://example.com/",
                },
                {
                    "title": "Study spaces",
                    "description": "Quiet floors and group rooms.",
                    "icon": "chair",
                    "link_external": "https://example.com/",
                },
            ]
        }


class ImageLink(StructBlock):
    """
    No longer offered: merged into LinkCardsBlock in #1123. Kept because old
    migrations refer to it.
    """

    image = ImageChooserBlock(required=False)
    alt_text = CharBlock(
        required=False,
        help_text="Required if no link text supplied for ADA compliance",
    )
    icon = CharBlock(
        required=False, help_text="Font Awesome icon name if you're not using an image"
    )
    link_text = CharBlock(
        required=False,
        help_text="Text to display below the image or icon",
    )
    link_external = URLBlock(required=False)
    link_page = PageChooserBlock(required=False)
    link_document = DocumentChooserBlock(required=False)

    class Meta:
        icon = "image"


class LocalMedia(AbstractMedia):
    admin_form_fields = (
        "title",
        "file",
        "collection",
        "duration",
        "width",
        "height",
        "thumbnail",
        "tags",
        "aria_label",
        "captions",
        "caption_language",
        "text_alternative",
    )
    aria_label = models.CharField(
        blank=True,
        default="",
        max_length=100,
        help_text="Textual description of the audio or video \
            for ADA purposes.",
    )
    captions = models.FileField(
        upload_to="media_captions",
        blank=True,
    )
    caption_language = models.CharField(
        max_length=2,
        choices=LANG_DROP,
        default=ENGLISH,
    )
    text_alternative = RichTextField(
        blank=True,
        help_text="Alternative description of \
        the audio or video for ADA purposes.",
    )

    def clean(self, *args, **kwargs):
        super().clean(*args, **kwargs)
        if not self.duration:
            self.duration = 0

        if self.captions:
            validate = FileExtensionValidator(["vtt"])
            validate(self.captions)

        if self.thumbnail:
            validate = FileExtensionValidator(ALLOWED_EXTENSIONS_THUMBNAIL)
            validate(self.thumbnail)

        if self.type == "audio" and wagtailmedia_settings.AUDIO_EXTENSIONS:
            validate = FileExtensionValidator(wagtailmedia_settings.AUDIO_EXTENSIONS)
            validate(self.file)
        elif self.type == "video" and wagtailmedia_settings.VIDEO_EXTENSIONS:
            validate = FileExtensionValidator(wagtailmedia_settings.VIDEO_EXTENSIONS)
            validate(self.file)


class LocalMediaBlock(AbstractMediaChooserBlock):
    """
    Audio or video uploaded to Wagtail, with its captions track and its text
    alternative.
    """

    def get_context(self, value, parent_context=None):
        context = super().get_context(value, parent_context=parent_context)
        context["has_text_alternative"] = bool(
            value and strip_tags(value.text_alternative).strip()
        )
        return context

    class Meta:
        icon = "media"
        template = "base/blocks/local_media.html"
        description = "Uploaded video or audio, with captions and a text alternative."


class VideoEmbedBlock(StructBlock):
    """
    Custom video embed block with title attribute for ADA compliance.
    Addresses accessibility issues with external video embeds from YouTube/Vimeo.
    """

    url = URLBlock(required=True, help_text="Video URL from YouTube or Vimeo")
    title = CharBlock(
        required=True,
        max_length=255,
        help_text='What the video is, for screen readers: "Introduction to ' 'Python".',
    )

    def get_context(self, value, parent_context=None):
        context = super().get_context(value, parent_context=parent_context)
        context["embed_html"] = self.embed_html(value)
        return context

    @staticmethod
    def embed_html(value):
        """
        The provider's embed code for the URL, with the editor's title on
        the iframe, or "" when the URL can't be embedded.
        """
        if not value or not value.get("url"):
            return ""
        try:
            html = embeds.get_embed(value["url"]).html
        except EmbedException:
            return ""
        title = escape(value.get("title", ""))
        # Replace the iframe's title, or add one after "<iframe". The
        # replacement is a function, so a backslash in the title is literal.
        iframe = re.search(r"<iframe\b[^>]*>", html)
        if iframe:
            tag = iframe.group(0)
            if re.search(r'\stitle="[^"]*"', tag):
                new_tag = re.sub(
                    r'\stitle="[^"]*"', lambda m: f' title="{title}"', tag, count=1
                )
            else:
                new_tag = tag.replace("<iframe", f'<iframe title="{title}"', 1)
            html = html.replace(tag, new_tag, 1)
        return mark_safe(html)

    class Meta:
        icon = "media"
        template = "base/blocks/video_embed.html"
        label_format = "Video: {title}"
        description = "A YouTube or Vimeo video, with a title for screen readers."


class ColumnBlock(StreamBlock):
    """
    One column of the columns block: rich text, headings, quotes, images,
    video and at most one button group, in the order the editor wants.
    """

    text = CheckedRichTextBlock(icon="pilcrow", required=False)
    heading = HeadingBlock()
    blockquote = BlockQuoteBlock()
    image = ColumnImageBlock()
    local_media = LocalMediaBlock(label="Video or audio")
    video_with_title = VideoEmbedBlock(icon="media", label="External video")
    buttons = ButtonGroupBlock()

    class Meta:
        icon = "arrow-right"
        label = "Column"
        block_counts = {"buttons": {"max_num": 1}}


class ColumnsBlock(StreamBlock):
    """
    Two to four columns side by side (Layouts › Columns inside the content).
    Each column is a small stream (#1123); its stored rich text was moved
    into the new structure by a data migration.
    """

    new_column = ColumnBlock()

    def get_context(self, value, parent_context=None):
        context = super().get_context(value, parent_context=parent_context)
        sidebar = page_has_sidebar(parent_context)
        count = len(value)
        if sidebar or count <= 2:
            grid = "row-cols-md-2"
        elif count == 3:
            grid = "row-cols-lg-3"
        else:
            grid = "row-cols-md-2 row-cols-lg-4"
        context["grid_classes"] = grid
        return context

    class Meta:
        template = "base/blocks/columns_block.html"
        icon = "form"
        label = "Columns"
        # One column is allowed: some stored blocks have one.
        min_num = 1
        max_num = 4
        help_text = "Divide content into 2–4 responsive columns."
        description = (
            "Two to four columns of text, images and buttons. They stack on a " "phone."
        )
        preview_value = [
            (
                "new_column",
                [
                    ("text", "<h3>Borrow</h3><p>Request books we don't own.</p>"),
                ],
            ),
            (
                "new_column",
                [
                    ("text", "<h3>Scan</h3><p>Get a chapter sent as a PDF.</p>"),
                ],
            ),
        ]


class DefaultBodyFields(PickerStreamBlock):
    """
    Standard default streamfield options to be shared
    across content types.
    """

    GROUP_ORDER = ("Text", "Images and media", "Links", "Layout", "Data", "Advanced")
    # duo_image: retired in review round 2 (#1123) in favour of columns with
    # an image in each. Future work: migrate stored ones into columns, then
    # remove the block.
    RETIRED_BLOCKS = ("duo_image",)

    paragraph = ParagraphBlock(group="Text")
    heading = HeadingBlock(group="Text")
    blockquote = BlockQuoteBlock(group="Text")
    clear = ClearBlock(group="Text")
    image = ImageBlock(label="Image", group="Images and media")
    solo_image = SoloImage(group="Images and media")
    duo_image = DuoImage(group="Images and media")
    local_media = LocalMediaBlock(
        label="Video or audio",
        help_text="A video or audio file uploaded to Wagtail.",
        group="Images and media",
    )
    video_with_title = VideoEmbedBlock(
        icon="media",
        label="External video",
        group="Images and media",
    )
    button_group = ButtonGroupBlock(group="Links")
    link_cards = LinkCardsBlock(group="Links")
    table_of_contents = TableOfContentsBlock(group="Links")
    staff_listing = StaffListingFields(
        icon="group",
        template="base/blocks/staff_listing.html",
        group="Links",
    )
    anchor_target = AnchorTargetBlock(
        help_text="A point links can jump to. A heading's anchor does the same.",
        group="Links",
    )
    columns_block = ColumnsBlock(group="Layout")
    agenda_item = AgendaItemFields(
        icon="date", template="base/blocks/agenda.html", group="Layout"
    )
    page_listing = PageListingBlock(
        help_text="An automatic index of the pages below this one.",
        group="Layout",
    )

    # Begin TableBlock Setup
    language = translation.get_language()
    if language is not None and len(language) > 2:
        language = language[:2]

    options = {
        "minSpareRows": 0,
        "startRows": 3,
        "startCols": 3,
        "colHeaders": False,
        "rowHeaders": False,
        "contextMenu": True,
        "editor": "text",
        "stretchH": "all",
        "height": 108,
        "language": language,
        "renderer": "html",
        "autoColumnSize": False,
    }
    table = TableBlock(
        table_options=options,
        template="base/blocks/table.html",
        help_text='Right-click a cell for more options. \
Use <em>text</em> for italics, <strong>text</strong> for bold, and \
<a href="https://duckduckgo.com">text</a> for links.',
        group="Data",
    )
    # The advanced blocks come last, so their group is the picker's last.
    code = CodeBlock(group="Advanced")
    mermaid = MermaidBlock(group="Advanced")
    markdown = MarkdownBlock(icon="code", label="Markdown", group="Advanced")
    reusable_content = ReusableContentBlock(group="Advanced")
    html = ScriptFreeRawHTMLBlock(
        help_text=(
            "HTML added as written, for embeds no other block can make. "
            "Scripts aren't allowed."
        ),
        group="Advanced",
    )

    class Meta:
        required = False


class StandardBodyFields(DefaultBodyFields):
    """
    The body of standard pages, exhibits, collections and conferences: the
    default blocks, plus the section block for landing pages (#1123; the
    others since review round 4).
    """

    section = SectionBlock(group="Layout")

    class Meta:
        required = False


class NewsBodyFields(DefaultBodyFields):
    """
    A news article's body: the default blocks, without the page and staff
    listings, which an article has no use for (review round 5 of #1109).
    Hidden from the picker, so stored ones still render and stay editable.
    """

    RETIRED_BLOCKS = DefaultBodyFields.RETIRED_BLOCKS + (
        "page_listing",
        "staff_listing",
    )

    class Meta:
        required = False


class RawHTMLBodyField(StreamBlock):
    """
    Streamfield for raw HTML.
    """

    html = RawHTMLBlock()


class IntranetDefaultBodyFields(DefaultBodyFields):
    """
    Default StreamField options for IntranetPlainPages. Currently only inherits
    StreamFields from the public site but could be extended to allow for
    loop only fields.
    """

    class Meta:
        required = False


# Page definitions
class BasePageWithoutStaffPageForeignKeys(
    Page, AbstractBaseWithoutStaffPageForeignKeys
):
    """
    Adds additional fields to the wagtail Page model.
    Most other content types should extend this model
    instead of Page.
    """

    # Searchable fields
    search_fields = (
        Page.search_fields
        + AbstractBaseWithoutStaffPageForeignKeys.search_fields
        + [
            index.AutocompleteField("search_description"),
            index.AutocompleteField("title", boost=4),
        ]
    )

    content_panels = AbstractBaseWithoutStaffPageForeignKeys.content_panels
    # New pages start listed in menus (review round 5 of #1109).
    show_in_menus_default = True

    left_sidebar_panels = AbstractBase.left_sidebar_panels
    promote_panels = [
        PAGE_SEARCH_ENGINE_PANEL,
        MultiFieldPanel(
            [SHOW_IN_MENUS_PANEL, *LEFT_SIDEBAR_FIELD_PANELS, ChildMenusLinkPanel()],
            heading="Menus",
        ),
    ]

    class Meta:
        abstract = True

    def get_context(self, request):
        context = super(BasePageWithoutStaffPageForeignKeys, self).get_context(request)

        context["breadcrumbs"] = get_breadcrumbs(self)

        context["sidebartitle"] = "Browse this Section"
        if self.specific_class.get_verbose_name() == "Intranet Units Page":
            for p in list(reversed(self.get_ancestors(True))):
                try:
                    if p.specific.start_sidebar_from_here:
                        context["sidebartitle"] = p.title
                        break
                except:  # noqa: E722
                    pass

        # JEJ- fix this later to remove logic from the template.
        current_site = Site.find_for_request(request)
        sidebar = []
        if self.show_sidebar:
            ancestors = self.get_ancestors(True).specific()
            a = len(ancestors) - 1
            while a > 0:
                sidebar_parent = ancestors[a]
                if sidebar_parent.start_sidebar_from_here:
                    break
                a = a - 1

            def menu_item(page):
                # "current" marks this page; "in_trail" a page above it, so
                # a page deeper than the menu's two levels still shows
                # where it sits (review round 16).
                url = page.relative_url(current_site)
                return {
                    "title": page.title,
                    "url": url,
                    "current": url == request.path,
                    "in_trail": bool(url)
                    and url != request.path
                    and request.path.startswith(url),
                    "children": [],
                }

            children = sidebar_parent.get_children().in_menu().live().specific()
            for child in children:
                new_child = menu_item(child)
                grandchildren = child.get_children().in_menu().live().specific()
                for grandchild in grandchildren:
                    new_child["children"].append(menu_item(grandchild))

                sidebar.append(new_child)
        context["sidebar"] = sidebar

        return context


class BasePage(BasePageWithoutStaffPageForeignKeys, StaffPageForeignKeys):
    # New pages start with their creator as page maintainer, editor and
    # content specialist, when they have a staff page.
    base_form_class = PageOwnersPageForm

    content_panels = (
        BasePageWithoutStaffPageForeignKeys.content_panels
        + StaffPageForeignKeys.content_panels
    )

    api_fields = []

    class Meta:
        abstract = True


class PublicBasePage(BasePage):
    """
    Adds additional fields to the wagtail Page model.
    Most other content types should extend this model
    instead of Page.
    """

    # Fields
    # location = models.ForeignKey('public.LocationPage',
    #    null=True, blank=True, on_delete=models.SET_NULL, limit_choices_to={'is_building': True},
    #    related_name='%(app_label)s_%(class)s_related')

    # Quicklinks fields
    quicklinks = RichTextField(blank=True)
    quicklinks_title = models.CharField(max_length=100, blank=True)
    view_more_link = models.URLField(max_length=255, blank=True, default="")
    view_more_link_label = models.CharField(max_length=100, blank=True)
    change_to_callout = models.BooleanField(default=False)

    # Sidebar hours
    display_hours_in_right_sidebar = models.BooleanField(default=False)

    # Index fields
    enable_index = models.BooleanField(default=False)
    display_hierarchical_listing = models.BooleanField(default=False)

    # Promote fields
    # No help texts since review round 5: the labels say it.
    exclude_from_search_engines = models.BooleanField(default=False)
    exclude_from_site_search = models.BooleanField(default=False)
    exclude_from_sitemap_xml = models.BooleanField(default=False)

    # Workshops and Events
    events_feed_url = models.URLField(
        blank=True,
        help_text="LiveWhale JSON feed URL, e.g. "
        "https://events.uchicago.edu/live/json/events/group/Library/tag/science",
    )

    # Banner
    banner_title = models.CharField(max_length=100, blank=True)
    banner_subtitle = models.CharField(max_length=100, blank=True)
    banner_image = models.ForeignKey(
        "wagtailimages.Image",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
        help_text="Banners should be approximately 1200 × 200 pixels",
    )
    banner_feature = models.ForeignKey(
        "wagtailimages.Image",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
        help_text="Banner feature images should be approximately 500 × 500 pixels",
    )

    # News
    news_feed_source = models.CharField(
        max_length=50,
        blank=True,
        choices=NEWS_CHOICES,
        default="",
    )
    external_news_page = models.URLField(
        blank=True, help_text="Link to an external news page, e.g. wordpress"
    )
    internal_news_page = models.ForeignKey(
        "wagtailcore.Page",
        null=True,
        blank=True,
        related_name="+",
        on_delete=models.SET_NULL,
        help_text="Link to an internal news page",
    )

    # Rich text
    rich_text_heading = models.CharField(max_length=25, blank=True)
    rich_text = RichTextField(
        blank=True,
        help_text="Should be a bulleted list or combination of h3 \
elements and bulleted lists",
    )
    rich_text_link = models.ForeignKey(
        "wagtailcore.Page",
        null=True,
        blank=True,
        related_name="+",
        on_delete=models.SET_NULL,
        help_text="Optional link that displays next to the heading",
    )
    rich_text_external_link = models.URLField(
        blank=True, help_text="Optional external link that displays next to the heading"
    )
    rich_text_link_text = models.CharField(
        max_length=25, blank=True, help_text="Display text for the rich text link"
    )

    # Featured LibGuides
    link_queue = StreamField(
        [
            ("spreadsheet", LinkQueueSpreadsheetBlock()),
        ],
        default="",
        blank=True,
        help_text='Spreadsheets should be .xlsx files with the following headers: "Start Date", "End Date", "Link Text", and "URL"',
    )

    unit = models.ForeignKey(
        "units.UnitPage",
        null=True,
        blank=False,
        on_delete=models.SET_NULL,
        related_name="%(app_label)s_%(class)s_related",
    )

    content_specialist = models.ForeignKey(
        "staff.StaffPage",
        null=True,
        blank=False,
        on_delete=models.SET_NULL,
        related_name="%(app_label)s_%(class)s_content_specialist",
    )

    # Current Web Exhibits
    display_current_web_exhibits = models.BooleanField(default=False)

    # Searchable fields
    search_fields = Page.search_fields + BasePage.search_fields

    # CGIMail Form
    cgi_mail_form = models.TextField(
        blank=True,
        help_text="JSON representing the fields of a form. Must \
follow a strict schema. Contact DLDC for help with this",
    )

    cgi_mail_form_thank_you_text = RichTextField(
        blank=True, help_text="Text to display after the form has been submitted"
    )

    content_panels = [
        PROMOTE_TAB_LINK_PANEL,
        MultiFieldPanel(
            [
                FieldPanel("page_maintainer"),
                FieldPanel("editor"),
                FieldPanel("content_specialist"),
                FieldPanel("unit"),
                FieldPanel("last_reviewed", None),
            ],
            heading="Page Management",
        ),
    ]

    api_fields = BasePage.api_fields + [
        APIField("quicklinks_title"),
        APIField("quicklinks"),
    ]

    left_sidebar_panels = BasePage.left_sidebar_panels
    promote_panels = BasePage.promote_panels

    class Meta:
        abstract = True

    def clean(self):
        super().clean()

        errors = {}
        for field_name, roots in get_loop_page_listing_roots(self).items():
            errors[field_name] = (
                "A Page Listing on the public site can only list sections of \
the public site. These sections are on Loop: %s."
                % ", ".join(root.title for root in roots)
            )
        if errors:
            raise ValidationError(errors)

    def get_hours_page(self, request):
        """
        Get a link to the hours page from the ID set
        in the base config file.

        Args:
            request, object

        Return:
            String, url.
        """
        try:
            current_site = Site.find_for_request(request)
            return Page.objects.get(id=HOURS_PAGE).relative_url(current_site)
        except IndexError:
            msg = "HOURS_PAGE in settings.base is configured incorrectly. \
Either it is set to the ID of a non-existing page or it has an incorrect value."

            raise IndexError(msg)

    def get_sidebar_title(self):
        """
        Recursively search up the tree to get the title and
        url for a sidebar. The title and url returned will
        be the first ancestor with the start_sidebar_from_here
        parameter set. If nothing is found a tuple of empty
        strings is returned.

        Returns:
            Tuple where the first item is a page title and
            the second item is a page url.
        """
        try:
            if self.start_sidebar_from_here:
                return (self.title, self.url)
            else:
                return self.get_parent().specific.get_sidebar_title()
        except:  # noqa: E722
            return ("", "")

    def has_left_sidebar(self, context):
        """
        Logic for determining is a left sidebar should
        be shown.

        Args:
            context: django context dictionary

        Returns:
            Boolean
        """
        return bool(self.show_sidebar and context["sidebar"])

    def get_conditional_css_classes(self, divname, sidebar):
        """
        Get css classes for the main content div and
        breadcrumbs depending on whether or not a
        left sidebar is needed.

        Args:
            divname: string, the arbitrary name of a div

            sidebar: boolean

        Returns:
            String, list of css classes to be applied
            to a div.
        """
        css = {
            "breadcrumbs": {
                True: "col-md-10 breadcrumbs hidden-xs hidden-sm",
                False: "col-md-12 breadcrumbs hidden-xs hidden-sm",
            },
            "content": {
                True: "container body-container col-xs-12 col-md-10",
                False: "container body-container col-xs-12 col-lg-11 col-lg-offset-1",
            },
        }
        return css[divname][sidebar]

    def get_branch_lib_css_class(self):
        """
        Get the css classes for fancy pages and
        subsections of the site based on location.

        Returns:
            String, css classname.
        """
        # TODO: move this to base.settings and use page ID instead of page title
        css = {
            "The John Crerar Library": "crerar",
            "The D'Angelo Law Library": "law",
            "Eckhart Library": "eckhart",
            "The Joe and Rika Mansueto Library": "mansueto",
            "The Joseph Regenstein Library": "reg",
            "Social Service Administration Library": "ssa",
        }
        try:
            key = str(get_hours_and_location(self)["page_location"])
            return css[key]
        except KeyError:
            return ""

    def get_granular_libcal_lid(self, unit):
        """
        Get the most specific libcal library ID
        for the display of the most granular hours.
        Recurrs up the tree visiting all parent pages
        and looks at unit -> location -> libcal_library_id
        assignments and returnts the first one found.
        If a granular libcal ID isn't found, display
        the default (Regenstein).

        Args:
            unit, page object.

        Returns:
            Integer
        """
        try:
            current_page_id = unit.location.libcal_library_id
            if current_page_id:
                return current_page_id
            else:
                return self.get_granular_libcal_lid(self.get_parent().unit.location)
        except AttributeError:
            return get_default_unit().location.libcal_library_id

    def has_granular_hours(self):
        """
        Check to see if granular hours should be
        displayed in the right sidebar.

        Returns:
            Boolean
        """
        return self.has_field([self.display_hours_in_right_sidebar])

    def has_field(self, field_list):
        """
        Helper method for checking the page object
        to see if specific fields are filled out.
        Returns True if any one field is present
        in the list. Note: actually checks
        values in practice.

        Args:
            field_list: list of page field objects.

        Returns:
            Boolean
        """
        for field in field_list:
            if field:
                return True
        return False

    def has_all_fields(self, field_list):
        """
        Determine if all a page object has all of the
        given fields.

        Args:
            field_list: list of page field objects.

        Returns:
            Boolean
        """
        for field in field_list:
            if not field:
                return False
        return True

    @property
    def has_richtext_widget(self):
        """
        Detect if a rich text widget should display.

        Returns:
            Boolean.
        """
        return self.has_field([self.rich_text_heading, strip_tags(self.rich_text)])

    @property
    def rt_link(self):
        if self.rich_text_external_link:
            return self.rich_text_external_link
        elif self.rich_text_link:
            return self.rich_text_link.url

    def has_reusable_sidebar_content(self):
        """
        Test to see if there is a shared reusable content
        widget in the sidebar.

        Returns:
            boolean
        """
        try:
            return self.reusable_content.exists()
        except AttributeError:
            return False

    def base_has_right_sidebar(self):
        """
        Determine if a right sidebar should be displayed in
        the template.

        Returns:
            boolean
        """
        # Workshops and events left the sidebar for the main column in
        # review round 16.
        fields = [strip_tags(self.quicklinks)]
        has_social_media = hasattr(self, "has_social_media") and self.has_social_media
        return (
            self.has_field(fields)
            or self.has_granular_hours()
            or has_social_media
            or self.has_reusable_sidebar_content()
        )

    def get_banner(self, current_site):
        """
        Test to see if a page should have a banner image.
        Get the image url for display if the anser is yes.

        Args:
            current_site: site object.

        Returns:
            A tuple where the first value is a boolean,
            the second value is an image object or None,
            the third value is an image object or None,
            the fourth value is a string (banner title),
            the fifth value is a string (banner subtitle),
            the sixth value is a link, and the seventh
            value is a page title.
        """
        try:
            # Base case. Since review round 3 an image is enough: the
            # banner shows the page's title, or its banner title on the
            # banner's own page.
            if self.banner_image:
                return (
                    True,
                    self.banner_image,
                    self.banner_feature,
                    self.banner_title,
                    self.banner_subtitle,
                    self.relative_url(current_site),
                    self.title,
                )
            # Recursive case
            else:
                return self.get_parent().specific.get_banner(current_site)
        # Reached the top of the tree (could factor this into an if)
        except AttributeError:
            return (False, None, None, "", "", "", "")

    def get_parent_of_type(self, t):
        """
        Get the the first parent page of a specific
        page type.

        Args:
            t: string, name of a page type.

        Returns:
            Page object if found, otherwise None.
        """
        try:
            if self.content_type.name == t:
                return self
            else:
                return self.get_parent().specific.get_parent_of_type(t)
        except AttributeError:
            return None

    def get_directory_link_by_location(self, location, specialists=False):
        """
        Return a link into the directory limited for a
        given Library.

        Args:
            location: string, the building level locations
            for which to retrieve a link into the public
            directory.

            specialists: boolean, if set to True, only show
            subject specialists for the given location.

        Returns:
            string, link into the public directory
            filtered by library.
        """
        base = "/about/directory/?view=staff&library="
        url = base + urllib.parse.quote_plus(location)

        if specialists:
            return url + "&subject=All+Subject+Specialists"
        else:
            return url

    def get_news(self, src, n):
        """
        Get recent news stories for kiosk pages.

        Args:
            src: string, kiosk for which we're getting
            news.

            n: int, number of news stories to get.

        Returns:
            QuerySet
        """
        from lib_news.models import LibNewsPage

        # Bail immediately if we don't need news
        empty_qs = LibNewsPage.objects.none()
        if src == "":
            return empty_qs

        # Get the queryset once
        qs = (
            LibNewsPage.objects.live()
            .public()
            .order_by("-published_at")
            .exclude(thumbnail=None)
        )

        # Filter for selected kiosk pages
        if src == "library_kiosk":
            return qs.filter(library_kiosk=True)[:n]
        elif src == "law_kiosk":
            return qs.filter(law_kiosk=True)[:n]
        elif src == "sciences_kiosk":
            return qs.filter(sciences_kiosk=True)[:n]
        elif src == "scrc_kiosk":
            return qs.filter(scrc_kiosk=True)[:n]
        elif src == "cds_kiosk":
            return qs.filter(cds_kiosk=True)[:n]

        # This should never happen but just in case
        return empty_qs

    def get_link_queue(self):
        """
        Get a dictionary of links for spreadsheets that are saved in the "link queue".
        The name assigned to the spreadsheet when it's uploaded to Wagtail will be the
        section header. Spreadshets should have the following columns: Start Date, End
        Date, Link Text, URL. Link text is pulled from the link text column and the
        link is pulled from the URL column. Links will only be returned through the
        duration in which the current date/dame falls between the start date and end
        date.

        Returns:
            Dictionary of links where the key is a section header and the value is a
            list of tuples where each tuple has a url and link text., e.g.:
            {'Featured Help Guides': [
                ('http://guides.lib.uchicago.edu/scmed', 'History of Medicine Resources in Special Collections'),
                ('https://guides.lib.uchicago.edu/efts', 'How Do I Find Electronic Full-Text Sources?')],
             'Featured Subject Guide': [
                ('https://guides.lib.uchicago.edu/compsocsci', 'Computational Social Science')
             ]
            }
        """
        df = pd.DataFrame()
        current_page = self
        blocks = current_page.link_queue.blocks_by_name("spreadsheet")
        links = {}
        for block in blocks:
            if block.value:
                title = str(block.value)
                df = pd.read_excel(BASE_DIR + MEDIA_URL + str(block.value.file))

                if not df.empty:
                    df.columns = df.columns.str.lower()
                    df["start date"] = pd.to_datetime(df["start date"])
                    df["end date"] = pd.to_datetime(df["end date"])
                    now = datetime.now()
                    filtered_df = df[
                        (df["start date"] <= now) & (df["end date"] >= now)
                    ]
                    if len(filtered_df) > 0:
                        links[title] = []
                    for i, row in filtered_df.iterrows():
                        link_text = row["link text"]
                        link_url = row["url"]
                        links[title].append((link_url, link_text))
        return links

    def get_context(self, request):
        context = super(PublicBasePage, self).get_context(request)
        self.location_and_hours = get_hours_and_location(self)
        unit = self.location_and_hours["page_unit"]
        current_site = Site.find_for_request(request)

        try:
            location_id = self.location_and_hours["page_location"].id
            location = str(self.location_and_hours["page_location"])
            is_law = False
            if location_id == 3393:
                is_law = True
            context["page_unit"] = str(unit)
            context["page_location"] = location
            context["page_location_id"] = location_id
            # context['current_building_hours'] = self.location_and_hours['hours']
            context["address"] = self.location_and_hours["address"]
            # context['all_building_hours'] = get_all_building_hours()
            context["chat_url"] = get_unit_chat_link(unit, request)
            if location:
                context["directory_link"] = self.get_directory_link_by_location(
                    location, True
                )
        except AttributeError:
            logger = logging.getLogger(__name__)
            logger.error("Context variables not set in PublicBasePage.")

        context["libcalid"] = self.location_and_hours["libcalid"]
        context["granular_libcalid"] = self.get_granular_libcal_lid(self.unit)
        context["libcaliid"] = LIBCAL_IID
        context["has_granular_hours"] = self.has_granular_hours()
        (
            context["all_spaces_link"],
            context["quiet_spaces_link"],
            context["collaborative_spaces_link"],
        ) = self.get_spaces_links(self.location_and_hours)

        sidebar = self.has_left_sidebar(context)
        section_info = self.get_banner(current_site)
        branch_name = section_info[3]
        has_alert = False if not get_alert(current_site) else True
        context["has_left_sidebar"] = sidebar
        context["content_div_css"] = self.get_conditional_css_classes(
            "content", sidebar
        )
        context["breadcrumb_div_css"] = self.get_conditional_css_classes(
            "breadcrumbs", sidebar
        )
        context["sidebartitle"] = self.get_sidebar_title()[0]
        context["sidebartitleurl"] = self.get_sidebar_title()[1]
        context["branch_lib_css"] = self.get_branch_lib_css_class()
        context["hours_page_url"] = self.get_hours_page(request)
        context["is_hours_page"] = self.id == HOURS_PAGE
        context["has_banner"] = section_info[0]
        context["banner"] = section_info[1]
        context["banner_feature"] = section_info[2]
        context["banner_title"] = section_info[3]
        context["banner_subtitle"] = section_info[4]
        context["banner_url"] = section_info[5]
        context["banner_page_title"] = section_info[6]
        # A page using its section's banner names the section in it, and in
        # its <title>; the banner's own page already carries that name.
        banner_inherited = section_info[0] and not getattr(self, "banner_image", None)
        context["banner_inherited"] = banner_inherited
        context["branch_title"] = branch_name if banner_inherited else ""
        context["page_type"] = str(self.specific.__class__.__name__)
        context["events_feed"] = self.events_feed_url
        context["news_feed"] = self.get_news(self.news_feed_source, 4)
        context["unfriendly_a"] = (
            True if self.friendly_name.strip() in UNFRIENDLY_ARTICLES else False
        )
        context["is_law"] = is_law
        context["has_alert"] = has_alert
        if has_alert:
            (
                context["alert_message"],
                context["alert_level"],
                context["alert_more_info"],
                context["alert_link"],
            ) = get_alert(current_site)

        try:
            context["news_page"] = (
                self.external_news_page
                if self.external_news_page
                else self.internal_news_page.relative_url(current_site)
            )
        except AttributeError:
            context["news_page"] = ""

        try:
            carousel = self.carousel_items.all()
        except AttributeError:
            carousel = []
        context["carousel_items"] = carousel
        context["carousel_multi"] = len(carousel) > 1
        # A body with sections is a landing page: the new base keeps
        # Bootstrap's heading sizes there (Typography › Headings).
        body = getattr(self, "body", None) or []
        context["has_sections"] = any(
            getattr(block, "block_type", None) == "section" for block in body
        )

        # Reusable Content Blocks for sidebar
        try:
            reusable_content = self.reusable_content.all()
        except AttributeError:
            reusable_content = []
        context["reusable_content"] = reusable_content

        # Data structure for generating a
        # sitemap display of child pages
        index_pages = [
            {
                "title": self.title,
                "url": self.relative_url(current_site),
                "children": [],
            }
        ]

        # Build sitemap listing of child pages
        # in html format.
        if self.enable_index and self.display_hierarchical_listing:
            index_pages[0]["children"] = list(
                map(
                    lambda p: recursively_add_children(p, current_site),
                    self.get_children().live(),
                )
            )
        elif self.enable_index:
            index_pages[0]["children"] = list(
                map(
                    lambda p: {
                        "title": p.title,
                        "url": p.relative_url(current_site),
                        "children": [],
                    },
                    self.get_children().live(),
                )
            )
        index_pages_html = get_index_html(index_pages[0]["children"])
        context["index_pages_html"] = index_pages_html
        # The new base renders the same tree through a template, which
        # escapes page titles; index_pages_html serves the old base (#1128).
        context["index_pages"] = index_pages[0]["children"]
        context["cgi_mail"] = CGI_MAIL_SERVICE
        context["item_servlet"] = ITEM_SERVLET
        context["springshare_pp"] = SPRINGSHARE_PRIVACY_POLICY
        context["link_queue"] = self.get_link_queue()

        return context

    def get_spaces_links(self, data):
        """
        Get the all the links for the find spaces module.
        Includes a link to the quiet study, collaborative
        study, and unfilterd location browses. These
        are filtered by building when appropriate.

        Args:
            data: mixed dictionary or objects and strings
            created by base.utils.get_hours_and_location.

        Returns:
            List of strings. These are links into the
            locations browse with filtered by building,
            and feature as needed. Links are ordered in
            the list like this:

            1. All spaces link
            2. Quiet spaces link
            3. Collaborative spaces link
        """
        base_url = "/spaces/"

        # A new page has no unit until the editor picks one; its preview
        # links to every space meanwhile, rather than failing.
        if self.unit is None or self.unit.id == ROOT_UNIT:
            all_spaces = base_url
            quiet_spaces = "%s?%s" % (
                base_url,
                urllib.parse.urlencode({"feature": "is_quiet_zone"}),
            )
            collaborative_spaces = "%s?%s" % (
                base_url,
                urllib.parse.urlencode({"feature": "is_collaboration_zone"}),
            )
        else:
            all_spaces = "%s?%s" % (
                base_url,
                urllib.parse.urlencode({"building": str(data["page_location"])}),
            )
            quiet_spaces = "%s?%s" % (
                base_url,
                urllib.parse.urlencode(
                    {"building": str(data["page_location"]), "feature": "is_quiet_zone"}
                ),
            )
            collaborative_spaces = "%s?%s" % (
                base_url,
                urllib.parse.urlencode(
                    {
                        "building": str(data["page_location"]),
                        "feature": "is_collaboration_zone",
                    }
                ),
            )
        return [all_spaces, quiet_spaces, collaborative_spaces]

    def get_sitemap_urls(self, request):
        """
        Override the default get_sitemap_urls method to exclude
        pages we don't want in the sitemap xml.

        Args:
            request, object.

        Returns:
            list of dictionaries with sitemap data.
        """
        if self.exclude_from_sitemap_xml:
            return []
        else:
            return super(PublicBasePage, self).get_sitemap_urls(request)

    def get_friendly_name(self):
        """
        Get the friendly name of the unit associated
        with any given page. If the unit doesn't have
        one, return an empty string.

        Returns:
            string, friendly name of assocaited unit
            with an extra space appended or an empty
            string if no friendly name is found.
        """
        try:
            return self.unit.friendly_name + " "
        except AttributeError:
            return ""

    @property
    def friendly_name(self):
        """
        Convenience method for handing the
        friendly name to the templates.
        """
        return self.get_friendly_name()


class IntranetPlainPage(BasePage):
    body = StreamField(
        IntranetDefaultBodyFields(),
    )

    subpage_types = [
        "base.IntranetIndexPage",
        "base.IntranetPlainPage",
        "cgimail_editor.CGIMailFormEditorPage",
        "intranettocs.TOCPage",
    ]

    search_fields = BasePage.search_fields + [
        index.SearchField("body"),
    ]

    # CGIMail Form
    cgi_mail_form = models.TextField(
        blank=True,
        help_text="JSON representing the fields of a form. Must \
follow a strict schema. Contact DLDC for help with this",
    )

    cgi_mail_form_thank_you_text = RichTextField(
        blank=True, help_text="Text to display after the form has been submitted"
    )

    content_panels = (
        Page.content_panels + [FieldPanel("body")] + BasePage.content_panels
    )

    widget_content_panels = [
        MultiFieldPanel(
            [
                FieldPanel("cgi_mail_form_thank_you_text"),
                FieldPanel("cgi_mail_form"),
            ],
            heading="CGIMail Form",
        ),
    ]

    edit_handler = TabbedInterface(
        [
            ObjectList(content_panels, heading="Content"),
            ObjectList(PublicBasePage.promote_panels, heading="Promote"),
            ObjectList(Page.settings_panels, heading="Settings", classname="settings"),
            *widget_tabs(widget_content_panels),
        ]
    )

    def get_context(self, request):
        context = super(IntranetPlainPage, self).get_context(request)

        context["cgi_mail"] = CGI_MAIL_SERVICE
        context["item_servlet"] = ITEM_SERVLET

        return context


class IntranetIndexPage(BasePage):
    intro = StreamField(
        DefaultBodyFields(),
        blank=True,
    )
    display_hierarchical_listing = models.BooleanField(default=False)
    body = StreamField(
        DefaultBodyFields(),
        blank=True,
    )

    subpage_types = [
        "base.IntranetIndexPage",
        "base.IntranetPlainPage",
        "cgimail_editor.CGIMailFormEditorPage",
        "intranettocs.TOCPage",
    ]

    content_panels = (
        Page.content_panels
        + [
            FieldPanel("intro"),
            FieldPanel("display_hierarchical_listing"),
            FieldPanel("body"),
        ]
        + BasePage.content_panels
    )

    search_fields = PublicBasePage.search_fields + [
        index.SearchField("intro"),
        index.SearchField("body"),
    ]

    def get_context(self, request):
        context = super(IntranetIndexPage, self).get_context(request)

        pages = [
            {
                "title": self.title,
                "url": self.url,
                "children": [],
            }
        ]

        if self.display_hierarchical_listing:

            def recursively_add_children(page):
                return {
                    "title": page.title,
                    "url": page.url,
                    "children": list(
                        map(
                            lambda p: recursively_add_children(p),
                            page.get_children().live(),
                        )
                    ),
                }

            pages[0]["children"] = list(
                map(lambda p: recursively_add_children(p), self.get_children().live())
            )

        else:
            pages[0]["children"] = list(
                map(
                    lambda p: {"title": p.title, "url": p.url, "children": []},
                    self.get_children().live(),
                )
            )

        context["pages"] = pages[0]["children"]
        return context
