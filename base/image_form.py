"""The image library's form (review round 3 of #1109)."""

from wagtail.images.forms import BaseImageForm

from base.alt_text import validate_alt_text


class ImageForm(BaseImageForm):
    """
    The image library's form (WAGTAILIMAGES_IMAGE_FORM_BASE). Its
    description is the image's default alt text, so it's labelled that way
    and checked like a block's alt text when given (base/alt_text.py).

    It isn't required: Wagtail's uploader creates the image before this form
    is shown, so "required on upload" would mean required on every later
    edit of the thousands of images that have none. Blocks fall back to it,
    and a page warns after saving about an image with neither alt text nor
    a good description. This check stays an error: it only looks at text
    the editor is typing, never at stored descriptions.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if "description" in self.fields:
            self.fields["description"].label = "Alt text"
            self.fields["description"].help_text = (
                "What the image shows, for people who can't see it. Pages use "
                "it unless they give their own."
            )

    def clean_description(self):
        description = self.cleaned_data.get("description", "")
        if description:
            validate_alt_text(description)
        return description
