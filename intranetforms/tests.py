from django.test import TestCase

from intranetforms.models import IntranetFormPage


class TestIntranetFormPageForm(TestCase):
    """The Bootstrap 5 classes get_form puts on the form builder's widgets."""

    def test_widgets_get_bootstrap_5_classes(self):
        from django import forms
        from wagtail.contrib.forms.forms import BaseForm

        class Fields(BaseForm):
            name = forms.CharField()
            color = forms.ChoiceField(choices=[("r", "Red")])
            agree = forms.BooleanField()
            kinds = forms.MultipleChoiceField(
                choices=[("a", "A")], widget=forms.CheckboxSelectMultiple
            )

        page = IntranetFormPage(title="Ask")
        page.get_form_class = lambda: Fields
        form = page.get_form(page=page, user=None)
        self.assertEqual(form.fields["name"].widget.attrs["class"], "form-control")
        self.assertEqual(form.fields["color"].widget.attrs["class"], "form-select")
        self.assertEqual(form.fields["agree"].widget.attrs["class"], "form-check-input")
        self.assertEqual(form.fields["kinds"].widget.attrs["class"], "form-check-input")

    def test_errors_and_help_text_describe_their_fields(self):
        from django import forms
        from django.template.loader import render_to_string
        from wagtail.contrib.forms.forms import BaseForm

        class Fields(BaseForm):
            name = forms.CharField(help_text="Your <b>full</b> name")
            kinds = forms.MultipleChoiceField(
                choices=[("a", "A")],
                widget=forms.CheckboxSelectMultiple,
                help_text="Pick any",
            )

        page = IntranetFormPage(title="Ask", slug="ask")
        page.get_form_class = lambda: Fields
        form = page.get_form({"name": ""}, page=page, user=None)
        form.is_valid()
        html = render_to_string(
            "intranetforms/intranet_form_page.html", {"page": page, "form": form}
        )
        self.assertIn('aria-describedby="id_name_helptext id_name_errors"', html)
        self.assertIn('id="id_name_errors"', html)
        self.assertIn("Your <b>full</b> name", html)
        self.assertIn(
            '<fieldset class="mb-3" aria-describedby="id_kinds_helptext', html
        )
