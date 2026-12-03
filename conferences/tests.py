from django.template.loader import render_to_string
from django.test import TestCase


class TestConferenceTemplates(TestCase):
    """Conference pages on the design system's base."""

    def render(self, template, **context):
        return render_to_string(
            template,
            {"self": {"title": "IFLA 2016", "has_right_sidebar": True}, **context},
        )

    def test_conference_page_with_its_theme_and_registration(self):
        html = self.render(
            "conferences/conference_page.html",
            page_theme_style="--theme-accent: #3796b6",
            main_registration=[
                {"link": "https://reg.example/", "button_text": "Register"},
                {"link": "https://reg.example/2", "button_text": "Workshops"},
            ],
            sponsors=[{"link": "", "content": "The Library"}],
        )
        self.assertIn("design_system/css/main.css", html)
        self.assertRegex(html, r'<body [^>]*class="[^"]*page-theme"')
        self.assertIn('class="btn btn-primary" data-ga-label="Register"', html)
        self.assertIn("<li>The Library</li>", html)
        # One main action per view: only the first registration link.
        self.assertIn('class="btn btn-default" data-ga-label="Workshops"', html)

    def test_sub_page_shares_the_conference_layout(self):
        html = self.render("conferences/conference_sub_page.html")
        self.assertIn("design_system/css/main.css", html)
        self.assertNotIn("page-theme", html)
