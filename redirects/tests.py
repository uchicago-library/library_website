from django.core.exceptions import ValidationError
from django.http import Http404
from django.test import RequestFactory, TestCase

from redirects.models import LoopRedirectPage, RedirectPage


class RedirectTargetTestCase(TestCase):
    """A redirect page needs a target (review round 11)."""

    def test_saving_asks_for_a_target(self):
        for model in [RedirectPage, LoopRedirectPage]:
            with self.subTest(model=model.__name__):
                page = model(title="Old address", slug="old")
                with self.assertRaises(ValidationError) as raised:
                    page.clean()
                self.assertIn("link_page", raised.exception.message_dict)
                page.link_external = "https://example.com/"
                page.clean()

    def test_redirects_to_its_target_or_is_a_404_without_one(self):
        request = RequestFactory().get("/old/")
        page = RedirectPage(title="Old", slug="old", link_external="https://x.example/")
        response = page.serve(request)
        self.assertEqual(
            (response.status_code, response["Location"]), (301, "https://x.example/")
        )
        with self.assertRaises(Http404):
            RedirectPage(title="Old", slug="old").serve(request)
