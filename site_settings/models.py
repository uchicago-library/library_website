from django.core.cache import cache
from django.db import models
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver
from modelcluster.fields import ParentalKey
from modelcluster.models import ClusterableModel
from wagtail import blocks
from wagtail.admin.panels import FieldPanel, InlinePanel, MultiFieldPanel
from wagtail.contrib.settings.models import (
    BaseGenericSetting,
    BaseSiteSetting,
    register_setting,
)
from wagtail.fields import StreamField
from wagtail.models import Orderable
from wagtail.snippets.models import register_snippet


@register_setting(icon="warning")
class EmergencyHours(BaseSiteSetting):
    enable = models.BooleanField(
        default=False,
        help_text='Checking this box will enable "Emergency Hours" and \
                   replace the hours dropdown in the public website header',
    )
    link_text = models.CharField(
        max_length=35,
        blank=True,
        help_text='Optional hours link text to display in the header. \
                   Defaults to "View Hours" if nothing is set',
    )

    panels = [
        MultiFieldPanel(
            [
                FieldPanel("enable"),
                FieldPanel("link_text"),
            ],
            heading="Emergency Hours",
        )
    ]


@register_setting(icon="mail")
class ContactInfo(BaseSiteSetting):
    report_a_problem = models.URLField(
        max_length=200,
        null=False,
        blank=False,
        default=(
            "https://www.lib.uchicago.edu/research/help/ask-librarian/ask-contact/"
        ),
    )

    panels = [
        FieldPanel("report_a_problem"),
    ]


class ExcludedCNetID(Orderable, models.Model):
    """
    CNetID to exclude from staff directory sync.
    """

    settings = ParentalKey(
        "StaffSyncSettings", on_delete=models.CASCADE, related_name="excluded_cnetids"
    )
    cnetid = models.CharField(
        max_length=25, help_text="CNetID to exclude from staff directory sync"
    )
    note = models.CharField(
        max_length=300,
        blank=True,
        help_text="Optional note explaining why this person is excluded from sync",
    )

    panels = [
        FieldPanel("cnetid"),
        FieldPanel("note"),
    ]

    def __str__(self):
        return self.cnetid


@register_setting(icon="user")
class StaffSyncSettings(BaseGenericSetting, ClusterableModel):
    """
    Settings for staff directory synchronization.
    Applies globally across all sites.
    """

    panels = [
        InlinePanel("excluded_cnetids", label="Excluded CNetIDs"),
    ]


@register_setting(icon="doc-full")
class NewsFeedSettings(BaseGenericSetting):
    """
    Settings for the library news feed display.
    Only applies to the public site.
    """

    default_visible = models.PositiveIntegerField(
        default=9,
        help_text="Number of news items to display initially on the news index page",
    )
    increment_by = models.PositiveIntegerField(
        default=12,
        help_text='Number of additional news items to load when "Load More" is clicked',
    )

    panels = [
        MultiFieldPanel(
            [
                FieldPanel("default_visible"),
                FieldPanel("increment_by"),
            ],
            heading="News Feed Display Settings",
        )
    ]


class QuickNumber(Orderable, models.Model):
    """
    A phone number or link to display in directory quick numbers.
    """

    group = ParentalKey(
        "QuickNumberGroup", on_delete=models.CASCADE, related_name="numbers"
    )
    label = models.CharField(
        max_length=100,
        help_text='Display label (e.g., "Main Telephone", "Circulation")',
    )
    number = models.CharField(
        max_length=20, blank=True, help_text='Phone number (e.g., "773-702-8740")'
    )
    link = models.ForeignKey(
        "wagtailcore.Page",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        help_text="Optional page link instead of phone number",
    )

    panels = [
        FieldPanel("label"),
        FieldPanel("number"),
        FieldPanel("link"),
    ]

    def __str__(self):
        return f"{self.label}: {self.number or 'link'}"


@register_snippet
class QuickNumberGroup(ClusterableModel):
    """
    Groups of quick numbers for libraries/departments in the directory.
    """

    slug = models.SlugField(
        max_length=255,
        unique=True,
        help_text='Identifier for this group (e.g., "the-joseph-regenstein-library")',
    )
    display_name = models.CharField(
        max_length=255,
        help_text="Human-readable name for this group",
    )
    is_default = models.BooleanField(
        default=False,
        help_text="Use this group as the default fallback when no specific quick numbers are found",
    )

    panels = [
        FieldPanel("slug"),
        FieldPanel("display_name"),
        FieldPanel("is_default"),
        InlinePanel("numbers", label="Quick Numbers"),
    ]

    def clean(self):
        """Validate that only one group is set as default."""
        super().clean()
        if self.is_default:
            existing = QuickNumberGroup.objects.filter(is_default=True).exclude(
                pk=self.pk
            )
            if existing.exists():
                from django.core.exceptions import ValidationError

                raise ValidationError(
                    "Another group is already set as default. Please unset that one first."
                )

    def __str__(self):
        return self.display_name or self.slug or f"Quick Numbers Group {self.pk}"

    class Meta:
        verbose_name = "Quick Numbers Group"
        verbose_name_plural = "Quick Numbers Groups"


# Cache invalidation signals for Quick Numbers
@receiver(post_save, sender=QuickNumberGroup)
@receiver(post_delete, sender=QuickNumberGroup)
@receiver(post_save, sender=QuickNumber)
@receiver(post_delete, sender=QuickNumber)
def invalidate_quick_nums_cache(sender, **kwargs):
    """Invalidate quick numbers cache when data changes."""
    cache.delete("quick_nums_dict")


# Main navigation (#1131)


def validate_nav_url(value):
    """A link's URL: a full web or mailto URL, a path on the site, or an anchor."""
    from django.core.exceptions import ValidationError

    if value and (
        not value.startswith(("http://", "https://", "mailto:", "/", "#"))
        or value.startswith(("//", "/\\"))
    ):
        raise ValidationError(
            'Use a full address (https://…), a path on this site (/borrow/) or "#…".'
        )


class NavLinkBlock(blocks.StructBlock):
    """A link in the main navigation: to a page, or to a URL."""

    text = blocks.CharBlock(
        max_length=60,
        help_text="What the link says. It should make sense read on its own.",
    )
    page = blocks.PageChooserBlock(
        required=False, help_text="A page on the site. Use this or a URL."
    )
    url = blocks.CharBlock(
        required=False,
        label="URL",
        validators=[validate_nav_url],
        help_text="A full address, or a path on this site such as /borrow/.",
    )
    tracking_label = blocks.CharBlock(
        required=False,
        help_text="Leave blank. Only set it to keep an older analytics label.",
    )

    def clean(self, value):
        from django.core.exceptions import ValidationError
        from wagtail.blocks import StructBlockValidationError

        value = super().clean(value)
        if bool(value.get("page")) == bool(value.get("url")):
            raise StructBlockValidationError(
                block_errors={
                    "url": ValidationError("Choose a page or enter a URL: one of them.")
                }
            )
        return value

    class Meta:
        icon = "link"
        label_format = "{text}"
        form_classname = "struct-block nav-link-block"


class NavGroupBlock(blocks.StructBlock):
    """A titled group of links: one column of a dropdown."""

    title = blocks.CharBlock(max_length=40)
    links = blocks.ListBlock(NavLinkBlock(), min_num=1, max_num=20, collapsed=True)

    class Meta:
        icon = "list-ul"
        label_format = "{title}"


class NavDropdownBlock(blocks.StructBlock):
    """A dropdown in the navigation bar: a label and up to eight groups."""

    label = blocks.CharBlock(
        max_length=30,
        help_text="The full label, such as “Borrow & Request”. Each label must be unique.",
    )
    short_label = blocks.CharBlock(
        required=False,
        max_length=15,
        help_text="Optional. Shown on medium screens, where the bar is narrow: “Borrow”.",
    )
    full_label_from = blocks.ChoiceBlock(
        choices=[("lg", "Large screens"), ("xl", "Extra-large screens")],
        default="lg",
        help_text="With a short label: from which screen size the full label shows.",
    )
    groups = blocks.ListBlock(
        NavGroupBlock(),
        min_num=1,
        max_num=8,
        collapsed=True,
        help_text="One to eight groups. Large screens show up to four side by "
        "side, then start a new row.",
    )

    class Meta:
        icon = "arrow-down-big"
        label_format = "{label}"


class NavItemsBlock(blocks.StreamBlock):
    """The navigation bar's items, in order."""

    dropdown = NavDropdownBlock()
    link = NavLinkBlock(label="Link (no dropdown)")

    def clean(self, value):
        from django.core.exceptions import ValidationError

        value = super().clean(value)
        labels = [
            child.value["label"].strip().lower()
            for child in value
            if child.block_type == "dropdown"
        ]
        if len(labels) != len(set(labels)):
            raise blocks.StreamBlockValidationError(
                non_block_errors=ValidationError(
                    "Each dropdown needs its own label: two have the same one."
                )
            )
        return value

    class Meta:
        max_num = 8
        # Open one item at a time: collapsed, each shows its label.
        collapsed = True


@register_setting(icon="list-ul")
class MainNavigation(BaseSiteSetting):
    """
    The links in each site's navigation bar: the public site's dropdowns,
    and Loop's sections. The header templates render them
    (base/includes/bs5/main_nav.html); the old header served to other sites
    by /external-include/ doesn't read this. Saving clears the page cache,
    so a change shows at once.
    """

    items = StreamField(
        NavItemsBlock(),
        blank=True,
        help_text=(
            "The navigation bar fits about seven dropdowns at most. Saving "
            "publishes the change straight away; there are no drafts."
        ),
    )

    panels = [FieldPanel("items")]

    class Meta:
        verbose_name = "Main navigation"


@receiver(post_save, sender=MainNavigation)
@receiver(post_save, sender=EmergencyHours)
def clear_page_cache_on_setting_save(sender, **kwargs):
    """
    Settings show on every page, and wagtail-cache keeps pages for hours,
    so clear the page cache when one of these is saved.
    """
    from wagtailcache.cache import clear_cache

    clear_cache()


# CSS fixes (review round 4 of #1109)


class CSSFix(models.Model):
    """
    A quick CSS fix added from the admin, without a deploy: a stylesheet
    rule for every page, for a page (and optionally the pages below it), or
    for the pages whose address starts with a path. Only superusers can see
    or edit them (CSSFixViewSet in site_settings/wagtail_hooks.py). Both
    sites' design system bases add the matching fixes to the page's <head>,
    after the design system's stylesheet ({% css_fixes %}).

    Meant for stopgaps: a fix that should last belongs in the design system.
    """

    ALL = "all"
    PAGE = "page"
    PAGE_AND_BELOW = "page_and_below"
    PATH = "path"
    SCOPES = [
        (ALL, "Every page, on both sites"),
        (PAGE, "One page"),
        (PAGE_AND_BELOW, "A page and the pages below it"),
        (PATH, "Pages whose address starts with a path"),
    ]

    name = models.CharField(
        max_length=255, help_text="What it fixes, and why, for whoever finds it later."
    )
    enabled = models.BooleanField(
        default=True,
        help_text="Untick to stop adding it to pages, without deleting it.",
    )
    scope = models.CharField(
        max_length=20, choices=SCOPES, default=PAGE_AND_BELOW, verbose_name="Applies to"
    )
    page = models.ForeignKey(
        "wagtailcore.Page",
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="+",
        help_text="For “One page” or “A page and the pages below it”.",
    )
    path = models.CharField(
        max_length=255,
        blank=True,
        help_text=(
            "For “Pages whose address starts with a path”, such as "
            "/scrc/ (on either site)."
        ),
    )
    css = models.TextField(
        verbose_name="CSS",
        help_text=(
            "Plain CSS, without <style> tags. Check it in a page's preview "
            "before saving: it applies as soon as it's saved."
        ),
    )
    updated = models.DateTimeField(auto_now=True)

    panels = [
        FieldPanel("name"),
        FieldPanel("enabled"),
        MultiFieldPanel(
            [FieldPanel("scope"), FieldPanel("page"), FieldPanel("path")],
            heading="Where",
        ),
        FieldPanel("css"),
    ]

    class Meta:
        ordering = ["name"]
        verbose_name = "CSS fix"
        verbose_name_plural = "CSS fixes"

    def __str__(self):
        return self.name

    def clean(self):
        from django.core.exceptions import ValidationError

        errors = {}
        if self.scope in (self.PAGE, self.PAGE_AND_BELOW) and not self.page_id:
            errors["page"] = "Choose the page."
        if self.scope == self.PATH and not self.path.startswith("/"):
            errors["path"] = "A path starting with /, such as /scrc/."
        if "<" in (self.css or ""):
            errors["css"] = (
                "Only CSS: no <style> or other tags. For a selector that needs "
                "“<”, write it another way."
            )
        if errors:
            raise ValidationError(errors)

    def applies_to(self, page, path):
        """Whether the fix applies to a page (or None) at a URL path."""
        if self.scope == self.ALL:
            return True
        if self.scope == self.PATH:
            return bool(path) and path.startswith(self.path)
        if page is None or not self.page_id:
            return False
        if self.scope == self.PAGE:
            return page.pk == self.page_id
        return page.pk == self.page_id or page.path.startswith(self.page.path)


@receiver(post_save, sender=CSSFix)
@receiver(post_delete, sender=CSSFix)
def clear_page_cache_on_css_fix_change(sender, **kwargs):
    """A fix applies at once: clear the page cache, as for settings."""
    from wagtailcache.cache import clear_cache

    clear_cache()
