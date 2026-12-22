"""
The StreamField data migrations of the redesign (base/block_migrations.py),
on representative stored data: each operation forwards and backwards, and
StreamDataMigration on a page's live data and its revisions.
"""

import json

from django.apps import apps
from django.db import connection
from django.test import TestCase

from base.block_migrations import (
    ButtonGroupToButtonOperation,
    ButtonToButtonGroupOperation,
    ColumnsToStreamsOperation,
    HeadingBlocksToHeadingOperation,
    HeadingToHeadingBlocksOperation,
    ImageLinksToLinkCardsOperation,
    LinkCardsToImageLinksOperation,
    QuotesToPlainTextOperation,
    QuotesToRichTextOperation,
    RedesignBlocksOperation,
    RedesignBlocksReverseOperation,
    StreamDataMigration,
    StreamsToColumnsOperation,
)
from public.models import StandardPage

from .tests import boiler_plate

HEADINGS = [
    {"type": "h2", "value": "Plan your visit", "id": "a"},
    {"type": "paragraph", "value": {"paragraph": "<p>Text</p>"}, "id": "b"},
    {"type": "h3", "value": "Getting here", "id": "c"},
    {"type": "h5", "value": "Parking", "id": "d"},
    {"type": "h6", "value": "Orphaned, left alone", "id": "e"},
]


class HeadingOperationTestCase(TestCase):
    def test_headings_become_one_block_with_their_level(self):
        migrated = HeadingBlocksToHeadingOperation().apply(HEADINGS)
        self.assertEqual(
            migrated[0],
            {
                "type": "heading",
                "value": {"text": "Plan your visit", "level": "h2"},
                "id": "a",
            },
        )
        self.assertEqual(migrated[2]["value"], {"text": "Getting here", "level": "h3"})
        self.assertEqual(migrated[3]["value"]["level"], "h5")
        # Other blocks, and the undefined h6, are untouched.
        self.assertEqual(migrated[1], HEADINGS[1])
        self.assertEqual(migrated[4], HEADINGS[4])

    def test_reverse_restores_the_original_data(self):
        migrated = HeadingBlocksToHeadingOperation().apply(HEADINGS)
        self.assertEqual(HeadingToHeadingBlocksOperation().apply(migrated), HEADINGS)


class QuoteOperationTestCase(TestCase):
    QUOTES = [
        {
            "type": "blockquote",
            "value": {
                "quote": "Books & <maps>\nfor all.\n\nA second paragraph.",
                "attribution": "A reader",
            },
            "id": "a",
        },
        {
            "type": "pullquote",
            "value": {"quote": "<p><b>Bold</b> words</p>"},
            "id": "b",
        },
    ]

    def test_plain_text_becomes_escaped_paragraphs(self):
        migrated = QuotesToRichTextOperation().apply(self.QUOTES)
        self.assertEqual(
            migrated[0]["value"],
            {
                "quote": "<p>Books &amp; &lt;maps&gt;<br/>for all.</p>"
                "<p>A second paragraph.</p>",
                "attribution": "A reader",
            },
        )

    def test_pull_quotes_become_quotes_with_their_rich_text(self):
        migrated = QuotesToRichTextOperation().apply(self.QUOTES)
        self.assertEqual(
            migrated[1],
            {
                "type": "blockquote",
                "value": {"quote": "<p><b>Bold</b> words</p>", "attribution": ""},
                "id": "b",
            },
        )

    def test_reverse_restores_the_plain_text(self):
        migrated = QuotesToRichTextOperation().apply(self.QUOTES)
        reverted = QuotesToPlainTextOperation().apply(migrated)
        self.assertEqual(reverted[0], self.QUOTES[0])
        # A former pull quote can't be told apart, so it stays a quote.
        self.assertEqual(reverted[1]["type"], "blockquote")
        self.assertEqual(reverted[1]["value"]["quote"], "Bold words")


class StreamDataMigrationTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        boiler_plate(cls)
        cls.standard = StandardPage(
            title="Visit",
            page_maintainer=cls.staff,
            editor=cls.staff,
            content_specialist=cls.staff,
            unit=cls.unit,
        )
        cls.page.add_child(instance=cls.standard)
        cls.revision = cls.standard.save_revision()

    def store(self, data):
        """Write raw stream data, as the database held it before the change."""
        with connection.cursor() as cursor:
            cursor.execute(
                f'UPDATE "{StandardPage._meta.db_table}" SET body = %s '
                "WHERE page_ptr_id = %s",
                [json.dumps(data), self.standard.pk],
            )
        self.revision.content["body"] = json.dumps(data)
        self.revision.save(update_fields=["content"])

    def stored(self):
        with connection.cursor() as cursor:
            cursor.execute(
                f'SELECT body FROM "{StandardPage._meta.db_table}" '
                "WHERE page_ptr_id = %s",
                [self.standard.pk],
            )
            live = json.loads(cursor.fetchone()[0])
        self.revision.refresh_from_db()
        return live, json.loads(self.revision.content["body"])

    def migration(self):
        return StreamDataMigration(
            "public",
            "StandardPage",
            "body",
            HeadingBlocksToHeadingOperation(),
            HeadingToHeadingBlocksOperation(),
        )

    def test_live_data_and_revisions_migrate_and_reverse(self):
        self.store(HEADINGS)
        self.migration().run_forward(apps, None)
        live, revision = self.stored()
        for data in (live, revision):
            self.assertEqual(data[0]["type"], "heading")
            self.assertEqual(data[3]["value"], {"text": "Parking", "level": "h5"})
        self.migration().run_backward(apps, None)
        self.assertEqual(self.stored(), (HEADINGS, HEADINGS))

    def test_a_revision_without_the_field_is_skipped(self):
        self.store(HEADINGS)
        del self.revision.content["body"]
        self.revision.save(update_fields=["content"])
        self.migration().run_forward(apps, None)
        self.revision.refresh_from_db()
        self.assertNotIn("body", self.revision.content)

    def test_a_revision_saved_before_the_stream_field_is_skipped(self):
        for legacy in ("<p>Old rich text</p>", "", '"<p>A JSON string</p>"'):
            self.store(HEADINGS)
            self.revision.content["body"] = legacy
            self.revision.save(update_fields=["content"])
            self.migration().run_forward(apps, None)
            self.revision.refresh_from_db()
            self.assertEqual(self.revision.content["body"], legacy)


class ButtonOperationTestCase(TestCase):
    BUTTONS = [
        {
            "type": "button",
            "value": {
                "button_type": "btn-primary",
                "button_text": "Book a room",
                "link_external": "https://rooms.lib.uchicago.edu/",
                "link_page": None,
                "link_document": None,
            },
            "id": "a",
        },
        {
            "type": "button",
            "value": {
                "button_type": "btn-reserve",
                "button_text": "Reserve",
                "link_external": "",
                "link_page": 12,
                "link_document": None,
            },
            "id": "b",
        },
    ]

    def test_each_button_becomes_a_group_of_one(self):
        migrated = ButtonToButtonGroupOperation().apply(self.BUTTONS)
        self.assertEqual([c["type"] for c in migrated], ["button_group"] * 2)
        self.assertEqual([c["id"] for c in migrated], ["a", "b"])
        first, second = (c["value"] for c in migrated)
        self.assertEqual(first["main_action"], "first")
        self.assertEqual(second["main_action"], "")  # Reservation: plain
        self.assertEqual(
            first["buttons"][0]["value"],
            {
                "text": "Book a room",
                "link_page": None,
                "link_external": "https://rooms.lib.uchicago.edu/",
                "link_document": None,
            },
        )
        self.assertEqual(second["buttons"][0]["value"]["link_page"], 12)

    def test_reverse_restores_buttons(self):
        migrated = ButtonToButtonGroupOperation().apply(self.BUTTONS)
        reverted = ButtonGroupToButtonOperation().apply(migrated)
        self.assertEqual(reverted[0], self.BUTTONS[0])
        # Reservation has no equivalent, so it comes back as Secondary.
        self.assertEqual(reverted[1]["value"]["button_type"], "btn-default")
        self.assertEqual(reverted[1]["value"]["link_page"], 12)


class ColumnsOperationTestCase(TestCase):
    COLUMNS = [
        {
            "type": "columns_block",
            "value": [
                {"type": "new_column", "value": "<p>One</p>", "id": "c1"},
                {"type": "new_column", "value": "<p>Two</p>", "id": "c2"},
            ],
            "id": "a",
        }
    ]

    def test_each_column_becomes_a_stream_holding_its_text(self):
        migrated = ColumnsToStreamsOperation().apply(self.COLUMNS)
        columns = migrated[0]["value"]
        self.assertEqual([c["id"] for c in columns], ["c1", "c2"])
        self.assertEqual(columns[0]["value"][0]["type"], "text")
        self.assertEqual(columns[0]["value"][0]["value"], "<p>One</p>")
        # Running it again changes nothing.
        self.assertEqual(ColumnsToStreamsOperation().apply(migrated), migrated)

    def test_reverse_restores_the_rich_text(self):
        migrated = ColumnsToStreamsOperation().apply(self.COLUMNS)
        self.assertEqual(StreamsToColumnsOperation().apply(migrated), self.COLUMNS)


class ImageLinkOperationTestCase(TestCase):
    @staticmethod
    def image_link(n, **value):
        return {
            "type": "image_link",
            "value": {
                "image": None,
                "alt_text": f"Alt {n}",
                "icon": "fa-book",
                "link_text": f"Link {n}",
                "link_external": "https://a.example/",
                "link_page": None,
                "link_document": None,
                **value,
            },
            "id": f"i{n}",
        }

    def test_runs_of_image_links_become_one_set_of_cards(self):
        stream = [
            self.image_link(1),
            self.image_link(2, link_text=""),
            {"type": "clear", "value": {}, "id": "c"},
            *[self.image_link(n) for n in range(3, 10)],
        ]
        migrated = ImageLinksToLinkCardsOperation().apply(stream)
        self.assertEqual(
            [b["type"] for b in migrated],
            ["link_cards", "clear", "link_cards", "link_cards"],
        )
        first = migrated[0]
        self.assertEqual(first["id"], "i1")
        titles = [c["value"]["title"] for c in first["value"]["cards"]]
        # Without link text, the alt text names the card.
        self.assertEqual(titles, ["Link 1", "Alt 2"])
        # Seven in a row split into six and one.
        self.assertEqual(len(migrated[2]["value"]["cards"]), 6)
        self.assertEqual(len(migrated[3]["value"]["cards"]), 1)

    def test_reverse_restores_one_image_link_per_card(self):
        stream = [self.image_link(1), self.image_link(2)]
        migrated = ImageLinksToLinkCardsOperation().apply(stream)
        reverted = LinkCardsToImageLinksOperation().apply(migrated)
        self.assertEqual([b["type"] for b in reverted], ["image_link"] * 2)
        self.assertEqual(reverted[0]["id"], "i1")
        self.assertEqual(reverted[1]["value"]["link_text"], "Link 2")
        self.assertEqual(reverted[1]["value"]["icon"], "fa-book")


class OddStoredDataTestCase(TestCase):
    def test_operations_cope_with_none_values_and_missing_keys(self):
        stream = [
            {"type": "button", "value": None, "id": "a"},
            {"type": "image_link", "value": {}},
            {"type": "columns_block", "value": None, "id": "c"},
            {"type": "blockquote", "value": None, "id": "d"},
        ]
        for forward, backward in [
            (ButtonToButtonGroupOperation(), ButtonGroupToButtonOperation()),
            (ImageLinksToLinkCardsOperation(), LinkCardsToImageLinksOperation()),
            (ColumnsToStreamsOperation(), StreamsToColumnsOperation()),
            (QuotesToRichTextOperation(), QuotesToPlainTextOperation()),
        ]:
            with self.subTest(operation=type(forward).__name__):
                backward.apply(forward.apply(stream))

    def test_a_column_of_only_buttons_reverses_to_empty_text(self):
        stream = [
            {
                "type": "columns_block",
                "value": [
                    {"type": "new_column", "value": [{"type": "buttons", "value": {}}]}
                ],
                "id": "a",
            }
        ]
        reverted = StreamsToColumnsOperation().apply(stream)
        self.assertEqual(reverted[0]["value"][0]["value"], "")


class RedesignBlocksOperationTestCase(TestCase):
    def test_runs_every_operation_in_one_pass_and_reverses(self):
        stream = (
            HEADINGS
            + ButtonOperationTestCase.BUTTONS
            + [
                {"type": "pullquote", "value": {"quote": "<p>Pulled</p>"}, "id": "p"},
                {"type": "new_column", "value": "<p>Not in columns</p>", "id": "n"},
            ]
        )
        migrated = RedesignBlocksOperation().apply(stream)
        self.assertEqual(
            [c["type"] for c in migrated],
            ["heading", "paragraph", "heading", "heading", "h6"]
            + ["button_group", "button_group", "blockquote", "new_column"],
        )
        self.assertEqual(migrated[5]["value"]["main_action"], "first")
        reverted = RedesignBlocksReverseOperation().apply(migrated)
        self.assertEqual(reverted[:6], stream[:6])
