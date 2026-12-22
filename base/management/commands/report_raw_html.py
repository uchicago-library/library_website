"""
Where pages hold raw HTML, and what kind (review round 4 of #1109). Raw HTML
is added to the page as written, so it's where old Bootstrap 3 markup,
scripts and inline styles hide. For the content task of exporting, fixing
and re-uploading raw HTML pages (D17), and for checking pages before the
HTML block refuses new <script> tags.

Lists every live page with a raw HTML block (in any StreamField, nested
blocks included) or of the raw HTML page type, with when it was last
edited, how many blocks, their size, and whether they hold scripts, inline
event handlers, iframes, style elements, inline styles, forms or Bootstrap 3
classes. Drafts aren't scanned. It never changes content.

Pages last edited more than two years ago are left out, since nobody is
looking after them (review round 24); --all includes them.

    ./manage.py report_raw_html
    ./manage.py report_raw_html --all
    ./manage.py report_raw_html --scripts-only
    ./manage.py report_raw_html --csv raw_html.csv
"""

import csv
import re
from collections import Counter
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.db.models import Q
from django.utils import timezone
from wagtail.blocks import RawHTMLBlock
from wagtail.models import Page

from base.streams import walk_page_blocks

FEATURES = [
    ("script", re.compile(r"<\s*script\b", re.I)),
    ("event handler", re.compile(r"<[^>]+\son[a-z]+\s*=", re.I)),
    ("iframe", re.compile(r"<\s*iframe\b", re.I)),
    ("style element", re.compile(r"<\s*style\b", re.I)),
    ("inline style", re.compile(r"\sstyle\s*=", re.I)),
    ("form", re.compile(r"<\s*form\b", re.I)),
    (
        "Bootstrap 3",
        re.compile(
            r"class\s*=\s*[\"'][^\"']*\b(col-xs-\d+|panel-\w+|glyphicon|well|"
            r"hidden-(xs|sm|md|lg)|btn-default|label-\w+|img-responsive)\b",
            re.I,
        ),
    ),
]
FEATURE_NAMES = [name for name, _ in FEATURES]

STALE_AFTER = timedelta(days=2 * 365)


class Command(BaseCommand):
    help = "Lists live pages with raw HTML, and what the HTML holds."

    def add_arguments(self, parser):
        parser.add_argument("--csv", help="Also write the rows to this CSV file.")
        parser.add_argument(
            "--scripts-only",
            action="store_true",
            help="Only pages whose raw HTML has a <script> tag.",
        )
        parser.add_argument(
            "--all",
            action="store_true",
            help="Include pages last edited more than two years ago.",
        )

    def handle(self, *args, **options):
        rows = []
        totals = Counter()
        pages = Page.objects.live()
        if not options["all"]:
            # A page with no revision has no edit date; keep it in view.
            cutoff = timezone.now() - STALE_AFTER
            pages = pages.filter(
                Q(latest_revision_created_at__gte=cutoff)
                | Q(latest_revision_created_at__isnull=True)
            )
        for page in pages.specific().iterator():
            html = [
                (field, value)
                for field, block, value in walk_page_blocks(page)
                if isinstance(block, RawHTMLBlock) and value
            ]
            if not html:
                continue
            text = "\n".join(str(value) for _, value in html)
            found = [name for name, pattern in FEATURES if pattern.search(text)]
            if options["scripts_only"] and "script" not in found:
                continue
            totals["pages"] += 1
            totals[type(page).__name__] += 1
            for name in found:
                totals[name] += 1
            rows.append(
                {
                    "id": page.id,
                    "type": type(page).__name__,
                    "title": page.title,
                    "url": page.full_url or page.url_path,
                    "last edited": (
                        page.latest_revision_created_at.date().isoformat()
                        if page.latest_revision_created_at
                        else ""
                    ),
                    "fields": ", ".join(sorted({field for field, _ in html})),
                    "blocks": len(html),
                    "characters": len(text),
                    "holds": ", ".join(found),
                }
            )

        for row in rows:
            self.stdout.write(
                f"{row['id']}\t{row['type']}\t{row['url']}\t{row['last edited']}"
                f"\t{row['blocks']} "
                f"block(s), {row['characters']} characters\t{row['holds']}"
            )
        scope = "" if options["all"] else ", edited in the last two years"
        self.stdout.write(f"\n{totals['pages']} live pages with raw HTML{scope}.")
        for name in FEATURE_NAMES:
            if totals[name]:
                self.stdout.write(f"  {totals[name]} with: {name}")
        if options["csv"]:
            with open(options["csv"], "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=list(rows[0]) if rows else [])
                writer.writeheader()
                writer.writerows(rows)
            self.stdout.write(f"Wrote {len(rows)} rows to {options['csv']}.")
