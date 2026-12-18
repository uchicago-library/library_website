from modelcluster.fields import ParentalKey
from wagtail.admin.panels import FieldPanel, InlinePanel, MultiFieldPanel
from wagtail.contrib.forms.models import AbstractEmailForm, AbstractFormField
from wagtail.fields import RichTextField

from base.models import AbstractBase, get_breadcrumbs


class IntranetFormField(AbstractFormField):
    page = ParentalKey("IntranetFormPage", related_name="form_fields")


class IntranetFormPage(AbstractEmailForm, AbstractBase):
    intro = RichTextField(blank=True)
    thank_you_text = RichTextField(blank=True)

    content_panels = (
        AbstractEmailForm.content_panels
        + [
            FieldPanel("intro"),
            InlinePanel("form_fields", label="Form fields"),
            FieldPanel("thank_you_text"),
            MultiFieldPanel(
                [
                    FieldPanel("to_address"),
                    FieldPanel("from_address"),
                    FieldPanel("subject"),
                ],
                "Email",
            ),
        ]
        + AbstractBase.content_panels
    )

    promote_panels = AbstractEmailForm.promote_panels + AbstractBase.left_sidebar_panels

    search_fields = []

    subpage_types = []

    def get_form(self, *args, **kwargs):
        """
        The form builder's form, with Bootstrap 5 classes on its widgets for
        intranet_form_page.html: .form-check-input on checkboxes and radio
        buttons, .form-select on selects, .form-control on the rest.
        """
        form = super().get_form(*args, **kwargs)
        for field in form.fields.values():
            widget = field.widget
            input_type = getattr(widget, "input_type", None)
            if input_type in ("checkbox", "radio"):
                css = "form-check-input"
            elif input_type == "select":
                css = "form-select"
            elif input_type == "hidden":
                continue
            else:
                css = "form-control"
            existing = widget.attrs.get("class", "")
            widget.attrs["class"] = f"{existing} {css}".strip()
        return form

    def get_context(self, request):
        context = super(IntranetFormPage, self).get_context(request)
        context["breadcrumbs"] = get_breadcrumbs(self)
        return context
