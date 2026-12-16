"""
StreamField data migrations for the redesign's block changes (#1113, #1123).

Each operation works on the raw JSON of a StreamBlock's children, so a migration keeps working whatever the block
definitions become later. Every app with a DefaultBodyFields field runs
RedesignBlocksOperation, which applies them all, from its own migration, with
body_field_migrations().
"""

import json
import re
import uuid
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


class ButtonToButtonGroupOperation(BaseBlockOperation):
    """
    Each button becomes a button group of one (D6). A Primary button becomes
    the group's main action. Secondary and Reservation become plain buttons:
    the design system has no reservation style.
    """

    def apply(self, block_value):
        mapped = []
        for child in block_value:
            if child["type"] == "button":
                value = child["value"] or {}
                item = {
                    "text": value.get("button_text", ""),
                    "link_page": value.get("link_page"),
                    "link_external": value.get("link_external") or "",
                    "link_document": value.get("link_document"),
                }
                child = {
                    **child,
                    "type": "button_group",
                    "value": {
                        "main_action": (
                            "first" if value.get("button_type") == "btn-primary" else ""
                        ),
                        "buttons": [
                            {"type": "item", "value": item, "id": str(uuid.uuid4())}
                        ],
                    },
                }
            mapped.append(child)
        return mapped

    @property
    def operation_name_fragment(self):
        return "button_to_button_group"


class ButtonGroupToButtonOperation(ButtonToButtonGroupOperation):
    """
    The reverse of ButtonToButtonGroupOperation: each button of a group
    becomes a button block, the first Primary if the group highlighted it.
    Former Reservation buttons come back as Secondary.
    """

    def apply(self, block_value):
        mapped = []
        for child in block_value:
            if child["type"] != "button_group":
                mapped.append(child)
                continue
            value = child["value"] or {}
            buttons = value.get("buttons") or []
            main = value.get("main_action") or ""
            for index, item in enumerate(buttons):
                button = item.get("value", item) if isinstance(item, dict) else {}
                primary = (main == "first" and index == 0) or (
                    main == "last" and index == len(buttons) - 1
                )
                mapped.append(
                    {
                        "type": "button",
                        "value": {
                            "button_type": "btn-primary" if primary else "btn-default",
                            "button_text": button.get("text", ""),
                            "link_external": button.get("link_external") or "",
                            "link_page": button.get("link_page"),
                            "link_document": button.get("link_document"),
                        },
                        "id": (child.get("id") if index == 0 else None)
                        or str(uuid.uuid4()),
                    }
                )
        return mapped

    @property
    def operation_name_fragment(self):
        return "button_group_to_button"


class ColumnsToStreamsOperation(BaseBlockOperation):
    """
    Each column of a columns block, stored as one rich text string, becomes a
    stream holding that text as its one "text" block (D9).
    """

    def apply(self, block_value):
        mapped = []
        for child in block_value:
            if child["type"] == "columns_block":
                columns = []
                for column in child["value"] or []:
                    if column.get("type") == "new_column" and isinstance(
                        column.get("value"), str
                    ):
                        column = {
                            **column,
                            "value": [
                                {
                                    "type": "text",
                                    "value": column["value"],
                                    "id": str(uuid.uuid4()),
                                }
                            ],
                        }
                    columns.append(column)
                child = {**child, "value": columns}
            mapped.append(child)
        return mapped

    @property
    def operation_name_fragment(self):
        return "columns_to_streams"


class StreamsToColumnsOperation(ColumnsToStreamsOperation):
    """
    The reverse of ColumnsToStreamsOperation: each column's text blocks are
    joined back into one rich text string. Button groups added since are
    dropped, as the old column can't hold them.
    """

    def apply(self, block_value):
        mapped = []
        for child in block_value:
            if child["type"] == "columns_block":
                columns = []
                for column in child["value"] or []:
                    if column.get("type") == "new_column" and isinstance(
                        column.get("value"), list
                    ):
                        text = "".join(
                            item["value"]
                            for item in column["value"]
                            if item.get("type") == "text"
                        )
                        column = {**column, "value": text}
                    columns.append(column)
                child = {**child, "value": columns}
            mapped.append(child)
        return mapped

    @property
    def operation_name_fragment(self):
        return "streams_to_columns"


class ImageLinksToLinkCardsOperation(BaseBlockOperation):
    """
    Each run of consecutive image_link blocks becomes one link_cards block,
    six cards at most (D8): Bootstrap 3 laid image links out three to a row,
    which separate blocks can't do on Bootstrap 5. A card's title is the old
    link text, or its alt text when there was none. The first block of a run
    keeps its id.
    """

    def apply(self, block_value):
        mapped = []
        run = []

        def flush():
            for start in range(0, len(run), 6):
                chunk = run[start : start + 6]
                mapped.append(
                    {
                        "type": "link_cards",
                        "value": {"cards": [self.card(c) for c in chunk]},
                        "id": chunk[0].get("id") or str(uuid.uuid4()),
                    }
                )
            run.clear()

        for child in block_value:
            if child["type"] == "image_link":
                run.append(child)
                continue
            flush()
            mapped.append(child)
        flush()
        return mapped

    @staticmethod
    def card(child):
        value = child["value"] or {}
        return {
            "type": "item",
            "value": {
                "title": value.get("link_text") or value.get("alt_text") or "",
                "description": "",
                "image": value.get("image"),
                "icon": value.get("icon") or "",
                "link_page": value.get("link_page"),
                "link_external": value.get("link_external") or "",
                "link_document": value.get("link_document"),
            },
            "id": str(uuid.uuid4()),
        }

    @property
    def operation_name_fragment(self):
        return "image_links_to_link_cards"


class LinkCardsToImageLinksOperation(ImageLinksToLinkCardsOperation):
    """
    The reverse of ImageLinksToLinkCardsOperation: each card becomes an
    image_link block, its title the link text. Descriptions are dropped.
    """

    def apply(self, block_value):
        mapped = []
        for child in block_value:
            if child["type"] != "link_cards":
                mapped.append(child)
                continue
            for index, item in enumerate((child["value"] or {}).get("cards") or []):
                card = item.get("value", item)
                mapped.append(
                    {
                        "type": "image_link",
                        "value": {
                            "image": card.get("image"),
                            "alt_text": "",
                            "icon": card.get("icon") or "",
                            "link_text": card.get("title", ""),
                            "link_external": card.get("link_external") or "",
                            "link_page": card.get("link_page"),
                            "link_document": card.get("link_document"),
                        },
                        "id": (child.get("id") if index == 0 else None)
                        or str(uuid.uuid4()),
                    }
                )
        return mapped

    @property
    def operation_name_fragment(self):
        return "link_cards_to_image_links"


class RedesignBlocksOperation(BaseBlockOperation):
    """
    All five block changes of the redesign in one pass, so each page and
    revision is read and written once: headings, quotes, buttons, columns,
    image links. The reverse undoes them in the opposite order.
    """

    FORWARD = (
        HeadingBlocksToHeadingOperation,
        QuotesToRichTextOperation,
        ButtonToButtonGroupOperation,
        ColumnsToStreamsOperation,
        ImageLinksToLinkCardsOperation,
    )

    def apply(self, block_value):
        for operation in self.FORWARD:
            block_value = operation().apply(block_value)
        return block_value

    @property
    def operation_name_fragment(self):
        return "redesign_blocks"


class RedesignBlocksReverseOperation(RedesignBlocksOperation):
    """The reverse of RedesignBlocksOperation."""

    FORWARD = (
        LinkCardsToImageLinksOperation,
        StreamsToColumnsOperation,
        ButtonGroupToButtonOperation,
        QuotesToPlainTextOperation,
        HeadingToHeadingBlocksOperation,
    )

    @property
    def operation_name_fragment(self):
        return "redesign_blocks_reverse"


def stream_data(stored):
    """
    The list of blocks a stored StreamField value holds, or None when it holds
    none. Values saved before the field was a StreamField (old rich text) and
    empty strings aren't JSON: Wagtail loads them as an empty stream that
    keeps the text, so they have no blocks to convert and are left alone.
    """
    if isinstance(stored, str):
        try:
            stored = json.loads(stored)
        except ValueError:
            return None
    return stored if isinstance(stored, list) else None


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
            raw = stream_data(instance.raw_content)
            if not raw:
                continue
            new = operation.apply(raw)
            if new == raw:
                continue
            stream_block = getattr(instance, field).stream_block
            setattr(instance, field, StreamValue(stream_block, new, is_lazy=True))
            changed.append(instance)
            if len(changed) >= CHUNK_SIZE:
                model.objects.bulk_update(changed, [field])
                changed = []
        if changed:
            model.objects.bulk_update(changed, [field])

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
            raw = stream_data(stored)
            if not raw:
                continue
            new = operation.apply(raw)
            if new == raw:
                continue
            content[field] = json.dumps(new) if isinstance(stored, str) else new
            revision.content = content
            changed.append(revision)
            # Written a batch at a time, so memory stays flat however many
            # revisions a page type has (production has over 140,000).
            if len(changed) >= CHUNK_SIZE:
                Revision.objects.bulk_update(changed, ["content"])
                changed = []
        if changed:
            Revision.objects.bulk_update(changed, ["content"])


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
