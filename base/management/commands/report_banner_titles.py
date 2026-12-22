"""
Which pages have a banner, and which banner titles differ from their page's
title (review round 3 of #1109). Since then the banner shows the page's
title, and a stored banner title only replaces it on the banner's own page;
the editor no longer offers the field. This report is for deciding whether
to drop banner titles altogether.

Usage: ./manage.py report_banner_titles [--examples 10]
"""

from collections import Counter

from django.core.management.base import BaseCommand
from wagtail.models import Page


class Command(BaseCommand):
    help = "Counts pages with banners and lists banner titles unlike their page's."

    def add_arguments(self, parser):
        parser.add_argument("--examples", type=int, default=10)

    def handle(self, *args, **options):
        with_image = Counter()
        image_no_title = Counter()
        differs = Counter()
        examples = []
        for page in Page.objects.specific().iterator():
            image = getattr(page, "banner_image_id", None)
            if not image:
                continue
            kind = type(page).__name__
            with_image[kind] += 1
            banner_title = (getattr(page, "banner_title", "") or "").strip()
            if not banner_title:
                image_no_title[kind] += 1
            elif banner_title != page.title.strip():
                differs[kind] += 1
                examples.append((kind, page.id, page.title, banner_title))

        self.stdout.write("Pages with a banner image, by type:")
        for kind, count in with_image.most_common():
            self.stdout.write(
                f"  {kind}: {count} ({differs[kind]} with a banner title unlike "
                f"the page's, {image_no_title[kind]} with no banner title)"
            )
        self.stdout.write(
            f"Total: {sum(with_image.values())} with an image, "
            f"{sum(differs.values())} with a different banner title, "
            f"{sum(image_no_title.values())} with no banner title. Pages with "
            "no banner title didn't show a banner before review round 3; they "
            "do now, and their children show it too."
        )
        self.stdout.write("\nExamples (type, id, page title -> banner title):")
        for kind, page_id, title, banner_title in examples[: options["examples"]]:
            self.stdout.write(f"  {kind} {page_id}: {title!r} -> {banner_title!r}")
