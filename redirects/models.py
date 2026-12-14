from django.core.exceptions import ValidationError
from django.http import Http404
from django.shortcuts import redirect
from wagtail.admin.panels import (
    FieldPanel,
    MultiFieldPanel,
    ObjectList,
    PageChooserPanel,
    TabbedInterface,
)
from wagtail.api import APIField
from wagtail.fields import StreamField
from wagtail.models import Page

from base.models import BasePage, DefaultBodyFields, LinkFields, PublicBasePage


class RedirectTargetMixin:
    """
    A redirect page needs somewhere to go (review round 11): saving asks for
    a page, an external link or a document. A target page unpublished later
    leaves the redirect with nowhere to go, which is a 404, not an error.
    """

    def clean(self):
        super().clean()
        if not (self.link_page_id or self.link_document_id or self.link_external):
            raise ValidationError(
                {
                    "link_page": "Choose a page, enter an external link, or "
                    "choose a document to redirect to."
                }
            )

    def serve(self, request):
        """
        Override the serve method to create a redirect.
        """
        link = self.link
        if not link:
            raise Http404("This redirect has no target.")
        return redirect(link, permanent=True)


class RedirectPage(RedirectTargetMixin, PublicBasePage, LinkFields):
    """
    Page object for setting up redirects that need to
    appear in the sidebar in a given section of the site.
    """

    body = StreamField(
        DefaultBodyFields(),
        blank=True,
    )

    subpage_types = []

    content_panels = (
        Page.content_panels
        + [
            MultiFieldPanel(
                [
                    PageChooserPanel("link_page"),
                    FieldPanel("link_external"),
                    FieldPanel("link_document"),
                ],
                heading="Redirect to",
            )
        ]
        + PublicBasePage.content_panels
    )

    admin_content_panels = [
        MultiFieldPanel(
            [
                FieldPanel("quicklinks_title"),
                FieldPanel("quicklinks"),
            ],
            heading="Quicklinks",
        ),
        FieldPanel("body"),
    ]

    edit_handler = TabbedInterface(
        [
            ObjectList(content_panels, heading="Content"),
            ObjectList(PublicBasePage.promote_panels, heading="Promote"),
            ObjectList(Page.settings_panels, heading="Settings", classname="settings"),
            ObjectList(admin_content_panels, heading="Admin"),
        ]
    )

    api_fields = PublicBasePage.api_fields + [APIField("body")]

    search_fields = []


class LoopRedirectPage(RedirectTargetMixin, BasePage, LinkFields):
    """
    Page object for setting up redirects in loop that need to
    appear in the sidebar in a given section of the site.
    """

    subpage_types = []

    content_panels = (
        Page.content_panels
        + [
            MultiFieldPanel(
                [
                    PageChooserPanel("link_page"),
                    FieldPanel("link_external"),
                    FieldPanel("link_document"),
                ],
                heading="Redirect to",
            )
        ]
        + BasePage.content_panels
    )

    search_fields = []
