"""
Content audit for the redesign (#1121): which stored content still uses
Bootstrap 3 or Font Awesome 4 markup. Template changes don't reach markup
saved in the database: rich text, raw HTML blocks and raw-HTML pages.

Scans every RichTextField, StreamField and raw-HTML TextField of every model:
live pages (each counted once, by its own type) and snippets. Reports each
page or snippet with the patterns found, and for each pattern whether a data
migration could fix it (a class-for-class swap) or it needs editing by hand.
Every raw HTML instance (each raw HTML block, and each raw-HTML field) is
listed, with a count of 0 when it holds none of the patterns, so the list
doubles as an inventory of raw HTML. Rich text is listed only where a
pattern is found.
It never changes content. Drafts and old revisions aren't scanned: check
pages with unpublished changes by hand before publishing them. A pattern
inside a code sample counts too.

    ./manage.py audit_bootstrap3_content
    ./manage.py audit_bootstrap3_content --csv audit.csv
    ./manage.py audit_bootstrap3_content --dry-run   # what would be scanned
"""

import csv
import re
from collections import Counter, defaultdict

from django.apps import apps
from django.core.management.base import BaseCommand
from django.db.models import TextField
from wagtail.blocks import RawHTMLBlock
from wagtail.fields import RichTextField, StreamField
from wagtail.models import Page

from base.streams import walk_blocks

MIGRATION = "data migration"
HAND = "edit by hand"
NONE = "none"
RICH_TEXT = "rich text"
RAW_BLOCK = "raw HTML block"
RAW_FIELD = "raw HTML field"

# Class tokens: (pattern name, regex on one class token, action, note).
CLASS_PATTERNS = [
    ("glyphicon", r"glyphicon(-[\w-]+)?", HAND, "Font Awesome 6 icon"),
    ("col-xs-*", r"col-xs-\d+", HAND, "Bootstrap 5 grid (col-*)"),
    (
        "col offset/push/pull",
        r"col-(xs|sm|md|lg)-(offset|push|pull)-\d+",
        HAND,
        "offset-*, order-*",
    ),
    (
        "panel-*",
        r"panel-(default|primary|success|info|warning|danger|heading|body|footer|title|group)",
        HAND,
        "card, or the design system's .panel",
    ),
    ("well", r"well(-sm|-lg)?", HAND, "card or .panel"),
    ("thumbnail", r"thumbnail", HAND, "card"),
    ("media-*", r"media(-left|-right|-body|-object|-heading)?", HAND, "d-flex"),
    (
        "hidden-*/visible-*",
        r"(hidden|visible)-(xs|sm|md|lg)(-block|-inline|-inline-block)?",
        HAND,
        "d-none, d-*-block",
    ),
    (
        "form-group/help-block",
        r"form-group|help-block|control-label|form-horizontal|input-group-btn|input-group-addon",
        HAND,
        "mb-3, form-text, form-label",
    ),
    (
        "navbar/nav-stacked",
        r"navbar-default|nav-stacked|navbar-toggle|dropdown-menu-right",
        HAND,
        "Bootstrap 5 nav",
    ),
    ("caret/close", r"caret|close", HAND, "dropdown-toggle, btn-close"),
    ("img-responsive", r"img-responsive", MIGRATION, "img-fluid"),
    ("pull-left/right", r"pull-(left|right)", MIGRATION, "float-start, float-end"),
    ("center-block", r"center-block", MIGRATION, "d-block mx-auto"),
    ("sr-only", r"sr-only(-focusable)?", MIGRATION, "visually-hidden(-focusable)"),
    (
        "label-*",
        r"label-(default|primary|success|info|warning|danger)",
        MIGRATION,
        "badge text-bg-*",
    ),
    ("btn-xs", r"btn-xs", MIGRATION, "btn-sm"),
    ("table-condensed", r"table-condensed", MIGRATION, "table-sm"),
    (
        "embed-responsive",
        r"embed-responsive(-item|-16by9|-4by3)?",
        MIGRATION,
        "ratio ratio-16x9",
    ),
    ("text-hide", r"text-hide", HAND, "visually-hidden text"),
    (
        "page-header/jumbotron",
        r"page-header|jumbotron",
        HAND,
        "a section, or spacing utilities",
    ),
    ("dl-horizontal", r"dl-horizontal", HAND, "a row with col-* on dt and dd"),
    ("btn-block", r"btn-block", MIGRATION, "w-100, or d-grid on the parent"),
    (
        "img-circle/img-rounded",
        r"img-(circle|rounded)",
        MIGRATION,
        "rounded-circle, rounded",
    ),
    ("text-left/right", r"text-(left|right)", MIGRATION, "text-start, text-end"),
    (
        "Font Awesome 4",
        r"fa",
        MIGRATION,
        "fa-solid fa-* (names mapped as base/templatetags/icon_tags.py does)",
    ),
]
CLASS_RES = [
    (n, re.compile(rf"^(?:{rx})$"), a, note) for n, rx, a, note in CLASS_PATTERNS
]
CLASS_ATTR = re.compile(r"""(?<![\w-])class\s*=\s*(["'])(.*?)\1""", re.I | re.S)
# Attributes, matched on the markup itself.
ATTR_PATTERNS = [
    (
        "data-toggle/data-target",
        re.compile(r"\sdata-(toggle|target|dismiss|parent)\s*=", re.I),
        HAND,
        "data-bs-* (and check the component still exists)",
    ),
]
ACTIONS = {n: (a, note) for n, _, a, note in CLASS_PATTERNS}
ACTIONS.update({n: (a, note) for n, _, a, note in ATTR_PATTERNS})
# TextFields that hold HTML rendered unescaped (|safe).
RAW_HTML_FIELD_NAMES = {"html", "raw_html", "body_html", "short_description"}
# Models whose markup nobody edits, such as oEmbed providers' embed code.
SKIP_MODELS = {"wagtailembeds.Embed"}


def strings(value):
    """Every string in a StreamField's stored JSON, at any depth."""
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for v in value.values():
            yield from strings(v)
    elif isinstance(value, (list, tuple)):
        for v in value:
            yield from strings(v)


def find_patterns(html):
    """Count the Bootstrap 3 and Font Awesome 4 patterns in some markup."""
    found = Counter()
    if "<" not in html:
        return found
    for _, classes in CLASS_ATTR.findall(html):
        for token in classes.split():
            for name, rx, _, _ in CLASS_RES:
                if rx.match(token):
                    found[name] += 1
    for name, rx, _, _ in ATTR_PATTERNS:
        found[name] += len(rx.findall(html))
    return +found


def is_content_field(field):
    """Whether a field holds stored markup."""
    return isinstance(field, (RichTextField, StreamField)) or (
        isinstance(field, TextField) and field.name in RAW_HTML_FIELD_NAMES
    )


def raw_html_blocks(obj, field):
    """The markup of each raw HTML block in a StreamField, nested ones too."""
    for child in getattr(obj, field.name, None) or ():
        for block, value in walk_blocks(child.block, child.value):
            if isinstance(block, RawHTMLBlock):
                yield str(value or "")


def stored_text(obj, field):
    if isinstance(field, StreamField):
        raw = getattr(obj, field.name).raw_data
        return "\n".join(strings(list(raw)))
    return getattr(obj, field.name) or ""


class Command(BaseCommand):
    help = (
        "List live pages and snippets whose stored content uses Bootstrap 3 "
        "or Font Awesome 4 markup (#1121), with the suggested fix. Read-only."
    )

    def add_arguments(self, parser):
        parser.add_argument("--csv", help="Also write the findings to this CSV file.")
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Only list the models and fields that would be scanned.",
        )

    def targets(self):
        """(model, fields, queryset) for every model with stored markup."""
        for model in apps.get_models():
            # Every field the model has, inherited ones too: a page is
            # scanned once, through its own type (exact_type).
            fields = [f for f in model._meta.get_fields() if is_content_field(f)]
            if not fields or model is Page or model._meta.label in SKIP_MODELS:
                continue
            if issubclass(model, Page):
                yield model, fields, model.objects.live().exact_type(model)
            elif not model._meta.abstract and not model._meta.proxy:
                yield model, fields, model.objects.all()

    def handle(self, *args, **options):
        targets = list(self.targets())
        if options["dry_run"]:
            for model, fields, qs in targets:
                self.stdout.write(
                    f"{model._meta.label}: {qs.count()} rows; "
                    + ", ".join(f.name for f in fields)
                )
            self.stdout.write(
                f"{len(targets)} models would be scanned. Nothing changed."
            )
            return

        rows = []
        totals = Counter()
        objects = defaultdict(set)
        raw_instances = Counter()
        for model, fields, qs in targets:
            for obj in qs.iterator():
                url = (obj.url if isinstance(obj, Page) else "") or ""
                base = {
                    "model": model._meta.label,
                    "id": obj.pk,
                    "title": str(obj)[:80],
                    "url": url,
                }
                for field in fields:
                    # (kind, location, patterns found) for each instance.
                    instances = []
                    whole = find_patterns(stored_text(obj, field))
                    if isinstance(field, StreamField):
                        in_raw = Counter()
                        for n, html in enumerate(raw_html_blocks(obj, field), 1):
                            found = find_patterns(html)
                            in_raw.update(found)
                            instances.append(
                                (RAW_BLOCK, f"{field.name} (raw HTML {n})", found)
                            )
                        rest = whole - in_raw
                        if rest:
                            instances.append((RICH_TEXT, field.name, rest))
                    elif isinstance(field, RichTextField):
                        if whole:
                            instances.append((RICH_TEXT, field.name, whole))
                    else:
                        instances.append((RAW_FIELD, field.name, whole))
                    for kind, location, found in instances:
                        if kind != RICH_TEXT:
                            raw_instances["all"] += 1
                            if not found:
                                raw_instances["clean"] += 1
                                rows.append(
                                    dict(
                                        base,
                                        kind=kind,
                                        field=location,
                                        pattern="",
                                        count=0,
                                        action=NONE,
                                        replace_with="",
                                    )
                                )
                                continue
                        for name, count in sorted(found.items()):
                            action, note = ACTIONS[name]
                            rows.append(
                                dict(
                                    base,
                                    kind=kind,
                                    field=location,
                                    pattern=name,
                                    count=count,
                                    action=action,
                                    replace_with=note,
                                )
                            )
                            totals[name] += count
                            objects[name].add((model._meta.label, obj.pk))

        by_object = defaultdict(list)
        for r in rows:
            by_object[(r["model"], r["id"], r["title"], r["url"])].append(r)
        for (label, pk, title, url), found in sorted(by_object.items()):
            if all(r["action"] == NONE for r in found):
                verdict = "nothing to fix"
            elif any(r["action"] == HAND for r in found):
                verdict = HAND
            else:
                verdict = MIGRATION
            self.stdout.write(
                f"{label} {pk} {title!r} {url} — {verdict}: "
                + ", ".join(
                    (
                        f"{r['field']}.{r['pattern']}×{r['count']}"
                        if r["pattern"]
                        else f"{r['field']} ×0"
                    )
                    for r in found
                )
            )
        self.stdout.write("")
        self.stdout.write("Pattern totals (occurrences, objects, action):")
        for name, count in totals.most_common():
            action, note = ACTIONS[name]
            self.stdout.write(
                f"  {name}: {count} in {len(objects[name])} — {action} ({note})"
            )
        needs_hand = {
            k for k, v in by_object.items() if any(r["action"] == HAND for r in v)
        }
        with_patterns = {
            k for k, v in by_object.items() if any(r["action"] != NONE for r in v)
        }
        self.stdout.write(
            f"{len(with_patterns)} pages and snippets use Bootstrap 3 or Font "
            f"Awesome 4 markup; {len(needs_hand)} need editing by hand, "
            f"{len(with_patterns) - len(needs_hand)} could be fixed by a data "
            "migration."
        )
        self.stdout.write(
            f"{raw_instances['all']} raw HTML instances, {raw_instances['clean']} "
            "of them with none of the patterns (listed with ×0)."
        )

        if options["csv"]:
            with open(options["csv"], "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(
                    f,
                    fieldnames=[
                        "model",
                        "id",
                        "title",
                        "url",
                        "kind",
                        "field",
                        "pattern",
                        "count",
                        "action",
                        "replace_with",
                    ],
                )
                writer.writeheader()
                writer.writerows(rows)
            self.stdout.write(f"Wrote {len(rows)} rows to {options['csv']}.")
