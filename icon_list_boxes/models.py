from wagtail.blocks import (
    CharBlock,
    PageChooserBlock,
    RichTextBlock,
    StreamBlock,
    StructBlock,
)
from wagtail.models import Page


class IconListBlock(StructBlock):
    """
    A streamfield for aesthetically pleasing
    lists of links with an icon and heading.
    """

    icon = CharBlock(help_text="Add a Font Awesome icon name here")
    heading = CharBlock()
    text = RichTextBlock()

    class Meta:
        icon = "snippet"
        template = "intranettocs/blocks/icon_list.html"


class IconAutoListBlock(StructBlock):
    """
    A streamfield for aesthetically pleasing,
    automatically generated lists of links
    with an icon.
    """

    icon = CharBlock(help_text="Add a Font Awesome icon name here")
    starting_page = PageChooserBlock()

    def get_context(self, value, parent_context=None):
        # Wagtail passes the page's context when the block renders inside a
        # page ({% include_block %}); without the argument that's a TypeError.
        context = super().get_context(value, parent_context=parent_context)

        d = []
        if value["starting_page"]:
            url_path = value["starting_page"].url_path

            for child in (
                Page.objects.get(url_path=url_path)
                .get_children()
                .in_menu()
                .live()
                .specific()
            ):
                c = {"title": child.title, "url": child.url, "children": []}
                for grandchild in child.get_children().in_menu().live().specific():
                    c["children"].append(
                        {"title": grandchild.title, "url": grandchild.url}
                    )
                d.append(c)
        context["descendants"] = d
        return context

    class Meta:
        icon = "folder"
        template = "intranettocs/blocks/icon_automatic_directory_list.html"


class IconListCluster(StreamBlock):
    """
    Standard default streamfield options to be shared
    across content types.
    """

    list_block = IconListBlock()
    automatic_directory_list_block = IconAutoListBlock()
