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
