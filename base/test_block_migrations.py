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
    HeadingBlocksToHeadingOperation,
    HeadingToHeadingBlocksOperation,
    StreamDataMigration,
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
