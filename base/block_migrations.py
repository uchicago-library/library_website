"""
StreamField data migrations for the redesign's block changes (#1113, #1123).

Each operation works on the raw JSON of a StreamBlock's children, so a migration keeps working whatever the block
definitions become later. Every app with a DefaultBodyFields field runs them
from its own migration, with body_field_migrations().
"""

import json
import re
from html import unescape

from django.db.migrations import RunPython
from django.db.models import F, JSONField, Q
from django.db.models.functions import Cast
from django.utils.html import escape, strip_tags
from wagtail.blocks import StreamValue
from wagtail.blocks.migrations.operations import BaseBlockOperation

CHUNK_SIZE = 500

HEADING_LEVELS = ("h2", "h3", "h4", "h5")


class HeadingBlocksToHeadingOperation(BaseBlockOperation):
    """
    h2, h3, h4 and h5 CharBlocks become one "heading" StructBlock holding the
    text and the level. The reverse restores the four block types. The
    orphaned h6 type, which has no block definition, is left alone.
    """

    def apply(self, block_value):
        mapped = []
        for child in block_value:
            if child["type"] in HEADING_LEVELS:
                child = {
                    **child,
                    "type": "heading",
                    "value": {"text": child["value"], "level": child["type"]},
                }
            mapped.append(child)
        return mapped

    @property
    def operation_name_fragment(self):
        return "headings_to_heading"


class HeadingToHeadingBlocksOperation(HeadingBlocksToHeadingOperation):
    """The reverse of HeadingBlocksToHeadingOperation."""

    def apply(self, block_value):
        mapped = []
        for child in block_value:
            if child["type"] == "heading":
                value = child["value"] or {}
                level = value.get("level")
                child = {
                    **child,
                    "type": level if level in HEADING_LEVELS else "h2",
                    "value": value.get("text", ""),
                }
            mapped.append(child)
        return mapped

    @property
    def operation_name_fragment(self):
        return "heading_to_headings"


class QuotesToRichTextOperation(BaseBlockOperation):
    """
    blockquote's quote becomes rich text: the stored plain text is escaped
    and split into paragraphs at blank lines, with single line breaks kept.
    pullquote, rich text with no attribution, becomes a blockquote.
    """

    def apply(self, block_value):
        mapped = []
        for child in block_value:
            if child["type"] == "blockquote":
                value = dict(child["value"] or {})
                value["quote"] = text_to_paragraphs(value.get("quote") or "")
                child = {**child, "value": value}
            elif child["type"] == "pullquote":
                value = child["value"] or {}
                child = {
                    **child,
                    "type": "blockquote",
                    "value": {"quote": value.get("quote", ""), "attribution": ""},
                }
            mapped.append(child)
        return mapped

    @property
    def operation_name_fragment(self):
        return "quotes_to_rich_text"


class QuotesToPlainTextOperation(QuotesToRichTextOperation):
    """
    The reverse of QuotesToRichTextOperation: blockquote's quote goes back to
    plain text. Formatting is lost (links, bold, and anything else in former
    pull quotes or quotes written since); the words are kept. Former pull
    quotes can't be told apart, so they stay blockquotes.
    """

    def apply(self, block_value):
        mapped = []
        for child in block_value:
            if child["type"] == "blockquote":
                value = dict(child["value"] or {})
                value["quote"] = paragraphs_to_text(value.get("quote") or "")
                child = {**child, "value": value}
            mapped.append(child)
        return mapped

    @property
    def operation_name_fragment(self):
        return "quotes_to_plain_text"


def text_to_paragraphs(text):
    """Plain text as escaped HTML paragraphs, keeping single line breaks."""
    text = text.replace("\r\n", "\n").strip()
    if not text:
        return ""
    paragraphs = re.split(r"\n\s*\n", text)
    return "".join(
        "<p>" + "<br/>".join(escape(line) for line in p.split("\n")) + "</p>"
        for p in paragraphs
    )


def paragraphs_to_text(html):
    """The reverse of text_to_paragraphs, for HTML it produced."""
    html = re.sub(r"<br\s*/?>", "\n", html)
    html = re.sub(r"</p>\s*<p[^>]*>", "\n\n", html)
    return unescape(strip_tags(html)).strip()


class StreamDataMigration(RunPython):
    """
    Applies `forward` to the top-level stream of one StreamField, in the live
    data and in every revision of the model, and `backward` when the
    migration is reversed.

    Wagtail's MigrateStreamData migrates only the latest and live revisions,
    has no reverse, and fails on a revision saved before the field existed.
    Migrating every revision means restoring an old one never brings back a
    block type that no longer exists, whose content Wagtail would drop.
    Revisions without the field are skipped.
    """

    def __init__(self, app_name, model_name, field_name, forward, backward):
        self.app_name = app_name
        self.model_name = model_name
        self.field_name = field_name
        self.forward = forward
        self.backward = backward
        super().__init__(code=self.run_forward, reverse_code=self.run_backward)

    def deconstruct(self):
        return (
            self.__class__.__qualname__,
            [],
            {
                "app_name": self.app_name,
                "model_name": self.model_name,
                "field_name": self.field_name,
                "forward": self.forward,
                "backward": self.backward,
            },
        )

    def describe(self):
        return f"Migrate {self.model_name}.{self.field_name} StreamField data"

    def run_forward(self, apps, schema_editor):
        self.migrate(apps, self.forward)

    def run_backward(self, apps, schema_editor):
        self.migrate(apps, self.backward)

    def migrate(self, apps, operation):
        model = apps.get_model(self.app_name, self.model_name)
        field = self.field_name
        changed = []
        queryset = model.objects.annotate(raw_content=Cast(F(field), JSONField()))
        for instance in queryset.iterator(chunk_size=CHUNK_SIZE):
            raw = instance.raw_content
            if isinstance(raw, str):
                raw = json.loads(raw)
            if not raw:
                continue
            new = operation.apply(raw)
            if new == raw:
                continue
            stream_block = getattr(instance, field).stream_block
            setattr(instance, field, StreamValue(stream_block, new, is_lazy=True))
            changed.append(instance)
        for start in range(0, len(changed), CHUNK_SIZE):
            model.objects.bulk_update(changed[start : start + CHUNK_SIZE], [field])

        ContentType = apps.get_model("contenttypes", "ContentType")
        Revision = apps.get_model("wagtailcore", "Revision")
        # Revisions are matched on the object's id as well as the model's
        # content type: content type ids can disagree with the revisions'
        # after a fixture load (the dev database's do), and every model these
        # migrations touch is a page, so a page revision is matched by id.
        content_types = ContentType.objects.filter(
            app_label=model._meta.app_label, model=model._meta.model_name
        ) | ContentType.objects.filter(app_label="wagtailcore", model="page")
        object_ids = [str(pk) for pk in model.objects.values_list("pk", flat=True)]
        revisions = Revision.objects.filter(object_id__in=object_ids).filter(
            Q(content_type__in=content_types) | Q(base_content_type__in=content_types)
        )
        changed = []
        for revision in revisions.iterator(chunk_size=CHUNK_SIZE):
            content = revision.content or {}
            stored = content.get(field)
            if stored is None:
                continue
            raw = json.loads(stored) if isinstance(stored, str) else stored
            if not raw:
                continue
            new = operation.apply(raw)
            if new == raw:
                continue
            content[field] = json.dumps(new) if isinstance(stored, str) else new
            revision.content = content
            changed.append(revision)
        for start in range(0, len(changed), CHUNK_SIZE):
            Revision.objects.bulk_update(
                changed[start : start + CHUNK_SIZE], ["content"]
            )


def body_field_migrations(app_label, fields, forward, backward):
    """
    One StreamDataMigration per (model_name, field_name) of the app.
    """
    return [
        StreamDataMigration(
            app_name=app_label,
            model_name=model_name,
            field_name=field_name,
            forward=forward,
            backward=backward,
        )
        for model_name, field_name in fields
    ]
