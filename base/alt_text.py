"""
Alt text checks, ported from the BMRC site (bmrc/streams/validators.py) in
review round 3 of #1109.

An image block is valid when it's marked decorative, or its alt text passes
validate_alt_text, or its alt text is blank and the image's own description
(Wagtail's default alt text, set in the image library) passes. Images in
rich text are checked when they have alt text; blank means decorative.
"""

import re
from html.parser import HTMLParser

from django.core.exceptions import ValidationError

GENERIC_ALT_WORDS = {
    "image",
    "photo",
    "picture",
    "graphic",
    "icon",
    "logo",
    "img",
    "art",
    "artwork",
    "thumbnail",
    "figure",
}

INVALID_ALT_VALUES = {"", "-", "--", ".", "na", "n/a", "none", "null", "untitled"}

FILE_EXTENSION = re.compile(r"\.(jpe?g|png|gif|bmp|svg|webp|tiff?|ico)$", re.I)

URL = re.compile(r"\bhttps?://\S+|\bwww\.\S+", re.I)


def validate_alt_text(value):
    """
    Refuses alt text that describes nothing: a placeholder, fewer than three
    letters, a file name, a URL, or only generic words ("a photo of an
    image").
    """
    text = re.sub(r"\s+", " ", str(value or "")).strip()
    if text.lower() in INVALID_ALT_VALUES:
        raise ValidationError(
            "Describe what the image shows, or mark it as decorative.",
            code="alt_text_required",
        )
    if len(re.sub(r"[^a-z]", "", text, flags=re.I)) < 3:
        raise ValidationError(
            "Alt text needs at least 3 letters. Describe what the image shows.",
            code="alt_text_too_short",
        )
    if FILE_EXTENSION.search(text):
        raise ValidationError(
            "Alt text can't be a file name. Describe what the image shows.",
            code="alt_text_filename",
        )
    if URL.search(text):
        raise ValidationError(
            "Alt text can't contain a URL. Describe what the image shows.",
            code="alt_text_url",
        )
    words = [
        word
        for word in re.sub(r"[^a-z0-9\s]", "", text.lower()).split()
        if len(word) >= 3
    ]
    if words and set(words) <= GENERIC_ALT_WORDS:
        raise ValidationError(
            'Say more than "image" or "photo": describe what it shows.',
            code="alt_text_too_generic",
        )


def is_valid_alt_text(value):
    try:
        validate_alt_text(value)
    except ValidationError:
        return False
    return True


def image_block_alt_error(value, alt_field="alt_text", decorative_field="decorative"):
    """
    The error for an image block's alt text field, or None when it's fine.
    value is the block's cleaned StructValue.
    """
    image = value.get("image")
    if not image or value.get(decorative_field):
        return None
    alt = (value.get(alt_field) or "").strip()
    if alt:
        try:
            validate_alt_text(alt)
        except ValidationError as error:
            return error
        return None
    if is_valid_alt_text(getattr(image, "description", "")):
        return None
    return ValidationError(
        "Describe what the image shows, or mark it as decorative. It can be "
        "left blank once the image has a description in the image library.",
        code="alt_text_required",
    )


class RichTextImageParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.alts = []

    def handle_starttag(self, tag, attrs):
        attrs = {key.lower(): value for key, value in attrs}
        if tag.lower() == "img":
            self.alts.append(attrs.get("alt"))
        elif tag.lower() == "embed" and attrs.get("embedtype") == "image":
            self.alts.append(attrs.get("alt"))


def validate_richtext_images_alt_text(value):
    """Checks the alt text of each image in rich text that has any."""
    html = value.source if hasattr(value, "source") else str(value or "")
    parser = RichTextImageParser()
    parser.feed(html)
    for index, alt in enumerate(parser.alts, start=1):
        if alt and alt.strip() and not is_valid_alt_text(alt):
            raise ValidationError(
                f"Image {index} in this text needs a better description: "
                "describe what it shows, or leave its alt text blank if it's "
                "decorative.",
                code="alt_text_invalid",
            )


def page_alt_text_warnings(page):
    """
    The alt text problems in a page's StreamFields, as sentences for a
    warning after saving. Since review round 4 they warn rather than stop
    the save: about 10,000 existing pages would otherwise refuse to save
    until every old image was fixed.
    """
    from base.models import AltTextMixin, CheckedRichTextBlock
    from base.streams import walk_page_blocks

    warnings = []
    for _field, block, value in walk_page_blocks(page):
        if isinstance(block, AltTextMixin) and value:
            error = image_block_alt_error(value)
            if error:
                image = value.get("image")
                warnings.append(f"“{image.title}”: {' '.join(error.messages)}")
        elif isinstance(block, CheckedRichTextBlock) and value:
            try:
                validate_richtext_images_alt_text(value)
            except ValidationError as error:
                warnings.append(" ".join(error.messages))
    return warnings
