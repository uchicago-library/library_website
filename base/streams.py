"""Walking a page's StreamFields, block by block (review round 4 of #1109)."""

from wagtail.blocks import ListBlock, StreamBlock, StructBlock
from wagtail.fields import StreamField


def walk_blocks(block, value):
    """Yields (block, value) for a block and every block inside it."""
    yield block, value
    if value is None:
        return
    if isinstance(block, StreamBlock):
        for child in value:
            yield from walk_blocks(child.block, child.value)
    elif isinstance(block, ListBlock):
        for item in value:
            yield from walk_blocks(block.child_block, getattr(item, "value", item))
    elif isinstance(block, StructBlock):
        for name, child_block in block.child_blocks.items():
            yield from walk_blocks(child_block, value.get(name))


def walk_page_blocks(page):
    """Yields (field name, block, value) for every block in a page."""
    for field in page._meta.get_fields():
        if not isinstance(field, StreamField):
            continue
        stream = getattr(page, field.name, None)
        for child in stream or ():
            for block, value in walk_blocks(child.block, child.value):
                yield field.name, block, value
