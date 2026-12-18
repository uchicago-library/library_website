from django.test import SimpleTestCase, TestCase

from base.result import is_error, is_ok

from .ags import (
    diff_rows,
    pad_with_empties,
    validate_dataframe,
    validate_xlsx,
    xlsx_to_df,
)
from .views import comparison, convert_list_to_dict, parse_file, sort_aliases


class test_mail_aliases_view(SimpleTestCase):

    def test_comparison(self):
        alias1 = ("banana", "")
        alias2 = ("APPLE", "")
        alias3 = ("1Candy", "")
        alias4 = ("2Candy", "")
        alias5 = ("1dumplings", "")
        self.assertEqual(comparison(alias1, alias2), 1)
        self.assertEqual(comparison(alias1, alias3), -1)
        self.assertEqual(comparison(alias3, alias4), -1)
        self.assertEqual(comparison(alias3, alias5), -1)

    def test_sort_aliases(self):
        pre_sort = {
            "banana": [{"email": "banana@uchicago.edu"}],
            "APPLE": [{"email": "APPLE@uchicago.edu"}, {"note": "APPLES ARE GOOD"}],
            "1Candy": [{"email": "1Candy@uchicago.edu"}],
            "2Candy": [
                {"email": "2Candy@uchicago.edu"},
                {"email": "1_plus_1_Candy@uchicago.edu"},
            ],
            "1dumplings": [{"note": "1 dumplings are good"}],
        }
        post_sort = {
            "APPLE": [{"email": "APPLE@uchicago.edu"}, {"note": "APPLES ARE GOOD"}],
            "banana": [{"email": "banana@uchicago.edu"}],
            "1Candy": [{"email": "1Candy@uchicago.edu"}],
            "1dumplings": [{"note": "1 dumplings are good"}],
            "2Candy": [
                {"email": "2Candy@uchicago.edu"},
                {"email": "1_plus_1_Candy@uchicago.edu"},
            ],
        }
        self.assertEqual(sort_aliases(pre_sort), post_sort)

    def test_convert(self):

        raw = [
            {
                "plain_email": [
                    {"email": "i_am_plain@lib.uchicago.edu"},
                ]
            },
            {
                "triangle_brackets": [
                    {"email": "One-Tab Triangle\t<onetab@uchicago.edu>"},
                    {"email": "Two-Tab Triangle\t\t<twotab@uchicago.edu>"},
                ]
            },
            {"parentheses": [{"email": "parens@uchicago.edu (I Am Parentheses)"}]},
            {"local": [{"email": "catforum"}]},
            {"note": [{"note": "it's a note with emails@in.it for testing"}]},
            {
                "mixed": [
                    {"email": "parens@uchicago.edu (Surprise Parens!) "},
                    {"email": "surprise_plain@lib.uchicago.edu"},
                ]
            },
        ]

        expected = {
            "local": [{"local": "catforum"}],
            "mixed": [
                {
                    "parentheses": [
                        "Surprise Parens!",
                        "parens@uchicago.edu",
                        "parens@uchicago.edu (Surprise Parens!)",
                    ]
                },
                {"plain_email": "surprise_plain@lib.uchicago.edu"},
            ],
            "note": [{"note": "note: it's a note with emails@in.it for testing"}],
            "parentheses": [
                {
                    "parentheses": [
                        "I Am Parentheses",
                        "parens@uchicago.edu",
                        "parens@uchicago.edu (I Am Parentheses)",
                    ]
                }
            ],
            "plain_email": [{"plain_email": "i_am_plain@lib.uchicago.edu"}],
            "triangle_brackets": [
                {
                    "triangle_brackets": [
                        "One-Tab Triangle",
                        "onetab@uchicago.edu",
                        "One-Tab Triangle\t<onetab@uchicago.edu>",
                    ]
                },
                {
                    "triangle_brackets": [
                        "Two-Tab Triangle",
                        "twotab@uchicago.edu",
                        "Two-Tab Triangle\t\t<twotab@uchicago.edu>",
                    ]
                },
            ],
        }

        expected_p = {
            "parentheses": [
                {
                    "parentheses": [
                        "I Am Parentheses",
                        "parens@uchicago.edu",
                        "parens@uchicago.edu (I Am Parentheses)",
                    ]
                }
            ],
            "plain_email": [{"plain_email": "i_am_plain@lib.uchicago.edu"}],
        }

        expected_P = expected_p

        expected_l = {"local": [{"local": "catforum"}]}

        expected_L = expected_l

        self.assertEqual(convert_list_to_dict(raw), expected)
        self.assertEqual(convert_list_to_dict(raw, filt="p"), expected_p)
        self.assertEqual(convert_list_to_dict(raw, filt="P"), expected_P)
        self.assertEqual(convert_list_to_dict(raw, filt="l"), expected_l)
        self.assertEqual(convert_list_to_dict(raw, filt="L"), expected_L)
        self.assertEqual(convert_list_to_dict(raw, filt="*"), expected)
        self.assertEqual(convert_list_to_dict(raw, filt=""), expected)

    def test_bad_filepath(self):
        bad_json = parse_file("this_doesnt_exist.json")

        def is_error(js):
            try:
                _ = js["error"]
                return True
            except KeyError:
                return False

        self.assertTrue(is_error(bad_json))


with open("intranethome/test_data/export.xlsx", "rb") as f:
    good_xlsx = f.read()


with open("intranethome/test_data/export_bad_sheet_name.xlsx", "rb") as f:
    bad_sheet_name_xlsx = f.read()


with open("intranethome/test_data/export_bad_yearend_field.xlsx", "rb") as f:
    bad_column_field_xlsx = f.read()


rows1 = [["", "abc"], ["", "def"]]
rows2 = [["", "def"], ["", "ghi"]]


class test_ags_upload(SimpleTestCase):

    def test_good_xlsx_reads(self):
        df = xlsx_to_df(good_xlsx)
        self.assertTrue(is_ok(df))

    def test_bad_sheet_name_fails(self):
        df = xlsx_to_df(bad_sheet_name_xlsx)
        self.assertTrue(is_error(df))

    def test_bad_column_name_xlsx_reads(self):
        df = xlsx_to_df(bad_column_field_xlsx)
        self.assertTrue(is_ok(df))

    def test_bad_column_name_validate_df_fails(self):
        df = xlsx_to_df(bad_column_field_xlsx)
        validated = validate_dataframe(df)
        self.assertTrue(is_error(validated))

    def test_bad_column_validate_xlsx_fails(self):
        xlsx_result = validate_xlsx(bad_column_field_xlsx)
        self.assertTrue(is_error(xlsx_result))

    def test_diff_rows_one_diff(self):
        expected = (
            1,
            1,
            [
                ("", "", ["", "def"]),
                ("-", "background-color:  #fce6e9;", ["", "abc"]),
                ("+", "background-color:  #e4f7ea;", ["", "ghi"]),
            ],
        )
        self.assertEqual(diff_rows(rows1, rows2), expected)

    def test_diff_rows_no_diffs(self):
        expected = (0, 0, [("", "", ["", "def"]), ("", "", ["", "ghi"])])
        self.assertEqual(diff_rows(rows2, rows2), expected)

    def test_diff_rows_empties(self):
        self.assertEqual(diff_rows([], []), (0, 0, []))

    def test_pad_with_empties(self):
        lst = [1, 2, 3]
        expected = [
            ("", "table-active", 1),
            ("", "table-active", 2),
            ("", "table-active", 3),
        ]
        self.assertEqual(pad_with_empties(lst), expected)


class TestLoopTemplatesOnTheNewBase(TestCase):
    """#1126 templates on base/intranet_base_bs5.html."""

    def render(self, template, context):
        from django.contrib.auth.models import AnonymousUser
        from django.http import HttpRequest
        from django.template.loader import render_to_string

        request = HttpRequest()
        request.META["HTTP_HOST"] = "loopdev"
        request.user = AnonymousUser()
        return render_to_string(template, context, request=request)

    def test_mail_aliases_are_an_accordion_with_table_rows(self):
        html = self.render(
            "intranethome/mail_aliases.html",
            {
                "final_data": {
                    "web-team": [
                        {"triangle_brackets": ["Jane Doe", "jd@example.edu", "Web"]},
                        {"note": "Ask the desk"},
                    ]
                },
                "alphas": zip("AB", "ab"),
                "alias_filter": "a",
            },
        )
        self.assertNotIn("base/css/bootstrap.min.css", html)
        self.assertIn('class="accordion-button collapsed"', html)
        self.assertIn('<a href="mailto:jd@example.edu">Jane Doe</a>', html)
        self.assertIn('<td colspan="2">Ask the desk</td>', html)
        self.assertIn('href="/mailaliases/a/" aria-current="page"', html)
        self.assertNotIn("accordion.js", html)

    def test_toc_icon_list_uses_font_awesome_6(self):
        from icon_list_boxes.models import IconListBlock

        block = IconListBlock()
        html = block.render(
            block.to_python(
                {"icon": "fa-file-text-o", "heading": "Forms", "text": "<p>x</p>"}
            )
        )
        self.assertIn('class="fa-regular fa-file-lines fa-2x', html)
        self.assertIn('<h2 class="h5">Forms</h2>', html)

    def test_minutes_and_reports_are_a_definition_list_not_a_table(self):
        html = self.render(
            "base/minutes_and_reports_outer_table.html",
            {"table": {"May 1": [{"summary": "Notes", "url": "/n/"}]}},
        )
        self.assertNotIn("<table", html)
        self.assertIn('<dt class="mt-3">May 1</dt>', html)
        self.assertIn('<a href="/n/">Notes</a>', html)
