from django.test import TestCase
from wagtail.models import Page

from icon_list_boxes.models import IconAutoListBlock


class IconAutoListBlockTestCase(TestCase):
    def test_renders_inside_a_page(self):
        # Regression: {% include_block %} passes the page's context, which
        # get_context didn't accept (review round 10).
        root = Page.objects.get(depth=1)
        start = root.add_child(instance=Page(title="Start", slug="start"))
        start.add_child(instance=Page(title="Child", slug="child", show_in_menus=True))
        block = IconAutoListBlock()
        value = block.to_python({"icon": "fa-book", "starting_page": start.pk})
        html = block.render(value, context={"page": start})
        self.assertIn("Child", html)
