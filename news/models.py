from datetime import datetime

from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db import models
from django.utils import timezone
from wagtail.admin.panels import FieldPanel, HelpPanel, MultiFieldPanel
from wagtail.fields import RichTextField, StreamField
from wagtail.models import Page
from wagtail.search import index
from wagtail.snippets.models import register_snippet

from base.models import BasePage, NewsBodyFields, PublicBasePage


class NewsPage(BasePage):
    """
    News story content type used on intranet pages.
    """

    # Kept out of menus by default, unlike other pages (review round 5):
    # there are hundreds, and section menus would list them all.
    show_in_menus_default = False

    excerpt = RichTextField(
        blank=False,
        null=True,
        help_text="Shown on the News feed.",
    )
    author = models.ForeignKey(
        "staff.StaffPage",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="news_stories",
    )
    story_date = models.DateField(
        default=timezone.now,
        help_text="If you use Settings to publish a future post, put the publish date here. Otherwise, leave today as the story date.",
    )
    sticky_until = models.DateField(
        blank=True, null=True, help_text="To be used by Admin and HR only."
    )
    thumbnail = models.ForeignKey(
        "wagtailimages.Image",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    alt_text = models.CharField(
        max_length=100,
        blank=True,
        help_text=(
            "Describe the thumbnail's content and purpose for screen-reader "
            "users. Keep it concise. Required when a thumbnail is set."
        ),
    )
    body = StreamField(
        NewsBodyFields(),
        blank=False,
        null=False,
    )

    subpage_types = []

    content_panels = (
        Page.content_panels
        + [
            FieldPanel("body"),
            FieldPanel("author"),
            FieldPanel("story_date"),
            MultiFieldPanel(
                [
                    FieldPanel("thumbnail"),
                    FieldPanel("alt_text"),
                ],
                heading="Thumbnail",
            ),
            MultiFieldPanel(
                [
                    HelpPanel(template="news/blocks/excerpt_helppanel.html"),
                    FieldPanel("excerpt"),
                ],
                heading="Excerpt",
            ),
        ]
        + BasePage.content_panels
    )

    promote_panels = BasePage.promote_panels + [
        FieldPanel("sticky_until"),
    ]

    search_fields = PublicBasePage.search_fields + [
        index.SearchField("excerpt"),
        index.SearchField("author"),
        index.SearchField("thumbnail"),
        index.SearchField("body"),
    ]

    def clean(self):
        super().clean()
        if self.thumbnail and not self.alt_text.strip():
            raise ValidationError(
                {"alt_text": "Alt text is required when a thumbnail is set."}
            )

    @classmethod
    def get_stories(cls, sticky=False, now=None):
        """
        A handy function to efficiently get a list of news stories to display
        on Loop.

        Parameters:
        sticky -- A boolean. If this is set to True, the method will return
                  sticky stories only. Setting this to False returns non-sticky
                  stories only.
        now    -- A datetime.date(), or None. If None, the method will set now
                  to the current date. This parameter is present to make this
                  function easier to test.

        Returns:
        A django.core.paginator.Paginator object for Loop news stories.
        """

        if now is None:
            now = datetime.date(datetime.now())

        stories = cls.objects.filter(
            live=True,
            story_date__lte=now,
        ).order_by("-story_date", "-latest_revision_created_at")
        if sticky:
            stories = stories.filter(sticky_until__gte=now)
        else:
            stories = stories.exclude(sticky_until__gte=now)

        return Paginator(stories, 10)


class NewsIndexPage(BasePage):
    """
    Index page for intranet news stories.
    """

    max_count = 1
    subpage_types = ["news.NewsPage"]
    intro = RichTextField()

    content_panels = (
        Page.content_panels + [FieldPanel("intro")] + BasePage.content_panels
    )

    subpage_types = ["news.NewsPage"]

    search_fields = BasePage.search_fields + [
        index.SearchField("intro"),
    ]


@register_snippet
class NewsEmailAddition(models.Model, index.Indexed):
    include_in_email_dated = models.DateField(
        null=False,
        blank=False,
        default=datetime.now,
        help_text="Emails are send automatically via cron. Only email additions with the appropriate date will be attached to messages.",
    )
    text = RichTextField(
        help_text="Text to include in emails. This can include internal or external links."
    )

    panels = [FieldPanel("include_in_email_dated"), FieldPanel("text")]

    def __str__(self):
        return self.include_in_email_dated.strftime("%B %-d, %Y")
