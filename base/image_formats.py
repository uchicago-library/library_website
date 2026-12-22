"""
Images in rich text use the same alignment words as the image block
(ImageFormatChoiceBlock in base/models.py): "Full width", "Left, text
beside", "Right, text beside". Wagtail's names, classes and renditions stay,
so stored rich text is unchanged; only the labels editors pick from differ.
"""

from wagtail.images.formats import (
    Format,
    register_image_format,
    unregister_image_format,
)

for name in ("fullwidth", "left", "right"):
    unregister_image_format(name)

register_image_format(
    Format("fullwidth", "Full width", "richtext-image full-width", "width-800")
)
register_image_format(
    Format("left", "Left, text beside", "richtext-image left", "width-500")
)
register_image_format(
    Format("right", "Right, text beside", "richtext-image right", "width-500")
)
